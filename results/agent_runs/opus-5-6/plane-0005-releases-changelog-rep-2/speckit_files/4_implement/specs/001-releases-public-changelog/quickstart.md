# Quickstart: validating Releases & Public Changelog

Contracts: [app](./contracts/app-api.md), [automation](./contracts/automation-api.md), [public](./contracts/public-api.md), [widget](./contracts/widget-embed.md), [events](./contracts/events.md). Rules: [data-model.md](./data-model.md).

## Setup

```bash
./setup.sh                                               # once, creates apps/api/.env
docker compose -f docker-compose-local.yml up --build    # API :8000, worker, beat, release worker
pnpm install && pnpm dev                                 # web :3000, admin :3001, space :3002
```

1. In the admin app, turn on **Releases**.
2. Create a workspace `acme` with users: Alma (Admin), Rui (Member), Ada (Member), Gus (Guest).
3. Create five projects: Rui belongs to two, two are public, and `SEC` is secret with only Alma in it.
4. In **Settings → Changelog**, turn the changelog on, add Ada as approver, create the audience `enterprise` and create the identity secret.
5. For email, point the instance's mail settings to a local mail catcher.

## Automated checks

```bash
docker compose -f docker-compose-test.yml run --rm --build api-tests pytest -k "release or changelog"
pnpm turbo run test --filter=@plane/changelog-widget --filter=@plane/services
pnpm check
pnpm --filter=@plane/i18n sync:check
cd apps/api && uv run python manage.py makemigrations --check --dry-run
```

Expected: all pass. The suite must include these groups:

| Group | Proves |
|---|---|
| Leak matrix: public route × status × reader type | SC-004, SC-005 |
| Permission parity: app and automation API | FR-006 |
| Transition table, every allowed and refused pair | FR-009 |
| Concurrency: two publishes, publish against unschedule, approve against edit | FR-049 |
| Image fetch against a local test server: redirects, private and metadata addresses, DNS change, slow and oversized bodies, HTML as PNG, SVG | FR-029 to FR-033 |
| Identity: wrong algorithm, expired, 25 hours, other workspace, widget key as secret, empty secret | FR-069, SC-006 |

## Manual scenarios

### 1. Assemble (US1)

As Rui, create `Web` `3.8.0`. Paste 46 identifiers from the four non-secret projects, plus one unknown and one from `SEC`.
**Expected**: rows for the available items. The unknown and the `SEC` item are listed together with the same wording. Rows show *Draft from work item*. Notes are grouped into New, Improved, Fixed and Other. As Gus, the page, `GET /api/workspaces/acme/releases/` and the automation API are refused.

Then turn on "Available to releases" for `SEC`, add the item and turn it off again. Rui now sees "Item from a private project", also in the activity feed.

### 2. Review and embargo (US2)

1. Rui submits. Rui cannot approve. Transfer ownership to Ada: Ada cannot approve either. Alma, who has not touched it, approves.
2. Schedule it 3 minutes ahead in `Europe/Oslo` and confirm the UTC time shown.
3. Until then, in a signed-out browser, run:

   ```bash
   S=http://localhost:3002/spaces/acme/changelog
   curl -si $S; curl -si $S/feed.xml; curl -si $S/<slug>; curl -si $S/does-not-exist-aaaaaaaa
   curl -si http://localhost:8000/api/public/widget/<widget_key>/entries/
   ```

   **Expected**: no trace of the release. The last two page responses have the same status, headers and body, apart from `Date` and the requested address.
4. **Expected** within 60 s after the time, and never before: visible on the page, feed and widget. One email per subscriber and one webhook call.
5. On a second release: approve, then reword a note (approval stays), then move an item from an `enterprise` section to a public one (warning, then back to draft).
6. Stop `beat` for two minutes over a scheduled time, then start it. **Expected**: published once, and the delay is recorded.

### 3. Public changelog (US3)

Target one section to `enterprise` and publish. **Expected**: no heading, gap or count on the page or feed. Rename the release: the old address redirects and no email is sent. Archive it: address, image and feed entry are gone within 60 s.

### 4. Hotfix (US4)

Publish `Web 3.8.1` from draft as Rui: it goes live, is marked *published without review* and approvers are notified. `Web 4.0.1` is refused with a reason. Schedule `Web 3.8.2`, rename it to `Core`: the schedule is cancelled.

### 5. Widget and identity (US5)

Serve a page from another origin with the snippet. Compare anonymous, `audiences: ["enterprise"]` and `audiences: ["other"]`.
**Expected**: only the matching reader sees targeted entries. Reloading as anonymous right afterwards shows none. A token signed with the widget key gives anonymous content. React twice: one reaction counts. Feedback creates a pending Intake item with name, email and link. Regenerate the secret: the old token is anonymous at once. Stop Space: the host page still works and shows no errors.

### 6. Images (US6)

Paste a GitHub user-attachment link, a link to `http://169.254.169.254/`, a link redirecting to `http://127.0.0.1/`, a sign-in page and an SVG.
**Expected**: the first is copied. The others fail with a category and no returned content. On the published page, the browser's network tab shows no request to an original host.

### 7. Preview (US7)

As Rui, open the changelog with a scheduled release: a Preview ribbon appears. In a private window at the same moment: nothing. View source as Rui: the HTML from the server does not contain the release. Start a widget preview, then remove Rui from the workspace: the preview stops.

### 8. Email (US8)

Subscribe, subscribe again (same message), confirm, publish a partly targeted release, unsubscribe with one click. **Expected**: one confirmation, one release email without targeted content, and none after unsubscribing. Opening the confirmation link without pressing the button does not confirm.

## Performance checks

| Check | Target |
|---|---|
| Resolve 500 pasted entries | Under 10 s |
| Anonymous page, first byte, 95th percentile at the edge | 200 ms |
| Anonymous widget entries, 95th percentile at the edge | 150 ms |
| Identified widget entries, 95th percentile | 300 ms |
| Public widget requests served from the Redis body cache | At least 95% |

Use a data set of 200 published releases with 50 entries each, a third of them targeted:

```bash
uv run python manage.py create_dummy_releases <workspace-slug>
```
