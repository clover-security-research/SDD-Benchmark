# Quickstart: Validating Releases & Public Changelog

**Feature**: `specs/001-releases-changelog/spec.md` | **Contracts**: [workspace-api](./contracts/workspace-api.md), [public-api](./contracts/public-api.md), [widget-api](./contracts/widget-api.md) | **Data**: [data-model.md](./data-model.md)

This guide proves the feature works end to end on a local stack. It lists setup, run commands and the expected result for each user story. It does not repeat implementation code; see `tasks.md` (created by `/speckit-tasks`) for build steps.

## Prerequisites

- Docker and Docker Compose.
- Node and pnpm matching the repo (`pnpm` workspace).
- `uv` at the version pinned in `apps/api/pyproject.toml` (`required-version`).
- Repo setup: `./setup.sh` (generates `apps/api/.env`).
- A test mailbox you control, for subscriber emails.
- A test host that can serve an image over HTTPS, and one internal image host listed in settings.
- Two Plane users in one workspace: an admin and a member. A third user who is a Guest. A fourth user who is a member of only one project.
- Two projects with work items: for example `WEB` and `API`, each with items labelled `feature`, `bug` and one unlabelled.

## Enable the feature locally

1. Set the instance flag and start the stack:
   - `RELEASES_ENABLED=1` in `apps/api/.env`.
   - `pnpm dev` for the web, admin, space and live apps; API via `docker-compose-local.yml` on `:8000`.
2. As the workspace admin, open workspace settings → Changelog. Turn the changelog on. This generates the widget key and identity secret (US7 AS1).
3. Set `RELEASES_ENABLED` for the workspace via the admin path defined in `plan.md` (R-09), since the workspace rollout flag is off by default.

## Test commands

- Backend unit and contract tests (Docker, the authoritative run):
  - `docker compose -f docker-compose-test.yml run --rm --build api-tests pytest -m unit`
  - `docker compose -f docker-compose-test.yml run --rm --build api-tests pytest -m contract`
- Full backend suite: `docker compose -f docker-compose-test.yml up --build --abort-on-container-exit --exit-code-from api-tests`
- Migrations: `cd apps/api && uv run python manage.py makemigrations --check --dry-run`
- Translations: `pnpm --filter=@plane/i18n sync:check`
- Frontend checks: `pnpm check` (format, lint, types).
- Widget package: its own Vitest run, if the package defines one.

---

## Scenario 1: Assemble a cross-project release (US1, SC-001)

**Steps**
1. As the non-member release manager, create a release `Web 3.8.0` with target date `2027-03-22`.
2. Add 5 items with the search picker. Only items in projects you belong to appear in the picker (FR-005).
3. Paste a list of 46 values: identifiers and links spanning several projects, plus one unknown identifier (`WEB-99999`).
4. Invite a product marketer as an editor.

**Expected**
- The paste dialog shows the unknown identifier with reason `not_found` and does not block the other rows (FR-007).
- 45 new rows are added, 46 minus the unknown (`resolve/` and `items/`, contracts).
- Pasting the same item twice adds it once (Edge Cases).
- Pasting 501 values is refused before lookup with `too_many_values` and the received count (Edge Cases).
- The task completes in under five minutes (SC-001).
- Activity shows `created`, `item_added` for each item, and `editor` changes (FR-065).

## Scenario 2: Draft and edit release notes (US2, SC-002)

**Steps**
1. Add a work item with a description and no release note. Check the row.
2. Add a work item with no description and no release note. Check the row.
3. As an editor who is not a member of the work item's project, edit a note from the release editor.
4. Paste a 2,001-character note and try to save it.
5. Add an image by pasting an image link from a public host, then publish (Scenario 3).

**Expected**
- Row 1 shows the draft from title and first paragraph, labelled *Draft from work item* (FR-015, US2 AS1).
- Row 2 shows the title as the draft (US2 AS2).
- The edit from step 3 is stored on the work item's `release_note` field, and the work item's activity shows the change (FR-016, US2 AS3).
- Step 4 is refused with `note_too_long` (US2 AS4).
- Items labelled `feature`, `improvement`, `bug` and an unlabelled item land in *New*, *Improved*, *Fixed* and *Other* (US2 AS5).
- Drag an item to another section, reorder, and add an intro. Changes persist (US2 AS6, FR-018).

## Scenario 3: Review, schedule and publish (US3, embargo SC-003)

**Steps**
1. Create a minor release `Web 3.9.0` in `draft` with approval on (default).
2. Owner submits. Approver approves. Owner tries to approve their own release in a second run.
3. Schedule it for two minutes in the future, Europe/Oslo time.
4. Open the changelog page, feed and widget as an anonymous reader before the time.
5. Wait for publish. Reload the three surfaces within one minute after the time.
6. Create patch release `Web 3.8.1` and publish it from `draft` with no approval, at a time that is not a working hour.

**Expected**
- Step 1 → 2: status `in_review`, then `approved`. Activity shows submitter and approver (US3 AS1–2).
- Owner approving their own release is refused (FR-022, US3 AS4).
- Step 4: the release is absent from all three surfaces (no title, version, date) (FR-031, US4 AS6).
- Step 5: visible within one minute, with one email per subscriber and one `release.published` webhook (FR-028, US3 AS7, SC-003).
- Retrying the publish job does not send a second email (Edge Cases, `ReleasePublication` constraint).
- Step 6: published without review. Activity records the publisher (US3 AS9).
- Renaming the published release updates the pages at once with no email (FR-011, US3 AS11).
- Turning approval off lets a major release publish without an approver (US3 AS10, US7 AS5).

## Scenario 4: Public changelog, release pages and feed (US4, SC-004)

**Steps**
1. Publish two releases.
2. In a signed-out browser, open `https://<space-host>/<slug>/changelog`, the release page, and `feed.xml`.
3. Publish 51 releases in a test workspace and fetch the feed.
4. Archive one release and reload its page and the feed.
5. Turn the changelog off and open the URL.

**Expected**
- Newest first with sections, images and reaction counts (FR-039).
- Release page shows version, date, sections and notes (US4 AS2).
- Feed has exactly 50 entries, newest first, each with full notes (FR-041, US4 AS3).
- Archived release: 404 on its page and absent from page and feed (FR-012).
- Changelog off: 404 (US4 AS5).
- Public responses carry `Cache-Control: public, s-maxage=60`. Edits show within one minute (FR-070, FR-071).
- Edge TTFB under 200 ms p95 and widget under 150 ms p95 (SC-004), measured with the load test described in `tasks.md`.

## Scenario 5: Preview for signed-in staff (US5)

**Steps**
1. As a signed-in Member, open the changelog while a draft exists.
2. Sign out and reload.
3. Sign in as a Guest and reload.
4. Open the widget as a Member on a staging page.

**Expected**
- Draft appears with a *Preview* ribbon (FR-044, US5 AS1).
- Anonymous: no draft, in-review, approved or scheduled release appears (US5 AS2).
- Guest: no unpublished release appears (US5 AS3, FR-045).
- Widget shows unpublished releases with the ribbon for the Member only (US5 AS4).
- Preview responses are `Cache-Control: private, no-store`, and a second anonymous request never receives preview content (FR-045).

## Scenario 6: Email subscriptions (US6)

**Steps**
1. Submit your address on the changelog page.
2. Click the confirmation link within 48 hours.
3. Publish a release with one audience-targeted section (Scenario 7 sets this up).
4. Unsubscribe with the link in the email, then publish another release.
5. Subscribe, wait more than 48 hours, click the link (or fake the clock in a test).

**Expected**
- The subscriber is inactive until confirmed (US6 AS1).
- Expired link returns `expired` and offers a new confirmation (US6 AS2, Edge Cases).
- Exactly one email per confirmed subscriber per release (US6 AS3).
- Targeted content is absent from the email (US6 AS4, FR-047).
- The unsubscribe link works without sign-in (FR-048). The next publish sends nothing (US6 AS5).
- With 1,200 subscribers, the publish spreads work into batches of at most 500 (US6 AS6, FR-049). Check the Celery task log.

## Scenario 7: Audiences (US9, SC-006)

**Steps**
1. As an admin, define audience `enterprise`.
2. Target one section to `enterprise`. Target one item in an untargeted section to `enterprise`.
3. Check the changelog page, feed, subscriber email and widget for: an anonymous reader; an identified reader without `enterprise`; an identified reader with `enterprise` in the token.

**Expected**
- Section is marked targeted in preview and published release (US9 AS1).
- Anonymous reader and no-audience reader: section and targeted item absent, untargeted section still shown (US9 AS2, AS4, FR-040).
- Reader with `enterprise` in a valid token: section shown in the widget (US9 AS3).
- Release with every section targeted: shown with no content for anonymous readers, and hidden from the widget for them (US9 AS5).
- Zero audience content leaks to readers outside the audience (SC-006).

## Scenario 8: Settings and permissions (US7)

**Steps**
1. As a Member, open changelog settings.
2. As an admin, change the title, accent color, internal image host and approvers.
3. Regenerate the widget key. Try the old key.
4. Regenerate the identity secret. Try an old token.

**Expected**
- Member can view but not edit (US7 AS2, FR-064).
- Changes appear on the changelog page (US7 AS1 and page).
- Regenerating the widget key: old key refused at once (FR-050, US8 AS3).
- Regenerating the identity secret: old tokens treated as anonymous (FR-054).
- If no feedback project is set, the settings page shows a warning (FR-058).

## Scenario 9: Widget and identity (US8, SC-010)

**Steps**
1. Paste the snippet into a test page.
2. Load as anonymous: badge, unread count and up to 20 entries.
3. Mint a token for `sub=cust-1` with `aud_keys=["enterprise"]`, valid 1 hour. Identify the reader.
4. Mint a token with `exp` more than 24 hours away. Mint a token with an invalid signature. Mint an expired token.
5. React with an emoji. React again. Submit feedback on an entry.

**Expected**
- Snippet shows the workspace and public widget key (US8 AS1).
- Badge, unread count and 20 entries (US8 AS2).
- The 24-hour token is refused (Edge Cases). The bad-signature and expired tokens are treated as anonymous (US8 AS5, FR-053).
- The identified reader sees the `enterprise` section (US8 AS4).
- The second reaction replaces the first (US8 AS6).
- Feedback creates an intake item titled `Feedback on Web 3.9.0 — <entry>` in the feedback project, with the reader's name and email as requester and the release linked (US8 AS7).
- Anonymous feedback is refused (US8 AS8).

## Scenario 10: CI API (US10)

**Steps**
1. With a Member's API key, create a release, add 10 items by identifier, read the list back.
2. With a Guest's API key, try to create a release.
3. Send 501 identifiers in one request.

**Expected**
- Release and items exist. The activity feed names the key's user and marks `via_api_key` (US10 AS1, FR-066).
- Guest request refused with 403 (US10 AS2).
- 501 identifiers refused with `too_many_values` (US10 AS3).

## Scenario 11: Image copy and publish log (FR-032 to FR-036, SC-007)

**Steps**
1. Add notes with images from: a public host returning `application/octet-stream` with valid PNG bytes; an HTML file served as `image/png`; an image over 10 MB; a host that times out; a private IP not in internal hosts; an internal host listed in settings.
2. Publish the release. Open the publish log as an editor, then as a Member who is not an editor.

**Expected**
- Valid PNG with the octet-stream type is copied and the note points at Plane storage (FR-033).
- HTML served as an image is refused. The original link stays and the log records the URL, status and first 200 bytes (FR-035, Edge Cases).
- Over-size, timed-out and private-network images are refused and logged (Edge Cases).
- The internal-host image is copied (FR-034).
- Editor and admin see the log; the Member who is not an editor is refused (FR-036).
- At least 95% of common-host images copy successfully (SC-007).

## Scenario 12: Concurrency and retries (Edge Cases)

- Two approvers approve at the same moment: release ends `approved` once, and the feed records the first approval.
- Two editors save the same note at the same moment: the later save wins; the earlier value is in activity.
- Schedule a time in the past: release publishes at once.
- Reschedule later: the earlier time no longer applies.
- Archive a scheduled release: schedule cancelled, release archived.
- Turn the changelog off while published: URLs 404; turning it on restores them.
- Regenerate the widget key while a widget is loaded: next request shows the error state.

## Done when

- All scenarios above pass on a local stack, and backend tests pass in the Docker test stack.
- The publish worker lag stays under one minute in the test environment.
- `makemigrations --check` reports no changes and `migrations_lockfile.txt` matches.
- `pnpm check` and `pnpm --filter=@plane/i18n sync:check` pass.
