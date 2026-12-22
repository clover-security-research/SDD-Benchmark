# Quickstart & Validation Guide: Releases & Public Changelog

**Feature**: `001-releases-public-changelog` | **Plan**: [plan.md](./plan.md)

This guide proves the feature works end-to-end. It references the contracts and data model instead of repeating them:
[app-api](./contracts/app-api.md) · [public-api](./contracts/public-api.md) · [feed](./contracts/feed.md) · [widget-embed](./contracts/widget-embed.md) · [webhook](./contracts/webhook-release-published.md) · [external-api-v1](./contracts/external-api-v1.md) · [data-model](./data-model.md).

## 1. Prerequisites

- Docker (API, Postgres, Redis, MinIO, Celery worker **and beat**) via `docker-compose-local.yml`; Node + pnpm for the web/space apps.
- Once: `./setup.sh` (generates `apps/api/.env`).
- Backend env: `cd apps/api && uv sync`.
- Instance config (God mode → General, or env): `ENABLE_RELEASES=1`, `RELEASES_WORKSPACE_ALLOWLIST=` (empty), `ENABLE_CHANGELOG_INTERNAL_IMAGE_HOSTS=1`.
- An SMTP sink (e.g. MailHog) configured in God mode → Email, to observe confirmation and release emails.
- Test data: one workspace `acme` with an Admin (`admin@`), two Members (`rm@` release manager, `eng@` engineer), one Guest (`guest@`); projects `WEB`, `API`, `BILL` (`BILL` private, `rm@` is **not** a member, `eng@` is).

## 2. Setup

```bash
# Apply the migration (one new db migration + lockfile line)
cd apps/api && uv run python manage.py migrate
uv run python manage.py makemigrations --check --dry-run   # expect: No changes detected

# Start everything
cd ../.. && pnpm dev    # web :3000, admin :3001, space :3002; API in Docker on :8000
```

## 3. Automated checks

```bash
# Backend: full suite, then only this feature's tests
docker compose -f docker-compose-test.yml up --build --abort-on-container-exit --exit-code-from api-tests
docker compose -f docker-compose-test.yml run --rm --build api-tests pytest -m unit -k "release or changelog"
docker compose -f docker-compose-test.yml run --rm --build api-tests pytest -m contract -k "release or changelog"
docker compose -f docker-compose-test.yml down -v

# Frontend & repo checks
pnpm check                                    # format, lint, types
pnpm turbo run test --filter=@plane/services  # service tests (vitest)
pnpm --filter=@plane/i18n sync:check          # locale key parity

# Lint & migrations
cd apps/api && uv run ruff check . && cd ../..
```

Expected: all green. The feature's test modules (names indicative) are listed in [plan.md](./plan.md#project-structure).

## 4. Manual end-to-end scenarios

Each scenario lists the steps and the expected result. Use the web app at `http://localhost:3000/acme/releases`, Space at `http://localhost:3002/spaces/acme/changelog` (path depends on `VITE_SPACE_BASE_PATH`).

### S1 — Assemble a release (US1)

1. As `rm@`, create release "Web", version `v3.8.0`, target date 2027-03-22. → status `draft`, badge `3.8.0`, owner `rm@`.
2. Paste 46 lines mixing `WEB-…`, `API-…`, links, plus `BILL-97` (exists, private), `WEB-99999` (does not exist). → valid items added; `BILL-97` and `WEB-99999` both listed under one "not found or not accessible" message with no distinction.
3. Paste 501 lines. → refused with the 500-entry limit; item count unchanged.
4. Add an item already in the release. → no change; add it to a second release `3.7.4` → present in both.
5. Invite `eng@` as editor → succeeds; invite `guest@` → refused.
6. Create releases `3.10.0`, `2027.04`, `Spring launch`; open the list. → order `3.10.0`, `3.8.0`, `3.7.4`, then unparsed by target date. Filters by status/project/owner/date work.
7. Sign in as `guest@` and open `/acme/releases` and `GET /api/workspaces/acme/releases/`. → no nav entry; API `404`.

### S2 — Notes and sections (US2)

1. As `eng@`, open a `WEB` work item → "Release note" field under the description; save text; activity shows "release note updated". Enter > 2,000 characters → refused.
2. In the release editor, an item with no note shows a *Draft from work item* (title + first description paragraph), identical on reload.
3. `eng@` (editor, member of `BILL`) adds a `BILL` item. Then `rm@` (owner, not a member of `BILL`) edits that item's note in the release editor → saved; the work item's activity shows `rm@` as actor; `rm@` still cannot open the item in `BILL` (`404`), and the row shows only identifier, title, state, assignees, labels, note.
4. Items labelled `feature`/`improvement`/`bug` land in New/Improved/Fixed; others in Other. Drag one item, add a section intro, reload → kept.
5. Paste an image link from GitHub and from an allowed internal wiki host into a note → preview shows them.

### S3 — Review and scheduled publish (US3, US4)

1. Approval required (default). `rm@` submits → `in_review`; Publish/Schedule disabled.
2. In settings, list `eng@` as an approver. `eng@` (editor of this release) tries to approve → `403 SELF_REVIEW_NOT_ALLOWED`. `admin@` (not owner/editor) sends back without a comment → refused; with comment → `draft`, comment in activity. Resubmit; `admin@` approves → `approved`, approver + time recorded.
3. Schedule for 2 minutes from now in `Europe/Oslo`. → `scheduled`. Until that minute: Space page, release page `/changelog/3.8.0`, feed, widget, preview-less requests, and any `/assets/{id}` URL of its copied images return nothing about it / `404`. No email, no webhook delivery logged.
4. At the minute: within 60 s the release is on page, release page, feed, widget; exactly one email per confirmed subscriber; exactly one `release` webhook delivery in Webhook logs.
5. Race: schedule another release one minute ahead; at the minute, call `POST …/publish/` in a loop from two shells. → one `ReleasePublication(kind=initial)`, one email per subscriber, one webhook delivery.
6. Edit notes of an `approved` release → stays approved; "changed since approval" visible to `admin@` with a diff.
7. Schedule at a non-existent local time (e.g. 2027-03-28 02:30 Europe/Oslo) → `SCHEDULE_TIME_NONEXISTENT`; at an ambiguous one (2027-10-31 02:30) → `SCHEDULE_TIME_AMBIGUOUS` with options; in the past → `SCHEDULE_TIME_IN_PAST` with "Publish now" offered.
8. Patch: create `3.8.1`, publish from `draft` → published, activity says "published without approval". `3.8.0`, `2027.04`, `Spring launch` from `draft` → refused. Schedule a `4.0.1`, rename version to `4.1.0` → auto-unscheduled to `draft`. Turn off "Allow patch releases without approval" → `3.8.2` refused from `draft`.
9. Stop the Celery worker over a scheduled minute, start it 3 minutes later → release publishes right after recovery, never before its time.

### S4 — Public changelog, feed, email (US5)

1. As `admin@`, enable the changelog; set title, logo, accent color, back link. → page served at `/acme/changelog` with branding.
2. Publish a release with one section targeted to `enterprise`. Anonymous browser: page and release page show it without the targeted section; `curl -sI` shows `Cache-Control: public…`.
3. `curl …/acme/changelog/feed.xml` → valid RSS (validate with an RSS validator), ≤ 50 items, only published releases, `guid` = `urn:plane:release:<id>`; targeted section absent.
4. Subscribe `reader@example.com` → one confirmation email; subscribe again within 10 minutes → `202`, no second email. Confirm after 48 h (use `freezegun` in tests / adjust the DB row manually) → refused; confirm in time → active.
5. Publish → one email without targeted content; click unsubscribe (not signed in) → unsubscribed; `List-Unsubscribe-Post` one-click works with `curl -X POST`.
6. Rename a published release and change its version from `3.8.0` to `3.8.5` → page/feed update within 5 minutes; old URL `301`s to the new one; feed `guid` unchanged; no new email.
7. Archive → gone from page/feed/widget; its URL `404`.
8. Disable the changelog → page, feed, widget entries, assets all `404`; re-enable → back, no emails re-sent.

### S5 — Widget, identify, audiences (US6, US8)

1. Settings → Widget: snippet contains slug + `pcw_…` only. Reveal identify secret (admin only; `rm@` gets `403`).
2. Put the snippet in a static test page (`python3 -m http.server` in an empty temp dir). Anonymous → badge, unread count, latest 20 public entries.
3. Sign a token with the identify secret (Python example in [widget-embed.md](./contracts/widget-embed.md)), `audiences: ["enterprise"]`, call `PlaneChangelog.identify(token)` → targeted entries appear; response headers `Cache-Control: private, no-store`.
4. Forged tokens — signed with the widget key, `alg: none`, RS256, expired, `exp−iat = 25h`, `aud` of another workspace → treated as anonymous, no targeted entries.
5. Alternate identified and anonymous loads of the same widget 50 times (script with `curl`) → anonymous responses never contain targeted entries (SC-007).
6. React as identified reader twice with different emoji → one reaction, replaced. Anonymous reaction accepted; anonymous feedback → `SIGN_IN_REQUIRED`. Identified feedback → Intake item `Feedback on Web 3.8.0 — <entry>` in the feedback project, requester = token name/email, linked to the release.
7. Regenerate widget key / rotate secret → old key `404`, old-secret tokens anonymous immediately.
8. Delete audience `enterprise` → content targeted only to it is hidden from everyone, including readers whose token still lists `enterprise`; recreate `enterprise` → still hidden until re-targeted.
9. As `rm@` (Member, not admin), `PATCH /api/workspaces/acme/changelog/settings/` → `403`. Select a feedback project the admin is not a member of → refused.

### S6 — Preview (US7)

1. As `rm@` signed in, open `/acme/changelog` → draft `3.9.0` shown with a "Preview" ribbon (fetched client-side from `/preview/`).
2. Simultaneously in a private window (anonymous) and as `guest@`, reload repeatedly → never see `3.9.0`. `curl` the SSR HTML of the page → no preview content; preview API responses carry `Cache-Control: private, no-store`.

### S7 — Image copy safety (FR-026 – FR-030)

Insert image links in notes pointing to: `http://127.0.0.1/x.png`, `http://169.254.169.254/latest/meta-data/`, a public URL that redirects to `http://10.0.0.5/`, an SVG, an HTML page served as `image/png`, a 12 MB PNG, a slow endpoint (> 30 s), a `octet-stream` PNG from Google Drive, and a private-range wiki host on the internal-hosts list. Publish.

Expected: only the real PNG/JPEG/GIF/WebP images (including the octet-stream one and the listed internal host) appear, served from `/api/public/changelog/acme/assets/…` with `X-Content-Type-Options: nosniff`; every other image is replaced by its alt text; the publish log lists URL + category (`blocked_address`, `not_an_image`, `too_large`, `timeout`) and no response bodies; no request reached loopback/metadata (check with a listener on 127.0.0.1). Adding `127.0.0.1` or `169.254.0.0/16` to internal hosts is refused.

### S8 — External API (FR-046)

With `rm@`'s API key: create a release, paste identifiers (including `BILL-97`) → same uniform unresolved result; approve own release → `403 SELF_REVIEW_NOT_ALLOWED`; activity rows show `via: api`.

## 5. Performance spot checks (SC-005, SC-006)

With a warm cache behind the proxy/CDN: `hey -n 2000 -c 50 http://<host>/spaces/acme/changelog` and `…/api/public/changelog/acme/widget/entries/?key=…` → p95 TTFB < 200 ms / < 150 ms; identified endpoint p95 < 400 ms. Check `X-Cache`/hit ratio at the CDN ≥ 95 % for anonymous widget reads.
