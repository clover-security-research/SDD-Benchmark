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
