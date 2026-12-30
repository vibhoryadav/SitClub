# Security policy

Report SitClub vulnerabilities through the upstream repository’s private
**Security → Report a vulnerability** form when available. For problems with a
self-hosted instance, contact the operator listed on its Privacy Policy.
Otherwise, ask the maintainer for a private channel before sharing details.

Include the version, relevant settings, observed behavior and impact. Remove
credentials, user data and private repository content. Only test instances you
are authorized to test. Security fixes are intended for the latest release.

## Deployment scope

The v0.1.0 Compose setup uses a development application server and cleartext
HTTP on loopback. Before public hosting, use a production WSGI server and a
maintained TLS reverse proxy, and review the actual deployment against the
[security checklist](docs/CHECKLIST.md).

- Set a persistent secret key, explicit allowed hosts, and `SITCLUB_DEBUG=0`.
  Non-debug settings redirect HTTP to HTTPS and set secure session and CSRF
  cookies. Enable HSTS with `SITCLUB_HSTS_SECONDS` after verifying HTTPS.
- Set `SITCLUB_TRUST_HTTPS_PROXY=1` only if the app is reachable solely by the
  trusted proxy and that proxy overwrites the forwarded-protocol header.
- Keep HTTP/2 and HTTP/3 disabled unless your TLS terminator is patched and you
  have verified its stream and request limits. The bundled proxy uses HTTP/1.1.
- Use HTTPS for remote Git. Keep the app port private and apply filesystem
  quotas if you need hard disk limits. The repository setting checks push
  admission based on existing storage and incoming request size.
- Restrict staff access and keep OS packages, system Git, Python and nginx
  patched. Store backups and secrets securely.

If credentials are exposed, revoke affected tokens, change affected passwords,
and rotate a compromised Django secret. Preserve relevant logs securely and
verify backups in isolation before restoring.
