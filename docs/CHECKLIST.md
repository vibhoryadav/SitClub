# Requirements evidence

Status reflects milestones 1 through 4. FAIL means the requirement is not implemented
or has no verification yet. Later milestones must replace these entries with
specific evidence. NEEDS HUMAN indicates a manual check still required.

## Security

| Requirement | Status | Evidence or remaining work |
|---|---|---|
| HTTP/2 Rapid Reset | NEEDS HUMAN | Review deployed proxy version and HTTP/2 limits before exposure. Local proxy listens on HTTP only. |
| Username validation | PASS | Registration tests cover ASCII names, length, reserved names and case-insensitive duplicates. |
| SAML, OAuth, GraphQL, JWT absent | PASS | `sitclub/urls.py`, `requirements.txt` and `INSTALLED_APPS` contain no such integrations. Recheck at release. |
| 2FA replay | N/A | 2FA is excluded from v1. |
| ReDoS and input limits | FAIL | Validate user inputs as features are added. |
| Request smuggling | FAIL | Proxy configuration needs production hardening and integration tests. |
| Cache poisoning | PASS | Host rejection and authenticated no-store are covered by HTTP tests. |
| Spoofed IP | FAIL | Local proxy overwrites X-Forwarded-For in `nginx.conf`; deployment trust boundary needs testing. |
| Permission checks | FAIL | Account ownership is covered by tests in milestone 2. Owner-only writes and public/private reads are verified in Git integration tests. Collaborator permissions remain for milestone 5. |
| Random tokens | PASS | Token issuance uses Python secrets. The token lifecycle test checks one-time display and revocation. |
| Constant-time comparisons | PASS | Source check of `repositories/tokens.py` confirms digest comparison uses `hmac.compare_digest`. |
| Padding oracle | N/A | No custom encryption or decryption is implemented. Recheck at release. |
| Prototype pollution | N/A | No JavaScript or object merging is implemented. Recheck at release. |
| Template injection | FAIL | Static template only; test user content escaping when introduced. |
| XXE | N/A | No user XML parsing is implemented. Recheck at release. |
| WebSockets | N/A | No WebSocket routes or libraries are configured. |
| Path traversal | PASS | Git paths use UUIDs. Browser tests reject traversal, special pathspecs and symlink access. |
| Command injection | PASS | Git transport and browser use argument arrays. Browser refs come from enumerated branches or validated object IDs, and file paths use literal pathspecs after `--`. |
| User hooks and config | PASS | Git init uses an empty template, Git runs with isolated config, and the push test verifies that a rejecting hook is ignored. |
| Markdown XSS and raw content | PASS | Browser tests verify escaped README HTML, escaped diff output, and raw plain text with nosniff. |
| CSRF, CSP, cookies and HTTPS | FAIL | Django CSRF middleware and CSP configured; CSP tested in `test_security_headers`. Account mutation CSRF tests pass. Production HTTPS remains. |
| Rate, push, storage, diff and process limits | FAIL | Local proxy limits Git and sign-in request rates. Tests verify body, storage admission, raw file and diff output limits. Production proxy review remains. |
| Secrets and default passwords | PASS | `.gitignore` excludes local secrets and databases. `.env.example` contains no secret. Review tracked files before release. |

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
| Keyboard, focus, labelled fields, errors and alt text | NEEDS HUMAN | Check keyboard and assistive technology as pages are added. |
| WCAG 2.2 AA contrast, 200% zoom | NEEDS HUMAN | Review both themes and zoom before release. |

## Legal and privacy

| Requirement | Status | Evidence or remaining work |
|---|---|---|
| Editable legal policies and operator details warning | FAIL | Milestone 6 |
| Essential cookies only, no tracking | NEEDS HUMAN | Review deployed cookies and network requests after account pages exist. |
| Minimal registration data, unchecked terms, age declaration | PASS | Account tests cover required declarations and registration fields. |
| Minors and parental consent | PASS | Registration requires an 18+ declaration. Registration for minors is outside v1. |
| No email or unsubscribe | N/A | Email delivery is excluded from v1. |
| No purchases, hidden fees or deceptive claims | NEEDS HUMAN | Review all pages and policy drafts in milestone 6. |
| Dependency and licence audit | FAIL | Initial inventory in `THIRD_PARTY.md`; full audit planned for milestone 7. |
| Legal review | NEEDS HUMAN | Operator must arrange review before public hosting. |
