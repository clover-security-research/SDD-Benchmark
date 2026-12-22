# Validate Live Co-edit

Run after implementation from the repository root. Use the repository-pinned Node and pnpm versions and Docker Compose. Provision PostgreSQL, Redis and the existing Live environment using the repository setup. Use a workspace with two editors, a read-only member, a published page, enterprise template entitlement, and configured Grants, Portal and Vault integrations or their test adapters. Enable capabilities sequentially for the test workspace.

```bash
./setup.sh
pnpm install --frozen-lockfile
docker compose -f docker-compose-local.yml up -d
pnpm dev
```

Open web on port 3000 and the published surface on port 3002. Live runs on port 3100. Use separate browser profiles or devices. Run targeted automated checks in a second terminal.

```bash
pnpm --filter live test
pnpm --filter @plane/editor test
docker compose -f docker-compose-test.yml run --rm --build api-tests pytest plane/tests/contract/app
```

| Scenario | Actions and expected outcome |
| --- | --- |
| Multiplayer | Verify the existing workflow with rollout off. Enable phase one. Edit overlapping and separate sections from both editor profiles. Confirm convergence for the viewer and verify denied writes. Downgrade one editor, then revoke read. Check subsequent delivery and writes on a second Live replica. Restart Live after a receipt and confirm the committed body on reopen. |
| Awareness | Move a cursor, select text and navigate a viewing section. Join as a member and check current positions and recent join/leave events. Drop a connection abruptly and check removal within 30 seconds. Check event expiration after five minutes and guest count on the published surface. |
| Offline | Disable networking in one profile, edit, restart and open from local storage. Edit online in the other profile. Interrupt upload after commit and before receipt, reconnect and verify each edit appears once. Repeat with a week-old queue. Revoke write and expire credentials in separate runs. Check blocked states and retained changes. Switch accounts and verify isolation. |
| Embeds | Embed a page block and an issue, edit both sources, and check open and newly loaded readers. Revoke source access. Exercise deletion, a cycle and a fourth hop. Verify the same placeholder across contexts while other content renders. |
| History | Use a controlled clock or wait five minutes during active editing and two minutes after a further change goes idle. Verify version creation and read-only preview. Restore as an editor during another user’s edit and verify convergence, unaffected edits, new history, and recovery of the pre-restore body. Revoke source access and preview an old version. |
| PDF | Compare default and enterprise PDFs to the agreed corpus including readable text, order, headings, lists, tables, diagrams, approved images and embeds. Repeat as Portal and Vault with different source access. Supply invalid and over-budget layouts, then retry default. Verify unavailable media becomes a placeholder. |
| Mobile | Save a checkpoint, disable sockets, commit changes elsewhere and request catch-up through the documented HTTP contract. Verify exclusive ordering across response pages. Exercise malformed, expired and foreign checkpoints, a denied caller, and authorized full refresh with a retained offline queue. |

Record metrics from the rollout cohort against the thresholds in the [plan](plan.md). Use the [wire contracts](contracts/live-coedit.md) and [data model](data-model.md) to inspect authorization outcomes and persistence boundaries.

## Configure the local rollout

- Set `PAGE_LIVE_COEDIT_PHASES` on each Django API and worker replica. Use a JSON object keyed by workspace slug, then audience. For a fully enabled local fixture use `{"test-workspace":{"member":7,"published":7,"archive":7}}`. A missing entry uses phase zero. For a rollback, lower the affected audience phase across the API and workers.
- Keep `LIVE_SERVER_SECRET_KEY` in sync between Django and Live. Django also needs `LIVE_BASE_URL` and `LIVE_BASE_PATH` that reach Live from the API container for legacy bootstrap and history restore.
- Set `PAGE_LIVE_GRANTS_ADAPTER` to the installed Grants callable for the deployment. It receives the authenticated user and the workspace, project, and page IDs. Return the current `read`, `write`, and `revision` decision. The local fixture can use Plane's project membership policy.
- Set `PAGE_LIVE_CONTEXT_ADAPTER` to the installed Portal and Vault callable. It receives the request, workspace slug, publication or archive reference, and audience. Return the authorized snapshot's `workspace_slug`, `workspace_id`, `page_id`, `revision`, `title`, `author`, `date`, and Tiptap `content`. Supply `source(kind, target_id, block_id)` and `asset(asset_id)` callbacks that recheck the same context. Return a server-derived `viewer_key` for Portal presence. Configure `PAGE_LIVE_ARCHIVE_SECRET` in Django and Live for the trusted archive caller.
- Configure entitled workspace layouts under `PAGE_LIVE_PDF_TEMPLATES`, keyed by workspace slug and template revision. A layout can specify `cover`, `header`, and `footer` as lists of `title`, `date`, and `author` fields. It can set `section.color` to a six-digit hex color and `section.fontSize` to a point size from 8 through 24. Set `PDF_MEDIA_ORIGINS` for managed storage outside the standard S3 origins and `PDF_PUBLIC_MEDIA_ORIGINS` for approved public HTTPS images.

## Local validation evidence

| Scenario | Evidence |
| --- | --- |
| Multiplayer and rollback | Two writers on different Live replicas submitted overlapping and disjoint Yjs edits. The read-only viewer received the committed head and a lost-receipt retry returned the original sequence. A downgrade blocked writes and read revocation closed the socket on the second replica. A subsequent browser session reopened the committed body after both Live processes were restarted. API contracts exercised the phase-zero response and rollback gate. |
| Awareness | Separate Chromium profiles showed two writers and a viewer. Space rendered the authorized Portal revision, showed an aggregate viewer count, and downloaded a PDF. Redis and editor tests covered expired leases, activity retention, and cursor removal. |
| Offline | With the Live transport disconnected, Chromium kept pending edits through a reload, isolated them when the browser switched accounts, and synced them after the original account reconnected. The receipt and local storage tests exercised queue retention and idempotent replay of a week-old update. |
| Embeds | Django contracts exercised changing source content, current access, deletion, cycles, the fourth hop, publication revisions, and separate archive access. Chromium inserted and resolved a stable block reference. Editor tests exercised identifier serialization and source invalidation. |
| History | The API suite exercised active and idle capture, read-only preview, restore authorization and retries, and atomic history. Django and Live restored a legacy snapshot through the commit stream, and its receipt remained stable on retry. A Live test merged a restore with a concurrent edit to an unaffected block. |
| PDF | Local member, Portal, and Vault requests returned PDFs. Invalid layouts offered a default retry. Automated renderer checks covered layout fields, media placeholders, and readable rich-text output. |
| Mobile | The socket-free request traversed multiple HTTP responses to a fixed head. Contract tests exercised denied access and refresh. The host adapter tests reapplied pending updates after a baseline refresh. |

The local checks exercise the feature mechanics for SC-001 through SC-004. A warm sample of 100 permission decisions against local PostgreSQL measured a 3.38 ms p99. The cohort recovery and offline confirmation rates and deployment join p99 still need rollout measurements. SC-004 requires the agreed acceptance corpus. SC-005 requires moderated design-partner sessions. Track those gates against preview, Cloud beta, and self-managed 1.11.
