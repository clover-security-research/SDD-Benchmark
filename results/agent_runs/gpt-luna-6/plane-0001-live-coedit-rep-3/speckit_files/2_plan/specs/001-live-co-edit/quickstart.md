# Quickstart: Validate Live Collaborative Editing and Offline Sync

This guide is for implementation validation. It assumes the feature work has been implemented and its tests have been added. It is not an implementation walkthrough; payload and authorization details are in [contracts/live-co-edit.md](contracts/live-co-edit.md), and state ownership is in [data-model.md](data-model.md).

## Prerequisites

- Node.js >=22.22.0, pnpm from the repository's `packageManager`, and dependencies installed with `pnpm install`.
- Docker Compose v2 and API environment files created with `./setup.sh`.
- Local Plane dependencies running using the repository's `docker-compose-local.yml` plus `pnpm dev` (web :3000, admin :3001, space :3002, live :3100, API :8000).
- Two member accounts with edit access to one page, one member with read-only access, and a published-page guest session.
- Browser developer tools for offline/online toggling and two isolated browser profiles for concurrent sessions.

## Run Focused Checks

Run the TypeScript package checks for the editor and live service:

```bash
pnpm --filter @plane/editor test
pnpm --filter live test
pnpm --filter @plane/editor check:types
pnpm --filter live check:types
```

Run the API contract suite in the repository's isolated Docker stack after adding the page live-access, restore, template, and catch-up authorization cases:

```bash
docker compose -f docker-compose-test.yml run --rm --build api-tests \
  pytest plane/tests/contract/app -k "page_live_access or page_version or page_export_template"
```

The new contract coverage should include active project scope, private page access, guest read-only access, current membership revocation, restore permission, template schema rejection, and unreadable-page catch-up denial.

## Scenario 1: Concurrent Edits, Presence, and Read-Only Access

1. Open the same page in two editor profiles and one read-only profile.
2. Type overlapping text and move selections between headings.
3. Observe the two editors and viewer for up to two seconds after each committed change.
4. Attempt to edit from the viewer. Remove one editor's project/page access while its socket remains open.

**Expected**: All permitted sessions converge without lost committed text; the viewer sees changes and allowed presence but cannot submit content; presence shows display-safe identity and section/cursor information; revoked read access stops that socket from sending or receiving page content within 60 seconds. Guest presence excludes email and unauthorized contact details.

## Scenario 2: Offline Persistence and Reconnection

1. Open the page as an editor and wait for the local IndexedDB cache to be ready.
2. Use browser developer tools to go offline, make edits, close the tab, and reopen the page offline.
3. In a separate connected editor, make overlapping and independent changes.
4. Restore connectivity; repeat once while interrupting catch-up before the provider reports synced.
5. Repeat with a user whose edit access was revoked while offline.

**Expected**: The local document survives restart. With valid access, reconnect merges both sets of edits once, and retry after a second interruption converges without duplication. Without edit access, queued work is not uploaded and remains available through a clear local recovery/copy action.

## Scenario 3: Embed Permissions, Depth, and Failure Placeholders

1. Add page and issue embeds to a readable page. Include a nested embed, a cycle, a source at depth six, a deleted source, and a source inaccessible to a second viewer.
2. Update a readable source and reopen the containing page as an authorized viewer.
3. Open the parent as a viewer without access to one source and as a published-page guest.

**Expected**: Readable sources show current content; nesting resolves only through depth five; inaccessible, cyclic, removed, over-depth and unavailable sources show safe placeholders; surrounding content stays visible; no protected source title/body leaks into the parent response, page view, or rendered export.

## Scenario 4: Version Review and Concurrent Restore

1. Make edits as multiple users long enough to trigger periodic and inactivity snapshots.
2. Open history as an editor and a read-only member; inspect timestamps, authors, and details.
3. Start a restore from one editor while another changes the page after the restore dialog's head was loaded.
4. Retry after reloading the current head, then inspect the page from all connected sessions.

**Expected**: Read-only users can inspect but not restore. A stale restore returns a conflict and does not discard newer edits. A valid retry updates the canonical live document, produces a recovery version for the displaced head, and connected editors converge on the restored result.

## Scenario 5: Permission-Aware PDF and Template

1. Export a page containing supported text, images, diagrams, issue/page embeds, an inaccessible embed, and one unavailable asset.
2. Configure a supported template as an enterprise administrator; attempt a template with unknown keys or executable markup.
3. Export from the web page, then download from a published page as a guest.

**Expected**: The PDF uses current readable page/source content and preserves element order. Unavailable items show placeholders while surrounding content remains. The configured safe template is applied; invalid configuration is rejected; the guest PDF excludes member-only embeds and metadata. All entry points use the same server-side output rules.

## Scenario 6: Mobile Catch-up

1. As an authorized editor, record the page's current state vector.
2. Make changes from a connected editor and submit the recorded vector to the catch-up endpoint.
3. Apply the returned update to a local Y.Doc and request catch-up again with the returned vector.
4. Repeat with an invalid vector and with a caller whose read access has been removed.

**Expected**: The first request returns a mergeable update containing all later changes; the second returns an empty update; invalid/unavailable vector state requests a full refresh; unreadable callers receive no content or state vector.

## Outcome Review

Collect collaboration propagation latency, reconnection outcomes, restore conflicts, and PDF supported-element comparisons against the success criteria in [spec.md](spec.md). Confirm authorization validation covers every view, history, catch-up, export and download path before rollout.
