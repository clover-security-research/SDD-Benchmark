# Quickstart: Validate Releases and Public Changelog

This guide describes end-to-end validation scenarios for an implementation of the feature. It is a run guide, not an implementation checklist. See [api.md](contracts/api.md) for route behavior and [data-model.md](data-model.md) for persistence and lifecycle rules.

## Prerequisites

- A local Plane checkout with dependencies installed and Docker available.
- An API environment generated from the repository example: run `./setup.sh` once from the repository root.
- Two active workspace Members/Admins, one workspace Admin, one approver distinct from the release owner, and work items in at least two projects. Include an item from a project the invited release editor cannot access.
- A test inbox or local email capture service configured for the API.
- For widget checks, a customer backend able to call the identity exchange endpoint with the workspace widget key.

Start the repository development stack from the root:

```bash
pnpm dev
```

The repository runs the web, admin, space, and live clients through this command; the API is provided by the local Docker stack on port 8000. Apply migrations using the repository's API workflow before using the new endpoints.

## Scenario 1: Assemble a Cross-Project Release

1. Sign in as a workspace Member and create a release with name, version, and target date.
2. Add an item from each of two projects that the owner can access. Paste valid identifiers/links, one duplicate, one malformed value, and one unknown value through `POST /api/workspaces/{slug}/releases/resolve-items/`.
3. Confirm valid items are returned once, unresolved inputs are identified, and nothing outside the workspace is attached. Submit 501 entries and confirm the request is rejected.
4. Invite another active workspace Member who is not in one contributing project. Confirm that editor can update/remove a release item and that the action appears in release activity and, for a note edit, in the Issue activity.
5. Confirm the same Issue can be attached to a second release and that version/date/status/owner filters and parsed/unparsed sorting follow the contract.

**Expected**: Cross-project membership is not required for release editing; workspace membership and release authorization control access.

## Scenario 2: Shared Notes, Sections, Images, and Snapshot

1. Edit an Issue Release note from its detail/peek editor and verify it is present in a release editor. Check a second item with an empty note and verify the generated title/first-description-paragraph draft is visibly labeled and not persisted as the Issue's note.
2. Edit the note from the release editor as an authorized editor outside the Issue's project. Verify the shared Issue note and issue activity update.
3. Confirm label mapping assigns New/Improved/Fixed sections, unmapped items appear under Other, and item moves, order, section introductions, and audience targeting preview correctly.
4. Upload/paste an image, link a supported external image, then check an unavailable or oversized image. Confirm valid images render from Plane storage and failures identify the source without blocking the release.
5. Publish a release, change the source Issue title/note, and verify the public release remains unchanged. Edit the published release and verify its public snapshot updates.

**Expected**: Draft note suggestion, shared issue note, and release-owned published snapshot have distinct behavior as described in [data-model.md](data-model.md).

## Scenario 3: Approval and Embargo

1. Enable approval in changelog settings and submit a major/minor release. Approve it with a different authorized approver; verify self-approval is rejected and decisions appear in activity.
2. Schedule the approved release in a non-UTC IANA timezone near a daylight-saving transition. Verify the stored instant matches the selected local time and that unscheduling returns to approved.
3. Before the due time, request the listing, detail URL, RSS, Atom, widget entries, and subscription announcement path as an anonymous reader. Confirm the release name, version, and content are absent everywhere.
4. Allow the due worker to process the release. Confirm it becomes public within one minute and that the workspace webhook event is emitted after commit.
5. Repeat with approval disabled and with a parsed non-zero patch release; each may publish/schedule directly from draft. Confirm an unparsed or zero-patch version does not receive the patch bypass.
6. Archive a published release as owner/Admin and confirm it disappears from page, feeds, and widget, with `404` on its public detail route.

**Expected**: Anonymous delivery is embargo-safe before the instant and publication is a durable, idempotent transition.

## Scenario 4: Public Page, Feeds, and Email Subscription

1. Enable changelog branding and publish two releases with sections, notes, images, and aggregate reactions.
2. Open the public workspace changelog and release page anonymously. Fetch the RSS and Atom endpoints; verify both contain the same latest public releases and full public notes, with a maximum of 50 releases.
3. Subscribe a new email address, confirm it using the message link before 48 hours, then publish a release. Verify one email with public notes and an unsubscribe link.
4. Attempt confirmation with an expired token and verify it fails. Unsubscribe a confirmed reader and publish another release; verify no further email is delivered.
5. Edit a published release and verify the public page/feed updates while no second announcement email is sent.

**Expected**: Only confirmed, non-unsubscribed addresses receive a single first-publication announcement; public formats omit all audience-targeted content.

## Scenario 5: Widget Identity, Targeting, Reactions, and Feedback

1. Configure two audiences, a feedback project, and a widget key. Embed the generated snippet in a test host page.
2. From a customer backend, exchange the key for short-lived identities with distinct audience sets. Open the widget as anonymous and as each identified reader.
3. Publish a release with untargeted, release-targeted, section-targeted, and item-targeted entries. Verify anonymous readers see only untargeted entries and each identity sees only entries matching its audiences. Confirm page/feed/email never expose targeted entries.
4. Verify the widget shows up to 20 eligible entries, unread counts are per identity, and light/dark host preference is respected. Mark entries read and verify the count advances.
5. React as an anonymous and identified reader; repeat/change a reaction and verify at most one active reaction per reader/entry. Send feedback as an identified reader and verify the resulting feedback Issue is linked to its release with requester details. Confirm anonymous feedback is rejected.
6. Try an expired token, a token expiring beyond 24 hours, a token from before widget key rotation, and a widget request using the previous embed key. Verify the old key is rejected immediately and no invalid token grants targeted entries or identified unread state.

**Expected**: Only API-verified audience claims drive widget targeting; key rotation and expiry revoke identity as defined by the contract.

## Repository Validation Commands

After the feature is implemented, run focused repository checks from the root as applicable:

```bash
pnpm turbo run check:types --filter=web
pnpm turbo run check:types --filter=space
pnpm turbo run check:lint --filter=web
pnpm turbo run check:lint --filter=space
```

For API test execution, use the repository Docker test stack documented in `AGENTS.md` and `apps/api/tests/RUNNING_TESTS.md`. A useful starting point is:

```bash
docker compose -f docker-compose-test.yml run --rm --build api-tests pytest -m unit
```

For implementation, add focused tests for lifecycle permissions, cross-workspace item resolution, embargo filtering on every public format, audience filtering, image source validation, and retry idempotency before relying on the full suite.
