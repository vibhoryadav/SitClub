# Requirements evidence

Status reflects milestones 1 through 7. FAIL means the requirement is not implemented
or has no verification yet. NEEDS HUMAN indicates a deployment, legal, or
accessibility check still required for public hosting.

## Security

| Requirement | Status | Evidence or remaining work |
|---|---|---|
| HTTP/2 Rapid Reset | N/A | Stock Compose listens on HTTP/1.1 only. Image pinned to nginx 1.30.9. Any operator-provided HTTP/2 terminator needs a separate review. |
| Username validation | PASS | Registration tests cover ASCII names, length, reserved names and case-insensitive duplicates. |
| SAML, OAuth, GraphQL, JWT absent | N/A | Release source review found no such routes or installed dependencies. |
| 2FA replay | N/A | 2FA is excluded from v1. |
| ReDoS and input limits | PASS | Reviewed request patterns and length limits. Tests reject oversized passwords, Git request bodies and issue/comment text. |
| Request smuggling | NEEDS HUMAN | Loopback proxy uses patched nginx, buffered requests and a canonical HTTP upstream. Validate ambiguous-header behavior on the actual public proxy and production WSGI server. |
| Cache poisoning | PASS | Host rejection and authenticated no-store are covered by HTTP tests. |
| Spoofed IP | PASS | Loopback nginx uses the direct peer for limits, replaces client IP headers and clears forwarded host and scheme. Tests confirm that untrusted forwarded host and scheme do not override Django validation. |
| Permission checks | PASS | Account ownership and issue access use the shared permission module. Real Git integration tests cover read-only push denial, write access, and removal. |
| Random tokens | PASS | Token issuance uses Python secrets. The token lifecycle test checks one-time display and revocation. |
| Constant-time comparisons | PASS | Source check of `repositories/tokens.py` confirms digest comparison uses `hmac.compare_digest`. |
| Padding oracle | N/A | No custom encryption or decryption is implemented. Recheck at release. |
| Prototype pollution | N/A | The accessibility script only locates and focuses a static element. It does not merge or process user objects. |
| Template injection | PASS | Templates are fixed. Browser, issue and site-policy tests cover escaped untrusted content. README markup is built from fixed tags with escaped text. |
| XXE | N/A | No user XML parsing is implemented. Recheck at release. |
| WebSockets | N/A | No WebSocket routes or libraries are configured. |
| Path traversal | PASS | Git paths use UUIDs. Browser tests reject traversal, special pathspecs and symlink access. |
| Command injection | PASS | Git transport and browser use argument arrays. Browser refs come from enumerated branches or validated object IDs, and file paths use literal pathspecs after `--`. |
| User hooks and config | PASS | Git init uses an empty template, Git runs with isolated config, and the push test verifies that a rejecting hook is ignored. |
| Markdown XSS and raw content | PASS | Browser tests verify escaped README HTML, escaped diff output, and raw plain text with nosniff. |
| CSRF, CSP, cookies and HTTPS | NEEDS HUMAN | Automated checks cover CSRF, CSP, secure CSRF cookies, and HTTPS redirects. A real public HTTPS deployment still needs verification. |
| Rate, push, storage, diff and process limits | PASS | Proxy directives bound requests and connections. Git uses process deadlines and output caps. Automated tests verify body, storage admission, raw file and diff output limits. A hard disk quota is deployment-specific. |
| Secrets and default passwords | PASS | Tracked-path review found only the placeholder .env.example and no local database. The clean install required creating a test account. Non-debug startup requires a supplied secret. |

## Design and UX

| Requirement | Status | Evidence or remaining work |
|---|---|---|
| IBM fonts and licences | PASS | `test_bundled_fonts_and_licences` checks bundled font signatures and licence files. |
| Design tokens, neutral surfaces, accent, dark theme | PASS | `test_theme_tokens_present` checks core tokens and dark theme declaration. |
| Grid, radii, layout, banned styles | NEEDS HUMAN | Inspect `core/static/core/site.css` and home page visually. |
| Plain copy and clear feedback | NEEDS HUMAN | Review home copy; interactive feedback comes with later pages. |
| Motion and reduced motion | PASS | `test_theme_tokens_present` checks reduced-motion declaration. Interactive motion needs later review. |
| Touch targets and responsive layout | NEEDS HUMAN | Inspect at 320px and on a touch device. |

## Accessibility

| Requirement | Status | Evidence or remaining work |
|---|---|---|
| Language and skip link | PASS | `test_home_renders` |
| Keyboard, focus, labelled fields, errors and alt text | NEEDS HUMAN | Playwright verified the signup skip link and error focus. Django tests verify form labels and error associations. Full screen-reader and keyboard coverage remains. |
| WCAG 2.2 AA contrast, 200% zoom | NEEDS HUMAN | Chromium checked 11 routes in both themes at 320 CSS px and 200% text size. Sampled foreground/background token pairs reached at least 6.96:1 light and 8.68:1 dark. Native browser zoom and full conformance review remain. |

## Legal and privacy

| Requirement | Status | Evidence or remaining work |
|---|---|---|
| Editable legal policies and operator details warning | PASS | Site settings tests verify all four drafts, staff-only edits, escaping, and the operator setup notice. |
| Essential cookies only, no tracking | NEEDS HUMAN | Review deployed cookies and network requests after account pages exist. |
| Minimal registration data, unchecked terms, age declaration | PASS | Account tests cover required declarations and registration fields. |
| Minors and parental consent | PASS | Registration requires an 18+ declaration. Registration for minors is outside v1. |
| No email or unsubscribe | N/A | Email delivery is excluded from v1. |
| No purchases, hidden fees or deceptive claims | PASS | Source review found no checkout, billing, review widgets or tracking integrations. The clean install served the no-purchases refund policy draft. |
| Dependency and licence audit | PASS | Python dependency audit reported no known vulnerabilities after updating pytest. Licences and upstream nginx, Django and Debian Git references are recorded in THIRD_PARTY.md. Full image package scanning remains outside this review. |
| Legal review | NEEDS HUMAN | Operator must arrange review before public hosting. |

## Release verification

- Clean clone and empty Compose volume: sign-up, private repo creation, token, push, clone, fetch, commit browsing, private 404 parity and the Refund Policy all verified.
- Named-volume backup restored into a separate empty volume. Sign-in, private Git operations, 404 parity and commit content verified again.
- Non-debug Django deployment check reported HSTS subdomain and preload warnings. Both are left to the operator because they affect the deployment domain.
