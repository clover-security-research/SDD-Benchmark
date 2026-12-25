# Quickstart: Validating Live Co-edit

Contracts: [http-api.md](./contracts/http-api.md), [live-server.md](./contracts/live-server.md), [export-template.schema.json](./contracts/export-template.schema.json). Entities: [data-model.md](./data-model.md).

## Prerequisites
- `./setup.sh` once; set `FEATURE_COEDIT=1` in `apps/api/.env` and `apps/live/.env` (the flag-off runs below use `0`).
- Dependencies: `pnpm install`; API via `docker compose -f docker-compose-local.yml up` (port 8000); `pnpm dev` (web 3000, live 3100). Redis and Postgres come from the compose stack.
- Three users in one project: two editors (member), one viewer (guest with `guest_view_all_features`), plus one non-member.

## Automated checks
- Live: `pnpm turbo run test --filter=live` (unit: limits, awareness sanitizer, safe-fetch, template validation; integration with `@hocuspocus/provider`: convergence, read-only rejection, revocation, replay idempotency).
- Editor: `pnpm turbo run test --filter=@plane/editor`.
- API: `docker compose -f docker-compose-test.yml run --rm --build api-tests pytest -m "unit or contract"` (capability function, embeds, versions/restore, templates, catch-up).
- Static: `pnpm check`; `pnpm --filter=@plane/i18n sync:check`; `cd apps/api && uv run ruff check .`.
- Flag off regression (SC-010): run the existing live and API suites with `FEATURE_COEDIT=0`; they must pass unchanged.

## Manual scenarios
1. **Live editing (US1, FR-001..008)**: open one page in two editor browsers and one viewer. Type concurrently in same/different paragraphs → documents identical; viewer's edits refused with a read-only notice. Send a >1 MiB update or flood with a test script → only that connection is closed (4413/4408).
2. **Revocation (FR-006, SC-004)**: while connected, remove an editor from the project; the socket closes with 4403 in ≤60 s (usually immediately via push); a later reconnect is denied.
3. **Presence (US2)**: three accounts see names/cursors; inspect WebSocket frames: no `email`/`id`; guest receives only `presence-count`; close a tab → cursor disappears ≤30 s.
4. **Offline (US3)**: DevTools offline → edit → another user edits → go online → both edits present; replay twice (reload) → no duplicates. Revoke access while offline → reconnect shows "changes not applied, kept locally". Set `offlineSince` older than 30 d → review dialog appears.
5. **Embeds (US4)**: embed page B into A, edit B → A updates ≤5 s. As user without access to B → generic placeholder, DOM has no B title. Create A→B→A and a 5-deep chain → placeholders.
6. **Versions (US5)**: wait/trigger snapshot (`COEDIT_SNAPSHOT_INTERVAL_S=10` locally), make a bad edit, restore → all clients show restored content ≤5 s; history lists `pre_restore` and `restore` entries with actor; non-editor restore → refused.
7. **Export (US6)**: export a page with image, table, embed with and without an approved template; image pointing to `http://169.254.169.254/` or `http://127.0.0.1/` is replaced by a placeholder and export succeeds; malformed template → 400 on save; oversized template rejected.
8. **Catch-up (US7)**: `curl` `GET /api/workspaces/<slug>/pages/<id>/updates/?since=<seq>` with the session cookie → ordered updates; apply to a Yjs doc to reach current state; unauthorized cookie → 404 identical to a random UUID.

## Expected outcomes
Map to Success Criteria SC-001..SC-010; security scenarios (2, 3, 5, 7, 8) must show 0 leaks (SC-005).
