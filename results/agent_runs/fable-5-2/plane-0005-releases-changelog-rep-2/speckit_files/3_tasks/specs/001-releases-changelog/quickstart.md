# Quickstart: validating Releases & Public Changelog

**Feature**: `001-releases-changelog` · Contracts: [contracts/](./contracts/) · Data: [data-model.md](./data-model.md)

A run guide for proving the feature works end to end once it is implemented. It contains no implementation code.

## Prerequisites

- Docker, pnpm, and uv at the version required by `apps/api/pyproject.toml`.
- `./setup.sh` run once (creates `apps/api/.env`).
- For email scenarios: SMTP configured in the instance admin, or a local mail catcher.

## Setup

```bash
# Backend + database + storage + worker + beat
docker compose -f docker-compose-local.yml up --build

# Frontends: web :3000, admin :3001, space :3002
pnpm install
pnpm dev
```

Apply the migration (the local stack runs migrations on start; to run by hand: `cd apps/api && uv run python manage.py migrate`).

Check that the migration lockfile matches: `git diff --exit-code apps/api/migrations_lockfile.txt` after `uv run python manage.py makemigrations --check`.

Test data: one workspace `acme` with

- users: `admin@` (workspace Admin), `owner@`, `editor@`, `approver@`, `other@` (Members), `guest@` (Guest);
- projects: `WEB` (public), `IOS` (public), `SEC` (private; only `other@` is a member);
- labels `feature`, `improvement`, `bug` in `WEB`; a few work items in each project.

## Automated checks

```bash
# API: whole suite
docker compose -f docker-compose-test.yml up --build --abort-on-container-exit --exit-code-from api-tests

# API: only this feature
docker compose -f docker-compose-test.yml run --rm --build api-tests \
  pytest plane/tests/unit/utils/releases plane/tests/unit/bg_tasks/test_release_*.py \
         plane/tests/contract/app/test_release_*.py plane/tests/contract/app/test_changelog_*.py \
         plane/tests/contract/api/test_release_*.py

# Widget package
pnpm --filter=@plane/changelog-widget test

# Everything else
pnpm check
pnpm --filter=@plane/i18n sync:check
```

Expected: all pass; `pnpm check` reports no new lint warnings; every locale has the new keys.

## Scenarios

Each scenario lists the story it proves. "Signed out" means a private browser window or `curl` with no cookies.

### 1. Assemble a release (Story 1)

1. As `owner@`, open **Releases** in the sidebar and create `Web` / `3.8.0` with a target date.
   → Status `draft`, version badge `3.8.0`, you are owner.
2. Add two items with the picker; then paste a list mixing `WEB-1`, `web-2`, `IOS-1`, a work-item link, a blank line, `WEB-99999` and `SEC-1`.
   → The valid ones appear as rows. `WEB-99999` and `SEC-1` are shown together under "could not be added" with no explanation.
3. Paste 501 entries. → Nothing is added; the limit is stated.
4. Invite `editor@` as editor; try to invite `guest@`. → First works, second is refused.
5. As `guest@`, open `/acme/releases`. → Access denied.

### 2. Notes (Story 2)

1. On `WEB-1`, fill in **Release note** under the description. Leave `WEB-2` empty.
2. In the release editor: `WEB-1` shows the note; `WEB-2` shows text from its title and first paragraph marked *Draft from work item*. Items sit under *New / Improved / Fixed / Other* by label.
3. As `other@` (member of `SEC`), add `SEC-1` to the release. As `editor@` (not in `SEC`), edit its note in the release editor.
   → Saved; `SEC-1`'s activity shows `editor@` changed the Release note; nothing else on `SEC-1` changed. `editor@` still cannot open `SEC-1`.
4. As `approver@` (not editor, not in `SEC`), list the release items. → `SEC-1` shows identifier and note only.
5. Save a note containing `<script>alert(1)</script><img src=x onerror=alert(1)>`. → Stored and shown without script or handlers on every surface.

### 3. Review, schedule, embargo (Story 3)

1. Settings → Changelog: turn the changelog on; add `approver@` as approver. Approval is required by default.
2. As `owner@` submit. → `in_review`. As `owner@` or `editor@` try to approve (make one an approver first). → Refused. As `approver@` approve. → `approved`.
3. Schedule for three minutes ahead in `Europe/Oslo`. Try a past time. → Past time refused.
4. Before the time, signed out:

   ```bash
   curl -i http://localhost:8000/api/public/workspaces/acme/changelog/
   curl -i http://localhost:8000/api/public/workspaces/acme/changelog/releases/3-8-0/
   curl -i http://localhost:8000/api/public/workspaces/acme/changelog/releases/no-such-release/
   curl -i http://localhost:8000/api/public/workspaces/acme/changelog/feed.xml
   ```

   → The release is absent from the list and feed. The second and third responses are identical (`404`, same body).
5. Within one minute after the time → the release is on the page, in the feed and in the widget; the activity feed shows who submitted, approved and that the system published it.
6. Edit the wording of an approved release → stays `approved`, marked "edited since approval". Add an item → back to `in_review`, unscheduled.

### 4. Public page and feed (Story 4)

1. Signed out, open `http://localhost:3002/spaces/acme/changelog` (path depends on the Space base path) and the release page. → Branding applied, sections in order, images load from Plane addresses only.
2. Fix a typo in the version of the published release. → Page and feed show it; the old address leads to the new one; no email is sent.
3. Archive the release. → Gone from page, feed and widget within a minute; its address is `404`.
4. Turn the changelog off. → Every public address above is `404`. Turn it back on. → Published releases return.

### 5. Hotfix (Story 5)

1. With **Patch releases skip review** off: as `owner@` create `Web` / `3.8.1` and try to publish from draft. → Refused.
2. Turn it on and publish. → Published; approvers are notified; activity says "not reviewed".
3. Create `2027.04` and try the same. → Refused.

### 6. Widget (Story 6)

1. Copy the snippet from Settings → Changelog → Widget into a static HTML page served from another origin (for example `python3 -m http.server 5555`).
   → Badge with unread count and the latest public entries.
2. Regenerate the widget key and reload the test page. → No entries.
3. Call the entries endpoint with the key of a different workspace. → `404`.

### 7. Audiences, identity, reactions, feedback (Story 7)

1. Define audience `enterprise`. Target one section to it, get the change approved, publish.
2. Signed out: the section is absent from page, release page, feed and `GET …/widget/entries/`.
3. On the test page call `PlaneChangelog.identify(token)` with a token signed with the **identity signing secret**:
   - with `audiences: ["enterprise"]` → the section appears;
   - with `audiences: []` → it does not;
   - signed with the **widget key**, or expired, or without `exp`, or with a 48-hour lifetime → treated as anonymous.
4. React twice to one entry as the same reader. → One reaction, the latest.
5. Set a feedback project with Intake on. Send feedback as the identified reader. → An Intake item `Feedback on Web 3.8.0 — <entry>` with the reader's name and email. As an anonymous reader → refused.
6. Load the widget as the `enterprise` reader, then immediately as an anonymous reader from another browser. → The anonymous reader gets public entries only.

### 8. Preview (Story 8)

1. As `owner@`, with a draft release, open the changelog page. → The draft is shown in place with a "Preview" ribbon.
2. Immediately open the same address signed out, and fetch it with `curl`. → No trace of the draft in the HTML or in any request the page makes.
3. As `guest@` open the page. → Published content only.
4. In Plane choose "Preview in widget" and enter the test page's address. → The widget shows the draft with a ribbon. Open the test page in a browser that is signed in to Plane but did not use the action. → No preview.

### 9. Email (Story 9)

1. Subscribe on the changelog page; submit the same address again. → Identical response both times; one confirmation message.
2. Publish a release before confirming. → No release email.
3. Confirm, publish another release. → Exactly one email, public notes only, images from Plane. Trigger publish twice quickly (double-click, or call the endpoint twice). → Still one email.
4. Edit the published release's name. → No email.
5. Use the unsubscribe link. → Unsubscribed without sign-in; next release sends nothing.

### 10. Settings, rollout, images (Story 10)

1. As `owner@` (Member) open Settings → Changelog and call any `changelog/settings/…` endpoint. → Denied.
2. In the instance admin turn **Releases** off. → The sidebar item disappears; app and public addresses are `404`.
3. Images at publish. Put these in notes and publish:
   - a public PNG address → copied; the published note uses a Plane address;
   - `http://127.0.0.1:8000/`, `http://169.254.169.254/latest/meta-data/`, an address that redirects to one of those → omitted; publish log says "not allowed";
   - a public address that returns HTML with an image content type → omitted; "not an image";
   - an image larger than the limit → omitted; "too large".

   The rest of the release publishes. The publish log shows address and reason only and is visible to owner, editors and admins.
4. Self-managed only: set `RELEASE_IMAGE_ALLOWED_HOSTS=wiki.example.internal`, restart, and publish a note with an image from that host. → Copied. With the same host resolving to `127.0.0.1` → still refused.

## Performance spot check (SC-007)

With one published release and the caches warm, measure 200 anonymous requests each to `GET …/changelog/` and `GET …/widget/entries/?key=…`.
Expected: 95th percentile under 200 ms and 150 ms; after the first request the API log shows cache hits for at least 95% of widget requests.

## Teardown

```bash
docker compose -f docker-compose-test.yml down -v
docker compose -f docker-compose-local.yml down
```
