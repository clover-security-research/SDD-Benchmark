# Quickstart: validating Live Co-edit

Contracts: [contracts/rest-api.md](./contracts/rest-api.md), [contracts/live-protocol.md](./contracts/live-protocol.md). Entities: [data-model.md](./data-model.md).

## Prerequisites
- `pnpm install`; `./setup.sh` (generates `apps/api/.env`); in `apps/api/.env` and `apps/live/.env` set `FEATURE_COEDIT=1` and `LIVE_SERVER_SECRET_KEY`.
- `docker compose -f docker-compose-local.yml up -d` (API :8000, Postgres, Redis), then `pnpm dev` (web :3000, live :3100).

## Automated checks
- Live service: `pnpm turbo run test --filter=live`; `pnpm turbo run check:types check:lint --filter=live`
- API: `docker compose -f docker-compose-test.yml run --rm --build api-tests pytest -m "unit or contract"`
- Editor convergence/offline: `pnpm turbo run test --filter=@plane/editor`
- Repo-wide: `pnpm check`; `pnpm --filter=@plane/i18n sync:check`

## Manual scenarios (map to spec stories)
1. **US1** Open one page as two editors and one read-only member; type concurrently → identical content within ~1 s; viewer edit attempt does not reach others; non-member connection refused.
2. **US1/FR-005** Remove an editor from the project while connected → socket downgraded/closed in ≤60 s.
3. **US2** Three accounts see names/avatars/cursors, no emails (inspect awareness frames); a published-page guest sees no presence.
4. **US3** Disable network in the browser, edit, edit same page elsewhere, reconnect → both edits present; replay twice → unchanged; revoke edit while offline → rejection notice, local copy kept.
5. **US4** Edit, wait/trigger version, delete text, restore → all clients update; pre-restore version listed; viewer gets 403.
6. **US5** Embed page B in A; viewer without B access sees uniform placeholder in live view, late join and PDF; cycle and depth-4 chains show placeholders.
7. **US6** Export page with image + embed; export with enterprise template; image URL `http://169.254.169.254/` and redirect-to-internal produce placeholders; oversize export returns 413.
8. **US7** `curl -b cookies "…/pages/<id>/changes/?since=N"` returns only later changes; no-access and missing page give identical 404; `since` in the future gives 400; POST gives 405.
9. **Flag off** (`FEATURE_COEDIT=0`): existing page editing behaves as before; new endpoints return 404.
