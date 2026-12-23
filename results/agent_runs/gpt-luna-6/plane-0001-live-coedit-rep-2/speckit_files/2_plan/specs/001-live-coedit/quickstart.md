# Live Co-edit Validation Quickstart

Use this guide after the implementation tasks are complete. It validates the integrated page flow through Plane's existing API, live service and web editor. These commands and scenarios are documentation only; no tests or services were run as part of plan generation.

## Prerequisites

- Node.js `>=22.22.0`, pnpm `11.10.0`, Docker Compose, and the repository dependencies installed.
- A configured local API environment (`./setup.sh` once, as described in `AGENTS.md`) and the local Plane dependencies/services.
- Two active project members with edit permission, a guest/view-only account, and an account that can be used to verify denied page access.
- A project page with editable content, a second page and an issue available for embed checks, and at least one supported image.

## Start the application

From the repository root:

```sh
docker compose -f docker-compose-local.yml up -d
pnpm dev
```

Open the web application using the configured local web URL. If the local environment runs apps separately, start the `web`, `live`, and `api` services using the repository's normal development workflow.

## Focused automated validation

Run the focused live and editor suites after implementation:

```sh
pnpm --filter live test
pnpm --filter @plane/editor test
```

Run the API contract/unit checks in the repository's isolated test stack:

```sh
docker compose -f docker-compose-test.yml run --rm --build api-tests pytest -m unit
```

The feature coverage should include denied live access, read-only viewers, per-connection and active-session reauthorization, duplicate/offline Yjs updates, IndexedDB pending status, catch-up delta and snapshot fallback, permission-scoped embeds, 90-day version retention and restore under concurrent edits, and PDF safe placeholders/layout validation.

## End-to-end scenarios

### Collaborative edits and presence

1. Open one page as two editors in separate browser profiles and open it as a viewer in a third.
2. Type into adjacent and overlapping passages, move cursors, and navigate between sections.
3. Confirm each authorized participant receives the updates promptly, both concurrent edits remain in the document, presence shows approved names/avatars and current locations, and the viewer cannot write.
4. Open the page as an account without access and confirm neither page content nor presence is returned.

### Offline editing and revocation

1. Open the page as an editor, wait for the local cache to be ready, disconnect the browser from the network, and edit the document.
2. Continue editing from another online profile, then reconnect the offline browser.
3. Confirm the offline status changes through pending/syncing to synced and both changes remain present.
4. Repeat with the offline user's edit access revoked before reconnecting. Confirm no local changes are published, the edits remain available in local storage, and the UI reports blocked/unsynced status.

### Catch-up

1. Record the current Yjs state vector for a page, then disconnect the client.
2. Make server-side edits and request changes from the recorded vector.
3. Confirm the API returns an authorized delta that applies to the client. Request with an unavailable/invalid incremental state and confirm the response supplies a current snapshot recovery path without clearing unrelated local pending edits.

### Embeds, history and restore

1. Add a page embed and an issue embed to the containing page. Update each source and reload the containing page.
2. Confirm current authorized source content appears; remove source access and confirm a safe placeholder appears with no protected source text. Exercise a cycle and a chain deeper than five levels and confirm traversal terminates safely.
3. Edit the page several times, review the version list, and restore an earlier version as an editor. Confirm restore is a new history entry and other connected editors receive the resulting document. Confirm viewers cannot restore.

### PDF, published download and archive rendering

1. Export a page containing text, an image, page/issue embeds and a configured approved template.
2. Confirm the PDF preserves readable text and hierarchy, includes accessible media/embeds, applies the selected declarative layout and marks unavailable content with a placeholder.
3. Repeat as a reader without source-page access and through published download/archive flows. Confirm inaccessible source content is never included and the same embed access rules apply.

## Expected result

The page remains readable and editable according to current permissions; concurrent and authorized offline edits merge; revoked edits stay local; presence expires when participants leave; catch-up and restore preserve local/concurrent work; and all regular, published and archived PDF output follows the exporter's current access rights.
