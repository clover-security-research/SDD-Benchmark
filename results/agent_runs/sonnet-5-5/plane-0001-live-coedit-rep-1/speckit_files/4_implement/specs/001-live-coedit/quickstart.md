# Quickstart: Validating Live Co-edit

Prereqs: `pnpm install`; `./setup.sh`; API + Redis + Postgres via `docker-compose-local.yml`; set
`FEATURE_COEDIT=1` for `apps/api` and `apps/live` (and unset it to verify the off path).

## 1. Automated
```bash
pnpm turbo run test --filter=live --filter=@plane/editor
pnpm check:types && pnpm check:lint
docker compose -f docker-compose-test.yml run --rm --build api-tests pytest -m "unit or contract" -k "page or coedit"
```
Expected: multi-client convergence, read-only rejection, revocation-within-30 s, embed placeholder, restore,
SSRF-blocked export and sync-paging tests pass; with `FEATURE_COEDIT` unset the new endpoints return 404 and
existing page tests are unchanged.

## 2. Manual scenarios (`pnpm dev`, api on :8000)
| # | Scenario | Expected | Spec |
|---|---|---|---|
| 1 | Two editors + one viewer on one page; type concurrently | identical content; viewer edits rejected (also via a raw provider script) | US1, FR-001/004 |
| 2 | Remove a member (or downgrade) while connected | edits stop ≤ 30 s; close 4004 / read-only | FR-006 |
| 3 | Join a third user late; inspect awareness | sees both; payload has no email | US2, FR-012 |
| 4 | Go offline (devtools), edit, reload, reconnect | edits persist and merge; revoked user sees "copy out" dialog | US3 |
| 5 | Embed page B in A; view A as user without B | placeholder only; A's stored HTML has no B text | US5, FR-022/023 |
| 6 | Edit, wait/force snapshot, bad edit, restore | all clients show restored content ≤ 5 s; audit row exists; undo via pre-restore version | US4 |
| 7 | Export a page with an image pointing to `http://169.254.169.254/` | PDF completes with placeholder; no request made | US6, FR-034 |
| 8 | `GET /sync/?since=<v>` after remote edits; page through; stale `since` | ordered updates; 410 `reset` when too old; 404 for non-members | US7 |

See [contracts/](./contracts/) and [data-model.md](./data-model.md) for exact shapes.
