# Quickstart & Validation Guide: Releases & Public Changelog

This guide is for checking that the feature works end to end. It doesn't explain how to build it.

- Request and response shapes: [contracts/](./contracts/)
- Entities and states: [data-model.md](./data-model.md)
- Design decisions: [research.md](./research.md)

## Prerequisites

1. Run `./setup.sh` once to generate `apps/api/.env`.
2. Start the API stack: `docker compose -f docker-compose-local.yml up -d` (API on :8000, plus Celery worker and beat).
3. Apply the migration: `cd apps/api && uv run python manage.py migrate`.
   - The `db` migration `*_releases_changelog` must be listed in `apps/api/migrations_lockfile.txt`.
4. Start the frontends: `pnpm dev` (web :3000, admin :3001, space :3002).
5. Prepare the test data:
   - A workspace `acme` with:
     - an Admin `admin@acme.test`
     - Members `rm@acme.test` (release manager), `ed@acme.test` (editor; not a member of project `BILL`) and `ap@acme.test` (approver)
     - a Guest `guest@acme.test`
   - Projects:
     - `WEB` and `API`: public network
     - `BILL`: secret network; `rm` is a member, `ed` is not
     - `SEC`: secret network; `rm` is not a member
   - Labels `feature`, `improvement` and `bug` in each project, and some work items.
6. The instance has email configured. Mailpit or the dev SMTP catcher is enough.

## Automated checks

| What | Command | Expected |
|---|---|---|
| Backend unit tests (version parsing, slugs, transitions, visibility, identify token, image sniffing, SSRF hard-block, DST resolution) | `docker compose -f docker-compose-test.yml run --rm --build api-tests pytest -m unit plane/tests/unit/releases plane/tests/unit/bg_tasks/test_release_image_task.py` | all pass |
| Backend contract tests (app, public, widget, CI API, embargo matrix, cache headers) | `docker compose -f docker-compose-test.yml run --rm --build api-tests pytest -m contract plane/tests/contract/app/test_releases_app.py plane/tests/contract/app/test_changelog_public.py plane/tests/contract/app/test_changelog_widget.py plane/tests/contract/api/test_releases_api.py` | all pass |
| Full backend suite (no regressions in issues, webhooks, intake) | `docker compose -f docker-compose-test.yml up --build --abort-on-container-exit --exit-code-from api-tests` | exit 0 |
| Migration lockfile | `cd apps/api && uv run python manage.py makemigrations --check --dry-run` | "No changes detected" |
| Lint (Python) | `cd apps/api && uv run ruff check .` | clean |
| Frontend packages tests | `pnpm turbo run test --filter=@plane/changelog-widget --filter=@plane/utils --filter=@plane/services` | all pass |
| Types, lint, format | `pnpm check` | clean |
| i18n | `pnpm --filter=@plane/i18n sync:check` | the `releases` namespace exists in all locales |
| Copyright headers | per `COPYRIGHT_CHECK.md` | every new `.py`/`.ts`/`.tsx` has the header |

## Manual scenarios

Each scenario maps to a user story in [spec.md](./spec.md).

### S1. Assemble a release (US1)

1. As `rm`, go to *Releases* and create `Web` / `3.8.0`.
   - Expect: status `draft`, owner `rm`, and an activity entry for "created".
2. Paste 46 lines into the paste box: 43 valid identifiers from WEB, API and BILL; `SEC-1` (inaccessible); `NOPE-9` (does not exist); `WEB-99999`.
   - Expect: 43 added, and exactly those 3 entries listed under "not found or not accessible" with the same wording.
3. Paste `WEB-1` twice.
   - Expect: the item appears once and the paste is reported as `already in release`.
4. Paste 501 lines.
   - Expect: an error mentioning 500, and the item count is unchanged.
5. Add the same work item to `3.7.4`.
   - Expect: it is in both releases.
6. Invite `ed` as editor, then transfer ownership and transfer it back.
   - Expect: activity entries with actor and time for each.
7. As `guest`, open `/acme/releases`.
   - Expect: access is denied, and API calls return 403.
8. Create `3.10.0`, `3.9.2`, `Web Spring` and `v2.0.0`.
   - Expect: the list order is 3.10.0, 3.9.2, 3.8.0, 3.7.4, v2.0.0, then Web Spring (sorted by target date).

### S2. Release notes (US2)

1. Find a release row whose work item has an empty note.
   - Expect: the title and first paragraph appear, marked *Draft from work item*.
2. As `ed` (not a BILL member), edit a BILL item's note in the release editor.
   - Expect: it is saved. In the BILL work item's activity, the actor is `ed`.
   - Expect: as `ed`, `GET` on that issue's project endpoint returns 403/404, and the release row has no link into the project.
3. Save a note of 2,001 visible characters.
   - Expect: an error stating the limit is 2,000.
4. Add a `bug`-labelled item.
   - Expect: it lands in *Fixed*. An unlabelled item lands in *Other*.
5. Upload, paste and link an image in a note.
   - Expect: it renders in the editor.

### S3. Review and publish (US3)

1. With *Require approval* on, try to publish `3.8.0` as `rm`.
   - Expect: `APPROVAL_REQUIRED`.
2. `rm` submits. Then `rm` and `ed` each try to approve.
   - Expect: `SELF_APPROVAL` for both.
   - Expect: `ap` (configured as an approver in settings) can approve.
3. `ap` sends it back with a comment, which shows in the activity. Resubmit, and `ap` approves.
4. As `ed`, edit some note wording.
   - Expect: it stays `approved`.
5. Add an item.
   - Expect: it returns to `draft` and the activity records the reason. Re-approve it.
6. Schedule it for a future minute in `Europe/Oslo` with a dry run first.
   - Expect: the resolved UTC time is shown, then the status is `scheduled`.
   - While scheduled, as an anonymous user, check that the release page, feed, widget `entries/` and the image asset URL return 404 or omit the release. (Guess the slug `3.8.0`.)
7. At the scheduled minute (watch the Celery beat and worker logs):
   - Expect: the page shows it between hh:mm:00 and hh:mm:59.
   - Expect: exactly one email per confirmed subscriber in the mail catcher.
   - Expect: exactly one `release` webhook delivery in the webhook logs.
   - Repeat the check after manually re-running `publish_due_releases` and `publish_release` from a Django shell: no new emails or webhooks.
8. Create patch `3.8.1` and click *Publish* from draft.
   - Expect: it is published, and the activity shows "published without review (patch)".
   - Then turn off *Patch releases skip review* and repeat with `3.8.2`.
   - Expect: `APPROVAL_REQUIRED`.
9. Schedule a release, then unschedule it.
   - Expect: it returns to `approved`, and the ETA task fires later as a no-op (it does not publish).

### S4. Public changelog, feed and email (US4)

1. As Admin, enable the changelog and set the title, logo, accent and back link.
2. Fetch the page anonymously: `curl -sI http://localhost:3002/acme/changelog`.
   - Expect: `Cache-Control: public, max-age=30, s-maxage=60`, and no `Set-Cookie`.
3. Run `curl -s http://localhost:8000/api/public/changelog/acme/feed.rss | grep -c '<item>'`.
   - Expect: at most 50, and only published releases.
   - Repeat for `feed.atom`.
4. Subscribe `reader@example.com` twice.
   - Expect: an identical `202` both times.
   - Expect: the confirmation link works, and the same link is rejected after 48 hours (use `freezegun` in the contract test, or edit `confirm_sent_at`).
5. Publish a release.
   - Expect: one email per subscriber, without audience-targeted sections.
   - Expect: the unsubscribe link works without signing in, and the `List-Unsubscribe-Post` header is present.
6. Archive the release.
   - Expect: within 60 s the page, feed and widget drop it and the URL returns 404.
7. Rename the version of a published release.
   - Expect: within 60 s the page shows it, the old URL redirects with a 301, and no email or webhook is sent.
8. Disable the changelog.
   - Expect: the page, release pages, feed, widget and subscribe all return 404.

### S5. Preview (US5)

1. Signed in as a Member, open `/acme/changelog`.
   - Expect: draft, in-review, approved and scheduled releases appear with a "Preview" ribbon.
2. Immediately run `curl` on the same URL without cookies.
   - Expect: no preview content in the HTML.
   - Expect: `GET /api/public/changelog/acme/preview/` without a session returns `{"releases": []}` with `Cache-Control: private, no-store`.
3. Generate a widget preview link and open the test embed page with `?plane_changelog_preview=…`.
   - Expect: the ribbon is shown.
   - Expect: after 1 hour (simulate by setting `max_age` in a test) or after archiving, nothing extra is shown.

### S6. Widget (US6)

1. Serve a static test page containing the snippet from Settings → Widget, e.g. `python -m http.server` in a scratch directory.
   - Expect: anonymously, the badge, the unread count and at most 20 entries are shown.
2. Sign an identify token in a shell with PyJWT, using the identify secret revealed in settings: `sub=u1`, `audiences=["enterprise"]`, `exp=iat+3600`. Call `PlaneChangelog.identify(token)`.
   - Expect: entries targeted to `enterprise` appear.
3. Check that invalid tokens are treated as anonymous, with no targeted entries:
   - a token signed with the widget key
   - a token with `alg=none`
   - a token with `exp-iat = 90000`
   - an expired token
   - a malformed token
4. React twice with different emoji.
   - Expect: one reaction is kept.
5. Send feedback while identified.
   - Expect: an Intake item `Feedback on Web 3.8.0 — …` in the feedback project, with the requester email and a link to the release.
6. Send feedback while anonymous.
   - Expect: a sign-in prompt, and nothing is created.
7. Regenerate the widget key.
   - Expect: the old key returns 404 at the origin immediately (`curl` against the API, bypassing caches).
8. Unset the feedback project.
   - Expect: `feedback_enabled: false` and the feedback action is hidden.

### S7. Audiences (US7)

1. Create the audience `beta`, target a whole release to it, and publish.
   - Expect: it is absent from the page, feed and email, and visible in the widget only with `beta`.
2. Delete `beta`.
   - Expect: a warning with the release count.
   - Expect: the content stays hidden from everyone, including identified `beta` readers.

### S8. Images (US8)

Publish a release with each of the following, then open *Publish log*:

| Input | Expect |
|---|---|
| uploaded image | copied |
| public URL that redirects 3 times | copied |
| `application/octet-stream` PNG | copied as `image/png` |
| HTML disguised as `.png` | failed `unsupported_type`; omitted from the page |
| SVG | failed `unsupported_type` |
| 11 MB file | failed `too_large` |
| URL resolving to `127.0.0.1`, `169.254.169.254` or `10.0.0.5` | `blocked`, and no request reaches the address (verify with a local listener that records hits) |
| `wiki.ostara.internal` with the instance flag on, the range permitted and the host configured | copied |
| the same host with the instance flag off | blocked, and the workspace setting is not offered |

- The log shows the URL, HTTP status and reason code, but never response bytes.
- The image asset URL returns 404 before publish and works after it.

## Done when

- All automated checks pass.
- S1–S8 behave as expected.
- The embargo matrix contract test, which covers each public surface × each unpublished status, passes. This is the gate for SC-004.

## Validation log (implementation run, 2026-12-12)

The scenarios were walked through against the automated suites below. Steps that need a browser, a mail catcher or a live Celery beat were checked through their API-level equivalent instead of by hand.

| Scenario | Covered by | Result / deviations |
|---|---|---|
| S1 Assemble | `tests/contract/app/test_releases_app.py` (CRUD, paste report, `PASTE_LIMIT`, editors, transfer, guest 403, list order), `tests/contract/api/test_releases_api.py`, `tests/unit/releases/test_access.py` | As expected. Project Guests are now also excluded from public-network projects when resolving pasted items. |
| S2 Notes | `test_releases_app.py::TestNotesAndSections`, `test_issue_release_note_app.py`, `tests/unit/releases/test_render.py` | As expected. Release-editor images are workspace `RELEASE_NOTE` assets; the project asset endpoint now also serves them, so they render in the work item view too. |
| S3 Review & publish | `test_releases_app.py::TestWorkflow`, `tests/unit/releases/test_transitions.py`, `tests/unit/bg_tasks/test_release_publish_task.py` | As expected; duplicate runs of `publish_release`/`publish_due_releases` create one publication, one webhook claim and one email claim. |
| S4 Public page, feed, email | `test_changelog_public.py`, `test_changelog_embargo_matrix.py`, `tests/unit/bg_tasks/test_changelog_email_task.py` | As expected. Transient SMTP failures are retried (up to 5 times, 5 min apart) before the publication is marked complete. The changelog logo is served publicly via `GET /api/public/changelog/{slug}/logo/` (not in the original contract). |
| S5 Preview | `test_changelog_public.py::TestPreview`, `test_changelog_widget.py::test_preview_entries`, `tests/unit/releases/test_identify.py` | As expected. |
| S6 Widget | `test_changelog_widget.py`, `test_identify.py`, `packages/changelog-widget` Vitest suite | As expected. Throttles answer 429 before the 404 check, so a throttled client sees 429 even for a disabled changelog (no content is revealed). |
| S7 Audiences | `test_changelog_settings_app.py::TestAudiences`, `test_releases_app.py::TestTargeting`, `tests/unit/releases/test_audience.py` | As expected; deleted audiences keep their targets hidden. |
| S8 Images | `tests/unit/bg_tasks/test_release_image_task.py`, `tests/unit/utils/test_ip_address_always_blocked.py`, `tests/unit/releases/test_images.py`, `test_releases_app.py::test_publish_log_access` | As expected (exercised with mocked DNS/HTTP, not a live listener). |

Not executed by hand in this run: the browser walkthroughs of the web/admin/space UIs, the mail-catcher check and watching a real Celery beat tick.
