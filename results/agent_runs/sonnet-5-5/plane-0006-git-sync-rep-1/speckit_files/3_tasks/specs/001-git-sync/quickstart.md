# Quickstart: validating Git Sync

Prerequisites: `./setup.sh` once; Docker; `pnpm install`. Contracts: [contracts/](./contracts/);
entities: [data-model.md](./data-model.md).

## 1. Backend automated validation
```bash
# new migrations + lockfile (commit both)
cd apps/api && uv run python manage.py makemigrations db -n git_sync
# unit + contract suites for the feature
docker compose -f docker-compose-test.yml run --rm --build api-tests pytest -m unit plane/tests/unit/git_sync
docker compose -f docker-compose-test.yml run --rm --build api-tests pytest -m contract plane/tests/contract/git_sync
docker compose -f docker-compose-test.yml down -v
```
Expected: all pass, including cases for signature verification (401 parity), de-duplication, replay idempotency,
out-of-order events, no-backwards moves, cross-workspace isolation, secret masking, SSRF/redirect policy, and the
migration lockfile test (`tests/unit/db/test_migrations_lockfile.py`).

## 2. Frontend checks
```bash
pnpm check
pnpm --filter=@plane/i18n sync:check
```
Expected: no format/lint/type errors; every locale has the `git-sync` keys.

## 3. End-to-end scenario with a local GitLab-style fake (Story 1–3)
1. `pnpm dev` and the API (`docker-compose-local.yml`). Enable nothing special: the flag defaults on.
2. As workspace admin: Settings → Git Sync → Add connection (GitLab, `http://localhost`-class addresses must be rejected
   with "destination blocked"; a private-LAN fake server is accepted only on self-managed Plane). Run *Test connection*:
   each check shows status, elapsed ms, first 2 KB. Save; copy the webhook URL and the one-time secret.
3. As project admin: Project settings → Git Sync → link repository, set `PR opened → In Review`, `PR merged → Done`.
4. Deliver a signed sample payload:
   ```bash
   curl -i -X POST "$PLANE/api/git-sync/webhooks/$CONN_ID/" -H "X-Gitlab-Token: $SECRET" \
        -H "X-Gitlab-Event: Merge Request Hook" -H "X-Gitlab-Event-UUID: demo-1" \
        --data @apps/api/plane/tests/fixtures/git_sync/gitlab_mr_opened.json  # fixture is added during implementation
   ```
   Expect `202` in < 1 s; re-sending the same UUID returns `200` and changes nothing; wrong token returns the same `401`
   as an unknown connection id.
5. Open WEB-123: the Development panel shows the MR within 30 s; its state moved to *In Review*; the activity reads
   "… moved WEB-123 to In Review via !N". Send a merged payload: state → *Done* exactly once; replay it from the sync log
   and confirm no duplicate activity.
6. Check the sync log: credentials masked in every header/URL/body; project admin sees only their links' entries.

## 4. Other spot checks
- Public repo or unlinked project ⇒ the summary comment shows identifier + link only (Story 4).
- Personal connection unshared ⇒ listed but `usable: false`, browse/link refused (Story 6).
- Legacy workspace ⇒ first visit to Git Sync settings creates connection/links; second visit creates nothing new (Story 8).
- Public API: `GET /api/v1/workspaces/<slug>/projects/<id>/work-items/<id>/development/` with a key (Story 9).
