# Quickstart & Validation Guide: Releases & Public Changelog

**Feature**: `001-releases-public-changelog` · See [plan.md](./plan.md), [data-model.md](./data-model.md), [contracts/](./contracts/).

This guide shows how to prove the feature works from end to end. It doesn't contain implementation code.

## Prerequisites

- `./setup.sh` has been run once (it creates `apps/api/.env`).
- Local stack: `docker compose -f docker-compose-local.yml up -d` (services `api`, `worker`, `beat-worker`, `plane-redis`, `plane-db`, `plane-minio`, `plane-mq`), then `pnpm dev` (web :3000, admin :3001, space :3002).
- Migrations: `cd apps/api && uv run python manage.py migrate`. `migrations_lockfile.txt` must show `db: 0126_releases_changelog`.
- A workspace `acme` with: an Admin `admin@acme.test`, Members `rm@acme.test` (release manager), `ed@acme.test` and `appr@acme.test`, and a Guest `guest@acme.test`. It needs three projects `WEB`, `API` and `MOB` (network = public) and one restricted project `SEC` that `rm@` is not a member of. The labels `feature`, `bug` and `chore` should be on items in each project.

## Automated checks

| Command | What it proves |
|---|---|
| `docker compose -f docker-compose-test.yml run --rm --build api-tests pytest plane/tests/unit/utils/releases -m unit` | Version parsing fixtures (`3.8.0`, `v3.8.0` parse; `3.8`, `2027.04`, `3.8.0-beta.1`, `3.8.O` don't parse), paste parsing, sanitizer allowlist, audience visibility rule, identify-token rejection matrix, image magic-byte detection, SSRF allowlist composition |
| `docker compose -f docker-compose-test.yml run --rm --build api-tests pytest plane/tests/contract/app -k release` | Permission matrix (FR-057), approval rules (FR-027), FR-031 withdrawal, paste limit/not-found, settings admin-only |
| `docker compose -f docker-compose-test.yml run --rm --build api-tests pytest plane/tests/contract/space -k changelog` | Embargo (frozen clock at 08:59 / 09:01 Europe/Oslo), identical 404s, feed contents, widget key and token rejection, cache headers on anonymous vs reader endpoints, preview isolation |
| `docker compose -f docker-compose-test.yml run --rm --build api-tests pytest plane/tests/unit/bg_tasks -k release` | Scheduler runs exactly once when invocations overlap, one email per subscriber across retries, image import failure categories |
| `docker compose -f docker-compose-test.yml run --rm --build api-tests pytest plane/tests/contract/api -k release` | v1 parity with the app API |
| `pnpm turbo run test --filter=@plane/utils --filter=@plane/services` | TS version and paste parsers match the Python fixtures. Service request shapes |
| `pnpm check` and `pnpm --filter=@plane/i18n sync:check` | Lint, types, format, locale key parity |

## Manual scenarios (map to spec user stories)

1. **Assemble (US1)**: As `rm@`, open `/acme/releases`, create `Web` / `3.8.0` / 2027-03-22. Expect status Draft and badge `3.8.0`. Paste 46 lines (44 valid `WEB-`/`API-`/`MOB-` identifiers mixed with links and lowercase, plus `SEC-1` and `NOPE-9`). Expect 44 added and `SEC-1` and `NOPE-9` listed as "not found" with no reason. Paste 501 lines and expect a 500-limit error with nothing added. As `guest@`, `/acme/releases` and `GET /api/workspaces/acme/releases/` return not found.
2. **Notes (US2)**: Check the rows: items without a note show "Draft from work item", and labels go to New, Fixed and Other. Make `ed@` an editor, remove them from project `MOB`, and edit a `MOB` item's note in the editor. The work item's Release note and activity show `ed@` as the actor. A note longer than 2,000 characters is rejected.
3. **Review and schedule (US3)**: With approval required, `ed@` tries to Publish and is refused. Submit. `appr@` sends it back with a comment (it returns to Draft and the comment shows in activity). Resubmit. `rm@` (owner) tries to approve and is refused. `appr@` approves, and `ed@` schedules it for a time 3 minutes ahead in `Europe/Oslo`. Before that time, the changelog page, `/acme/changelog/web-3-8-0`, `feed.xml` and widget entries show nothing and the release URL gives the generic 404. Within 60 s after the time, it shows on all of them. Create `3.8.1` and Publish straight from Draft (patch exemption).
4. **FR-031**: On the approved release, edit note wording and the approval stays. Add an item and the status goes back to In review, any schedule is cancelled, and activity shows "approval withdrawn".
5. **Public page and feed (US4)**: As `admin@`, enable the changelog in Settings → Changelog. In a private browser window, open `http://localhost:3002/acme/changelog`. Check the sections, images and reaction count, and confirm targeted sections are missing. `curl -i …/acme/changelog/feed.xml` returns RSS with at most 50 items and `Cache-Control: public, … s-maxage=50`. Fix the version `3.8.O` → `3.8.0`: the page and feed update within 60 s, the slug redirect works, and no email is sent. Archive the release: it disappears everywhere and its URL gives 404.
6. **Widget (US5)**: Serve a test HTML page with the snippet from Settings. Create the audience `enterprise` and publish a release with an enterprise-only section. Compare an anonymous session, a token with `audiences: []` and a token with `["enterprise"]` (signed with the identify secret using the Node or Python examples from Settings). Only the last one sees the section. Tokens signed with the widget key, an expired token, a token with 25 h lifetime, and `alg: none`/`HS512` tokens are all treated as anonymous. Reacting twice keeps one reaction. Feedback creates an Intake item `Feedback on Web 3.8.0 — …` with the requester's email. Regenerate the key and the secret, and the old values fail at once.
7. **Preview (US6)**: In browser A (signed in as `ed@`), the changelog shows the draft with a "Preview" ribbon. In browser B (anonymous), loading straight after shows no preview. `curl -i` of the anonymous endpoint after A's load contains no draft data.
8. **Email (US7)**: Subscribe and get the confirmation email (point the instance SMTP settings in the admin app at a local catcher such as `python -m aiosmtpd -n -l :1025`, or read the console email backend output). A link older than 48 h (or re-used) is rejected. Confirm with a fresh link, publish, and get exactly one email with no targeted content. Re-running the publish task sends no second email. One-click unsubscribe works without signing in.
9. **Image import (SC-007/SC-008)**: Publish a note that contains an uploaded image, a pasted image, a GitHub raw image URL, an `http://169.254.169.254/…` URL, an SVG URL and an HTML URL. The first three show from `/api/public/changelog-assets/…` with `X-Content-Type-Options: nosniff`. The last three are missing from the page and appear in the publish log as `blocked_address` / `not_an_image`, with no response bodies.
10. **Settings and toggles (US8, FR-059)**: As `rm@` (a Member), PATCH `changelog/settings/` and get 403. A back link `javascript:alert(1)` is rejected. In the admin app at :3001, turn Releases off. Then all release and changelog URLs give 404 and the web navigation hides Releases.

## Expected outcomes summary

Every scenario above passes, and the automated suites are green. `pnpm check` and the copyright check (`COPYRIGHT_CHECK.md`) pass for all new `.py`, `.ts` and `.tsx` files.
