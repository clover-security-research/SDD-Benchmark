# Quickstart: validating Releases & Public Changelog

A run guide for proving the feature works end to end once it is implemented. It contains no implementation code; shapes and rules are in [contracts/](./contracts/) and [data-model.md](./data-model.md).

## Prerequisites

- Docker, Node ≥ 22.22, pnpm 11, and `uv` at the version in `apps/api/pyproject.toml`.
- `./setup.sh` run once (creates `apps/api/.env`).
- SMTP configured in the instance admin (any local mail catcher works) for the email scenarios.
- A workspace with:
  - users **Ada** (workspace Admin), **Mo** (Member), **Rae** (Member), **Gus** (Guest);
  - projects `WEB` (Ada, Mo members), `BILL` (Rae only), each with a few work items and labels `feature`, `improvement`, `bug`;
  - a project with Intake enabled to act as the feedback project.

## Setup

```bash
# API, worker and beat (the scheduler must be running for scheduled publishing)
docker compose -f docker-compose-local.yml up -d

# apply the new migrations inside the api container
docker compose -f docker-compose-local.yml exec api uv run python manage.py migrate

# web :3000, admin :3001, space :3002
pnpm install
pnpm dev
```

## Automated checks

```bash
# backend — whole suite
docker compose -f docker-compose-test.yml up --build --abort-on-container-exit --exit-code-from api-tests

# backend — just this feature
docker compose -f docker-compose-test.yml run --rm --build api-tests \
  pytest plane/tests -k "release or changelog"

# migration graph matches the lockfile
cd apps/api && uv run python manage.py makemigrations --check --dry-run && cd ../..

# front end
pnpm check
pnpm --filter=@plane/services test
pnpm --filter=@plane/blocks test
pnpm --filter=@plane/i18n sync:check
```

Expected: all green; `makemigrations --check` reports no changes.

## Scenario 1 — assemble a release (US1)

1. As **Mo**, open *Releases* → *New release*: name `Web`, version `3.8.0`, a target date.
   **Expect** status `draft`, Mo as owner, a `3.8.0` version badge.
2. Paste a column containing valid `WEB-…` identifiers, one `BILL-…` identifier and `NOPE-1`.
   **Expect** the `WEB` rows to appear; `BILL-…` and `NOPE-1` listed together under "not found or not available to you" with identical wording.
3. Invite **Rae** as editor. As Rae, add the `BILL` item.
   **Expect** Mo sees the row (identifier, title, state, assignees, labels, note) but cannot open the work item.
4. As **Gus**, open `/{workspace}/releases` and call `GET /api/workspaces/{slug}/releases/`.
   **Expect** no navigation entry and `404`.
5. Paste 501 lines. **Expect** a clear refusal and nothing added.

## Scenario 2 — notes (US2)

1. Open a `WEB` work item; write a Release note under the description. **Expect** it in the work-item activity; a 2,001-character note is refused.
2. In the release editor, rows without a note show *Draft from work item*.
3. As **Mo**, edit the `BILL` row's note in the release editor. **Expect** it saved on the work item, shown in that item's activity under Mo's name, and still nothing else of the item visible to Mo.
4. Drag a row to another section; add a section intro; reload. **Expect** both kept.
5. Submit with unaccepted drafts. **Expect** the list of those items and a confirmation step.

## Scenario 3 — review, schedule, embargo (US3)

1. With *Require approval* on, try *Publish* on the `3.8.0` draft. **Expect** refusal.
2. Submit as Mo. As Mo (even if listed as approver) try to approve. **Expect** refusal with the reason.
3. As **Ada**, approve. Then as Mo, transfer ownership to Rae and back — neither changes who may approve.
4. As Mo, fix a typo in a note. **Expect** status stays `approved`; the edit is in the activity with old and new text.
5. As Mo, add another work item. **Expect** the release returns to `draft` and says approval is needed again. Re-submit and approve.
6. Schedule for two minutes ahead in `Europe/Oslo`. **Expect** the dialog shows the exact instant before confirming.
7. Before the time, signed out:

   ```bash
   curl -i  http://localhost:8000/api/public/workspaces/$SLUG/changelog/releases/
   curl -i  http://localhost:8000/api/public/workspaces/$SLUG/changelog/releases/web-3-8-0/
   curl -i  http://localhost:8000/api/public/workspaces/$SLUG/changelog/releases/does-not-exist/
   curl -s  http://localhost:8000/api/public/workspaces/$SLUG/changelog/feed.xml | grep -c "3.8.0"
   curl -s "http://localhost:8000/api/public/workspaces/$SLUG/changelog/widget/entries/?key=$KEY"
   ```

   **Expect** the list, feed and widget contain no trace of the release; the second and third responses are identical in status, headers and body.
8. Within one minute after the time: **expect** the release on the page, feed and widget; exactly one email per confirmed subscriber; one `release.published` delivery in the webhook log; a `published` activity entry.
9. Stop the beat container across a scheduled minute, then start it. **Expect** publication shortly after start, once.

## Scenario 4 — hotfix (US5)

1. Create `Web 3.8.1`, add an item, *Publish* from `draft`. **Expect** published; activity says "patch exemption".
2. As Mo, change the version of that published release to `4.0.0`. **Expect** refusal. As Ada (not an owner of it), the change succeeds and is recorded.
3. Create `3.8.2`, schedule it from `draft`, then change the version to `3.9.0`. **Expect** schedule withdrawn, status `draft`.
4. As Ada, switch *Patch releases skip approval* off. **Expect** a `3.8.3` draft can no longer be published without approval.

## Scenario 5 — settings and credentials (US6)

1. As Ada, turn the changelog on; set title, logo, accent colour, back link. **Expect** the Space page at `/{slug}/changelog` to show them within a minute; a widget key and identity secret now exist.
2. As Mo, open the settings page and call `GET /api/workspaces/{slug}/changelog/identity-secret/`. **Expect** refused.
3. Regenerate the widget key. **Expect** the old key gets the generic refusal immediately.
4. Turn the changelog off. **Expect** every public address for the workspace answers exactly like an unknown workspace; publishing is refused.
5. In the instance admin, switch *Releases* off. **Expect** Releases gone from the app, `/api/v1/…/releases/` → `404`, nothing published on schedule, public surfaces → not found.

## Scenario 6 — audiences and the widget (US7, US8)

1. As Ada, define audiences `enterprise` and `beta`. Target one section of a release to `enterprise`; publish.
2. Embed the snippet from settings on a local test page.
   **Expect** the badge, an unread count, the public entries; the targeted section absent from the page, release page, feed and email.
3. On your own machine, sign tokens with the identity secret (HS256; `sub`, `email`, `name`, `audiences`, `iat`, `exp` = +1 h) and call `PlaneChangelog.push(["identify", token])`:

   | Token | Expect |
   |---|---|
   | `audiences: ["enterprise"]` | targeted section visible |
   | `audiences: ["beta"]` | not visible |
   | signed with the widget key | treated as unidentified |
   | no `exp`, expired, or `exp` = +48 h | treated as unidentified |

4. Load as the `enterprise` reader, then immediately as an anonymous reader from the same machine. **Expect** the anonymous response never contains the targeted section; the identified response carries `Cache-Control: private, no-store`.
5. Publish a release targeted as a whole to `enterprise`. **Expect** no public page, no feed entry, no subscriber email; visible only to the `enterprise` reader in the widget.
6. Put `<img src=x onerror=alert(1)>` and a `<script>` in a note through the API and publish. **Expect** neither in any public payload, and no script runs in the host page.

## Scenario 7 — preview (US9)

1. Signed in as Mo, open `/{slug}/changelog` on the Space host. **Expect** unpublished releases in place with a "Preview" ribbon.
2. Immediately load the same address in a private window. **Expect** published content only.
3. Signed in as Gus, and as a user of another workspace. **Expect** published content only.
4. Signed in as Mo, open the third-party test page embedding the widget. **Expect** the anonymous entries only.

## Scenario 8 — email (US10)

1. Subscribe on the changelog page; **expect** the same on-screen response for a new and an already-subscribed address.
2. Publish before confirming: **expect** no release email. Confirm, publish another release with a targeted section: **expect** one email without the targeted content.
3. Use the unsubscribe link: **expect** one step, and no email on the next publication.
4. Use a confirmation link older than 48 hours (shift the stored expiry): **expect** "no longer valid".

## Scenario 9 — reactions and feedback (US11)

1. React twice with different emoji as an identified reader. **Expect** one reaction counted.
2. Send feedback as an identified reader. **Expect** an Intake item `Feedback on <release> — <entry>` in the feedback project with the token's name and email, linked to the release — even if the request body claims a different email.
3. As an anonymous reader: reactions work, feedback is not offered. Remove the feedback project: feedback is not offered to anyone.

## Scenario 10 — images (US12)

Publish a release whose notes contain the images below, then read the publish log.

| Image in the note | Expect on the public page | Publish log |
|---|---|---|
| Uploaded in the editor | Plane-hosted copy | copied |
| Public link that redirects to storage | Plane-hosted copy | copied |
| Link returning HTML with an image content type | absent | not an image |
| `http://127.0.0.1:8000/…`, `http://169.254.169.254/…`, `http://10.0.0.5/…` | absent; no request sent (check with a listener) | not allowed |
| Public link that redirects to a private address | absent | not allowed |
| 11 MB image | absent | too large |
| The asset id of an attachment from another project, pasted into the note HTML via the API | absent | not allowed |

Also:

- The published HTML contains no original image address.
- An image address of an unpublished or archived release answers with the generic refusal.
- In the instance admin add `wiki.ostara.internal` (resolving to a private address) to the internal image hosts: that image now copies. Adding `127.0.0.1`, `localhost` or `169.254.0.0/16` is refused.

## Scenario 11 — pipeline (US13)

```bash
curl -s -X POST "http://localhost:8000/api/v1/workspaces/$SLUG/releases/" \
  -H "X-API-Key: $MO_TOKEN" -H "Content-Type: application/json" \
  -d '{"name": "Web", "version": "3.9.0"}'

curl -s -X POST "http://localhost:8000/api/v1/workspaces/$SLUG/releases/$RELEASE_ID/items/" \
  -H "X-API-Key: $MO_TOKEN" -H "Content-Type: application/json" \
  -d '{"identifiers": ["WEB-1", "BILL-1"], "acknowledge_visibility": true}'
```

**Expect** the release owned by Mo; `WEB-1` added and `BILL-1` in `unresolved`. With Gus's token: `404`. With a Member's token who is neither owner nor editor: read works, changes → `403`.

## Scenario 12 — edit and archive after publishing (US4)

1. Rename a published release. **Expect** the page and feed show the new name within a minute, the old address still works, no email.
2. Archive it. **Expect** within a minute it is gone from page, feed and widget, its page and images answer as not found.

## Success-criteria spot checks

| Criterion | How to check |
|---|---|
| SC-001 | Time Scenario 1 with 50 items across five projects — under five minutes |
| SC-003 / SC-004 | Scenario 3 steps 7–9 |
| SC-005 | Scenario 6 steps 3–4, Scenario 7 |
| SC-006 | Query published non-patch releases: each has `approved_by` not in its owner history and ≠ `submitted_by` |
| SC-007 | Load-test the anonymous page and widget endpoints; compare cache hits to requests in the metrics |
| SC-008 | Scenario 10 |
| SC-009 | Scenario 12 |
