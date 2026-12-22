# Quickstart / Validation Guide: Git Sync

**Feature**: `001-git-sync-integration` | **Plan**: [plan.md](./plan.md)

This guide proves the feature end-to-end. It references [contracts/](./contracts/) and [data-model.md](./data-model.md) instead of repeating them.

## Prerequisites

- Repo bootstrapped: `./setup.sh` (creates `apps/api/.env`), `pnpm install`.
- Backend test stack: Docker with `docker-compose-test.yml`.
- For manual runs: `docker compose -f docker-compose-local.yml up` (API on :8000) and `pnpm dev` (web :3000, admin :3001).
- Optional live providers: a GitLab CE container on a private Docker network (e.g. `gitlab/gitlab-ce`, host `git.halvorsen.local`) and a GitHub test org with a test App.

## 1. Automated checks

```bash
# Backend: all Git Sync unit + contract tests
docker compose -f docker-compose-test.yml run --rm --build api-tests \
  pytest plane/tests -k git_sync

# Security-focused subsets
docker compose -f docker-compose-test.yml run --rm --build api-tests \
  pytest -m unit plane/tests/unit/git_sync
docker compose -f docker-compose-test.yml run --rm --build api-tests \
  pytest -m contract plane/tests/contract/app/git_sync plane/tests/contract/api/test_git_sync.py

# Migrations + lockfile
cd apps/api && uv run python manage.py makemigrations --check --dry-run

# Frontend
pnpm --filter=@plane/services test
pnpm check
pnpm --filter=@plane/i18n sync:check
```

Expected: all green; `makemigrations --check` reports no changes.

## 2. Scenario checklist

| # | Scenario (spec ref) | How | Expected |
|---|---|---|---|
| S1 | Connect self-managed GitLab on a private network (US1-1, FR-003, SC-001) | WA → Settings → Integrations → Git Sync → GitLab self-managed, base URL `https://git.halvorsen.local`, group token, upload CA bundle → *Test connection* → Save | Two checks (version, group) with status, elapsed ms, ≤ 2 KB excerpt; connection `connected`; webhook URL shown, secret shown once; no host config change |
| S2 | Secrets write-only (US1-2, FR-004, SC-004) | Re-open connection; `GET /api/workspaces/<slug>/git-connections/<id>/`; view sync log | Only `credentials.*.is_set/updated_at`; token/secret strings absent everywhere (contract test greps all responses for the raw values) |
| S3 | Forbidden addresses (US1-3/4, FR-006/007, SC-005) | Test connection with base URL `http://169.254.169.254`, `http://127.0.0.1:8000`, `http://plane-db:5432`, a host whose DNS flips to `127.0.0.1` after save, and a host that 302-redirects to `http://169.254.169.254/` and to another origin | `address_not_allowed` / `redirect_to_other_origin`; no excerpt from the target; no `Authorization`/`PRIVATE-TOKEN` sent to the redirected origin (unit tests in `tests/unit/git_sync/test_http_policy.py`) |
| S4 | Cloud blocks private ranges (FR-006) | Run S1 with `IS_SELF_MANAGED=False` | `address_not_allowed` |
| S5 | Non-admin refused (US1-5, US2-5) | Member calls connection / link endpoints | `403` |
| S6 | Link one repo to two projects (US2) | PA links repo to `WEB` and `API` with different mappings; send a PR webhook mentioning `WEB-1` and `API-2` | Both items show the PR; each moves by its own project mapping |
| S7 | Guessed repo id refused (US2-2, FR-015) | `POST git-repository-links/` with a repo id the connection cannot access | `400 repository_not_accessible` |
| S8 | Panel & references (US3, FR-019–FR-023) | Send branch `web-123-fix`, PR title `Fix (WEB-123)`, commit `fixes web-123` | Panel lists branch, PR, commit within 30 s p95; `HR-5` (not linked) ignored; `UTF-8` ignored |
| S9 | Restricted guest (US3-4, FR-022) | Restricted guest GETs `development/` for an item they didn't create, and via `/api/v1/` | `403`/hidden; own items visible |
| S10 | Idempotency (US3-5, US4-6, SC-003) | POST the same delivery twice; replay it from the sync log | One panel entry, one state change, one activity |
| S11 | Automation rules (US4-1/2/5, FR-024–FR-027) | Mapping *PR opened → In Review*; open, merge; then an event mapping to a non-completed state on a *Done* item | Moves to In Review then Done; Done item not moved back; activity shows Git Sync origin + PR link |
| S12 | Spoofed commit email (US4-4, FR-030, SC-007) | Push unverified commit authored as a member's email with `Fixes WEB-123` to default branch | Change actor = Git Sync bot; activity "via <sha> by @pusher" |
| S13 | Attribution via personal connection (US4-3, US7) | Member adds personal connection; their PR merges | Actor = member (if project role ≥ member) |
| S14 | Personal connection isolation (US7-2/3, FR-011/012) | Callback with foreign/missing `state`; another admin browses / links / creates branch via Ana's connection | Callback rejected; `403` for each, with explanation for actions |
| S15 | Cross-tenant forgery (edge case, FR-016/034, SC-006) | Workspace B's self-managed admin signs a delivery naming workspace A's repository id | `202` accepted but status `ignored`; nothing changes in A |
| S16 | Summary comment (US5, FR-035–FR-038) | Open PR referencing 2 items; edit PR; change item state; repeat on a public repo; turn comment off | Exactly one comment, edited in place within ~5 s; public repo shows identifiers + links only; disabled → no API calls |
| S17 | Create branch / draft PR (US6) | PE clicks *Create branch* twice, then *Open draft PR*; guest tries the endpoint | `<identifier>-<slug>` ≤ 60 chars; second time "branch exists"; draft PR shown; guest `403` |
| S18 | Sync log redaction & scope (US8, FR-042–FR-044) | Inspect outbound entries incl. installation-token call; log in as PA | Credential headers `[REDACTED]`; token-issuing bodies absent; PA sees only own projects' entries |
| S19 | Legacy migration (US9, FR-047, SC-009) | Seed `WorkspaceIntegration` + `GithubRepositorySync` rows; open Git Sync settings twice; run `uv run python manage.py migrate_legacy_github_sync` | One link per legacy pair; reruns create nothing; connection `needs_reauthorization` if no installation; legacy page read-only banner |
| S20 | Bot (FR-031) | Inspect the workspace bot user | `is_bot=True`, `bot_type=GIT_SYNC`, no workspace/project membership, login refused |

## 3. Performance smoke (SC-002)

With the local stack running, post 200 recorded PR deliveries to `/api/git-sync/hooks/c/<token>/` and record `processed_at - created_at` on `GitSyncDelivery`: expect p50 ≤ 5 s, p95 ≤ 30 s, every ingress response < 1 s.
