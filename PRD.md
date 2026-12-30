# SitClub: Product Requirements Document (for Codex)

## 0. Instructions to Codex
- Build SitClub exactly as described here, one milestone at a time (section 9).
- After each milestone, run the tests, report real results, commit, and stop for my review.
- Never mark a requirement as passed without a test, a command output or a named manual check. Record each in `docs/CHECKLIST.md` as PASS, FAIL, N/A (with reason) or NEEDS HUMAN.
- Ask before adding a dependency or a feature that is not listed here.

## 1. Product
SitClub is an open-source, self-hosted Git hosting app (a GitHub alternative). Anyone can download it from GitHub and run it on their own computer or server.

Users: students, clubs and small teams. Success: a new user runs it in under 10 minutes, creates a repository, pushes with normal `git`, and browses the code.

SitClub must have its own name, look and code. Do not copy GitHub's logo, mascot, icons, wording or layout pixel for pixel.

## 2. Version 1 scope
**Include**
- Sign up, sign in, sign out, change password, delete account
- Personal access tokens for Git (shown once, stored hashed, revocable)
- Public and private repositories: create, rename, delete
- `git clone`, `fetch` and `push` over HTTP(S)
- File browser, safe README rendering, commit history, diffs, branches
- Collaborators with read or write roles
- Issues with comments, open and closed states
- Admin settings: open or close sign-ups, storage limits, operator details

**Exclude from v1:** pull requests, forks, SSH, CI runners, webhooks, OAuth, SAML, GraphQL, JWT, payments, email, analytics, ads, repository import from URL.

## 3. Stack
- Python 3.12+, latest supported Django LTS, server-rendered templates
- System `git` with `git http-backend`. Do not reimplement the Git protocol.
- SQLite by default, PostgreSQL optional
- Plain CSS with design tokens, minimal vanilla JavaScript, no CDN assets
- Docker Compose with a reverse proxy, plus a local run path
- MIT licence, pinned dependencies

**Data:** User, AccessToken, Repository, Collaborator, Issue, Comment, AuditEvent, SiteSettings. Git objects stay on disk under server-generated IDs, never user-typed paths.

**Pages:** home, sign up, sign in, dashboard, new repository, repository (code, commits, issues, settings), account settings, admin, legal pages.

## 4. Acceptance criteria
- A pushed commit appears in the web UI on the next page load.
- A private repository returns the same "not found" response to unauthorised users on web and Git routes.
- A read collaborator cannot push.
- Revoked tokens stop working immediately.
- Deleting an account needs password confirmation and removes the profile, tokens and owned repositories. Comments in others' repositories are anonymised. Document backup retention.
- Fresh clone of the project plus `docker compose up` works by following the README.

## 5. Security requirements
Every row needs an automated test or a documented reason it is N/A.

| Threat | Requirement |
|---|---|
| HTTP/2 Rapid Reset | Patched proxy, stream and request limits |
| Unicode / long usernames | Usernames ASCII `[a-z0-9-]`, 3 to 39 chars, unique case-insensitively, reserved names blocked |
| SAML, nOAuth, GraphQL, JWT | Not in v1: mark N/A and confirm no such endpoints or libraries |
| 2FA replay | No 2FA in v1: N/A. If added, codes are single-use and short-lived |
| ReDoS | No backtracking-prone regex, input length limits |
| Request smuggling | One hardened proxy and app server, ambiguous headers rejected |
| Cache poisoning | `no-store` on authenticated pages, allowed-hosts list |
| Spoofed IP | Trust forwarded headers only from the configured proxy |
| Views bypass RLS | No RLS or views in v1: N/A. All permission checks go through one tested module |
| Weak random tokens | Python `secrets` only |
| Timing attack | `hmac.compare_digest` for secret comparisons |
| Padding oracle | No custom encryption |
| Prototype pollution | No recursive merging of user objects in JavaScript |
| Template injection | User input is never compiled as a template |
| XXE | No XML parsing of user input |
| WebSocket hijack | No WebSockets in v1: N/A |

The source list is titled 20 vulnerabilities but names 19. Also cover these, which matter for a Git host:
- Path traversal through repository names, file paths and refs
- Command injection: argument arrays, never a shell; validate refs and use `--`
- Never execute hooks or config supplied by users
- XSS: sanitise Markdown; serve raw files as plain text with `nosniff`
- CSRF on web forms, Content Security Policy, secure cookies, HTTPS in production
- Rate limits on sign-in and tokens; limits on push size, storage, diff size and Git process time
- No secrets or default passwords in the repository

## 6. Design and UX
**Identity:** calm, dense, readable developer tool. One typeface family for text (IBM Plex Sans) and IBM Plex Mono for code, both bundled with licences. Neutral surfaces, one accent colour kept for the main action. Light and dark themes meeting WCAG 2.2 AA. 4px spacing grid. Small, varied corner radii. Left-aligned content.

**Banned:** purple-blue gradients, gradient headings, glow, blobs, grain, glass cards, pill badges above titles, pill corners everywhere, accent left-border cards, three icon boxes in a row, stat banners, scroll fade-ins, cursor beams, fading button hovers, idle bouncing, emojis in navigation or headings, tiny all-caps labels, Inter, Space Grotesk with Instrument Serif, serif italic accent words, unstyled component-library defaults, blanket Lucide icons, centred-everything layouts.

**Copy:** plain and concrete, no hype, no filler cards, avoid em dashes.

**Motion:** speed comes first. Frequent actions (navigation, tabs, file browsing) are instant. Elsewhere use 120 to 200ms, eased, interruptible, and originating from the trigger. Respect `prefers-reduced-motion`.
- Dialogs and menus may use slight anticipation, arcs, squash, follow-through, staggering and secondary motion, only where subtle and useful. Keep depth consistent.
- Button presses give crisp, clear feedback.
- Rubber banding: native scrolling only.
- Success states end clearly, for example "Repository created" with the clone command.

**Usability:** targets at least 44px on touch, expanded hit areas, few choices per screen, grouped information, familiar patterns, one primary button per view, visible feedback within 400ms, forgiving input with strict output.

## 7. Accessibility
Full keyboard use (`Tab`, `Enter`, `Esc`), visible focus, skip link, labelled fields, alt text, errors announced in text, usable at 320px width and 200% zoom.

## 8. Legal and privacy
- Provide editable Privacy Policy, Terms, Cookie Policy and Refund Policy (states that the software is free and has no purchases).
- Each self-host operator must enter their legal name, contact and address. Show a setup warning until done. Never invent these.
- Only essential session and CSRF cookies, so no consent banner is needed. Adding any tracker requires consent first.
- Collect only username, password and optional email.
- Terms acceptance is an unchecked checkbox.
- Default minimum age is 18, with a sign-up declaration. Operators allowing minors must add verified parental consent first.
- No email is sent in v1, so unsubscribe is N/A. Add one-click unsubscribe before any email feature.
- No dark patterns, hidden fees, fake reviews or unsupported claims.
- Audit dependencies and licences in `THIRD_PARTY.md`.
- The policy texts are drafts and need legal review before public hosting.

## 9. Milestones
1. Project setup, Docker, CI tests, design tokens
2. Accounts, permissions, account deletion
3. Repositories and Git over HTTP, with security tests
4. Code, commit and diff browsing
5. Collaborators and issues
6. Legal pages, admin settings, accessibility pass
7. Security review, README, backup guide, `SECURITY.md`, `CONTRIBUTING.md`, release `v0.1.0`

## 10. Definition of done
All tests pass, `docs/CHECKLIST.md` covers every item in sections 5 to 8 with evidence, no FAIL remains, NEEDS HUMAN items are listed for me, and a clean install has been tested from the README.