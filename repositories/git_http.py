import gzip
import io
import os
import re
import selectors
import shutil
import signal
import subprocess
import tempfile
import time
import zlib

from django.conf import settings
from django.contrib.auth.models import AnonymousUser
from django.http import HttpResponse, HttpResponseNotFound
from django.views.decorators.csrf import csrf_exempt

from core.models import SiteSettings

from accounts.permissions import can_read_repository, can_write_repository

from .models import Repository
from .storage import disk_usage, git_environment, repository_path, storage_lock
from .tokens import token_owner

SERVICES = {"git-upload-pack", "git-receive-pack"}


def run_backend(environment, body):
    with tempfile.TemporaryFile() as incoming:
        incoming.write(body)
        incoming.seek(0)
        with subprocess.Popen(
            [shutil.which("git") or "git", "http-backend"], stdin=incoming,
            stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, env=environment,
            start_new_session=True,
        ) as process, selectors.DefaultSelector() as selector:
            selector.register(process.stdout, selectors.EVENT_READ)
            deadline = time.monotonic() + settings.GIT_TIMEOUT
            output = bytearray()
            try:
                while True:
                    remaining = deadline - time.monotonic()
                    if remaining <= 0 or not selector.select(remaining):
                        raise TimeoutError
                    chunk = os.read(process.stdout.fileno(), 65536)
                    if not chunk:
                        break
                    output.extend(chunk)
                    if len(output) > settings.GIT_MAX_OUTPUT:
                        raise ValueError("Git response is too large")
                if process.wait(timeout=max(0, deadline - time.monotonic())):
                    raise ValueError("Git backend failed")
            finally:
                if process.poll() is None:
                    try:
                        os.killpg(process.pid, signal.SIGKILL)
                    except ProcessLookupError:
                        pass
            return bytes(output)


def cgi_response(output):
    headers, separator, body = output.partition(b"\r\n\r\n")
    if not separator or len(headers) > 8192:
        raise ValueError("Invalid Git response")
    response = HttpResponse(body)
    for line in headers.split(b"\r\n"):
        key, value = line.decode("ascii").split(":", 1)
        if key.lower() == "status":
            response.status_code = int(value.split()[0])
        elif key.lower() in {"content-type", "expires", "pragma"}:
            response[key] = value.strip()
    return response


@csrf_exempt
def git_http(request, owner, name, endpoint):
    response = dispatch_git(request, owner, name, endpoint)
    response["Cache-Control"] = "no-store"
    return response


def dispatch_git(request, owner, name, endpoint):
    if request.method == "GET" and endpoint == "info/refs":
        service = request.GET.get("service")
    elif request.method == "POST" and endpoint in SERVICES:
        service = endpoint
    else:
        return HttpResponseNotFound("Repository not found")
    if service not in SERVICES:
        return HttpResponseNotFound("Repository not found")
    with storage_lock():
        return serve_repository(request, owner, name, endpoint, service)


def serve_repository(request, owner, name, endpoint, service):
    header = request.headers.get("Authorization", "")
    actor = token_owner(header) or AnonymousUser()
    repo = Repository.objects.select_related("owner").filter(owner__username=owner, name=name).first()
    if not repo or not can_read_repository(actor, repo):
        return HttpResponseNotFound("Repository not found")
    writing = service == "git-receive-pack"
    if writing and not can_write_repository(actor, repo):
        response = HttpResponse("Write access required", status=403 if header else 401)
        if not header:
            response["WWW-Authenticate"] = 'Basic realm="SitClub Git"'
        return response
    body = b""
    if request.method == "POST":
        if request.content_type != f"application/x-{service}-request":
            return HttpResponse(status=415)
        size = request.META.get("CONTENT_LENGTH", "")
        if not re.fullmatch(r"[0-9]{1,10}", size):
            return HttpResponse(status=411)
        if int(size) > settings.GIT_MAX_PUSH:
            return HttpResponse(status=413)
        body = request.read(int(size))
        if len(body) != int(size):
            return HttpResponse(status=400)
        encoding = request.headers.get("Content-Encoding", "identity")
        if encoding == "gzip":
            try:
                with gzip.GzipFile(fileobj=io.BytesIO(body)) as compressed:
                    body = compressed.read(settings.GIT_MAX_PUSH + 1)
            except (OSError, EOFError, zlib.error):
                return HttpResponse(status=400)
            if len(body) > settings.GIT_MAX_PUSH:
                return HttpResponse(status=413)
        elif encoding != "identity":
            return HttpResponse(status=415)
        if writing and disk_usage(repository_path(repo.id)) + len(body) > SiteSettings.current().storage_limit_bytes:
            return HttpResponse("Repository storage limit reached", status=413)

    environment = git_environment() | {
        "GIT_PROJECT_ROOT": str(settings.GIT_ROOT),
        "GIT_HTTP_EXPORT_ALL": "1",
        "PATH_INFO": f"/{repo.id.hex}.git/{endpoint}",
        "QUERY_STRING": f"service={service}" if request.method == "GET" else "",
        "REQUEST_METHOD": request.method,
        "CONTENT_TYPE": request.content_type or "",
        "CONTENT_LENGTH": str(len(body)),
        "REMOTE_USER": actor.username if actor.is_authenticated else "",
    }
    if request.headers.get("Git-Protocol") in {"version=1", "version=2"}:
        environment["HTTP_GIT_PROTOCOL"] = request.headers["Git-Protocol"]
    try:
        response = cgi_response(run_backend(environment, body))
    except (TimeoutError, subprocess.TimeoutExpired):
        response = HttpResponse("Git operation timed out", status=504)
    except (ValueError, OSError):
        response = HttpResponse("Git backend unavailable", status=502)
    return response
