from pathlib import Path

from django.contrib.staticfiles import finders


def test_bundled_fonts_and_licences():
    for name in ("IBMPlexSans-Regular.woff2", "IBMPlexMono-Regular.woff2"):
        path = finders.find(f"core/fonts/{name}")
        assert path
        assert Path(path).read_bytes().startswith(b"wOF2")
    for name in ("LICENSE-Sans.txt", "LICENSE-Mono.txt"):
        assert finders.find(f"core/fonts/{name}")


def test_theme_tokens_present():
    path = finders.find("core/site.css")
    assert path
    css = Path(path).read_text()
    for token in ("--accent", "--surface", "prefers-color-scheme: dark", "prefers-reduced-motion"):
        assert token in css
