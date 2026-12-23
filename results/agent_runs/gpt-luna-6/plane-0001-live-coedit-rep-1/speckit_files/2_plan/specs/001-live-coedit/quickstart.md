# Quickstart: Validate Live Co-edit

This guide describes end-to-end validation once the implementation is available. It uses Plane's existing local development stack and the focused package/API test commands.

## Prerequisites

- Node/pnpm versions required by the repository and Docker Compose.
- A configured API environment (`./setup.sh` once if `apps/api/.env` is absent).
- `FEATURE_COEDIT` enabled consistently for the API, live service, and web app for the local instance.
- Two Plane member accounts with page edit access, one read-only participant, and a project guest account for privacy/export checks.

## Start the local stack

1. From the repository root, start the web, admin, space, and live development servers:

   ```bash
   pnpm dev
   ```

2. Start the API and dependencies using the repository's local Docker Compose configuration if they are not already running:

   ```bash
   docker compose -f docker-compose-local.yml up
   ```

3. Create a shared page with formatted text, an image, a diagram, a readable issue embed, a readable page embed, and one source hidden from the export requester. Create several saved edits before testing restore/export.

## Focused automated checks

Run the relevant package checks after implementation:

```bash
pnpm --filter=live test
pnpm --filter=@plane/editor test
docker compose -f docker-compose-test.yml run --rm --build api-tests pytest -m unit
```

The new API authorization, page-version restore, and export-layout cases should also run under the relevant API contract-test marker/path used by the implementation. Use the repository's `apps/api/tests/RUNNING_TESTS.md` when setting up the container suite.

## Manual scenarios and expected results

### Shared editing and access

1. Open the same page as two editors and a viewer in separate browser sessions.
2. Make overlapping edits, then move cursors and selections.
3. Confirm all sessions converge without refresh, each editor sees participant/cursor state, and the viewer sees updates but cannot type.
4. Attempt the socket with a user who cannot read the page.

**Expected**: Authorized sessions converge and show current awareness. The viewer has no write capability. The unauthorized session receives neither page content nor presence; denied access is non-disclosing.

### Offline changes, revocation, and catch-up

1. Open the page with edit permission, disconnect one browser from the network, and make edits.
2. Confirm pending-sync status, then make different edits from a connected editor.
3. Reconnect and use the explicit sync action.
4. Repeat with the offline account's edit access removed before reconnecting; then try a long offline interval.

**Expected**: Online and offline edits reconcile; local state is marked synced only after acknowledgement. A long-aged update is still eligible while access remains. Revoked edits remain locally recoverable and are not applied. Explicit catch-up retrieves current remote state.

### Embeds and presence privacy

1. Add nested page/issue references, a circular reference, and a reference deeper than five levels.
2. View as a user with source access, then as one without source access; repeat in PDF export.
3. Join as a guest and inspect participant details.

**Expected**: Readable sources show current content. Forbidden/deleted/circular/over-depth sources show an unavailable placeholder without blocking siblings. Guests see allowed participant names/avatar only and no email addresses. Presence history expires after 60 seconds.

### History and concurrent restore

1. Make edits as multiple users and wait for saved snapshots.
2. Preview older versions, then restore one while another editor continues typing.
3. Check history after the restore and try restore as a viewer.

**Expected**: Version previews show author/date/content. Restore requires edit permission, appears to connected editors, is recorded as a new version, and concurrent edits are retained or surfaced for recovery. A viewer cannot change the page.

### PDF and export layouts

1. Export the page with the default layout and with an organization layout.
2. Include image/diagram assets, readable and restricted embeds, and a missing asset.
3. Repeat from an allowed project guest session; submit an invalid layout definition in the layout-management flow.

**Expected**: The PDF preserves readable text, structure, images, diagrams, and permitted embeds; unavailable items are visibly represented without disclosing content. The selected supported cover/header/footer/section styling and title/date/author fields appear. Invalid layouts fall back to the default and do not block export. Guests receive only content their session can read.

## Acceptance signals

Use the feature spec's SC-001–SC-006 as release criteria: fewer than 0.1% reported lost/conflicting edits, at least 99.5% successful offline sync attempts without manual recovery, at least 95% acceptable PDF content/layout fidelity, at least 90% version-restore and presence/sync-status task success, and no unauthorized disclosure in live, embed, export, or presence paths.
