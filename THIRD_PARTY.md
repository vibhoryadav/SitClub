# Third-party components

Python packages are pinned in [requirements.txt](requirements.txt). License
identifiers are drawn from installed metadata and bundled notices.

| Component | License |
| --- | --- |
| Django, asgiref, sqlparse | BSD-3-Clause |
| pytest, iniconfig, pluggy | MIT |
| packaging | Apache-2.0 OR BSD-2-Clause |
| Pygments | BSD-2-Clause |
| IBM Plex Sans 2.0.0, IBM Plex Mono 2.5.0 | SIL Open Font License 1.1 |
| nginx 1.30.9 | BSD-2-Clause |
| CPython | PSF license |
| System Git | GPL-2.0-only |

Font notices are in `core/static/core/fonts/`. Python dependency notices are
included in their installed distributions. Images distribute their own notices
and operating system packages with separate licenses.

Release sources include the [Django security release](https://www.djangoproject.com/weblog/2026/dec/02/security-releases/),
[nginx security advisories](https://nginx.org/en/security_advisories.html), and
the [Debian Git security tracker](https://security-tracker.debian.org/tracker/source-package/git).
The Python dependency audit covers the pinned requirements. It does not scan
every operating system package in the container images.
