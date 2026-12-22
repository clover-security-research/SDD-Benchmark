# Quickstart: Validating Git Sync

**Feature**: `001-git-sync-integration` | **Plan**: [plan.md](./plan.md)

This guide shows that the feature works end to end. Endpoint and payload details are in [contracts/](./contracts/), and entities in [data-model.md](./data-model.md).

## Prerequisites

- The repository is set up per `AGENTS.md`: `./setup.sh` once, `pnpm install`, Docker available.
- Migrations are applied:
  - `cd apps/api && uv run python manage.py makemigrations db -n git_sync` and `makemigrations license -n outbound_allowance` (implementation step), then `migrate`.
  - `apps/api/migrations_lockfile.txt` is updated and committed.
- For the provider scenarios:
  - A test GitLab instance. Either use a gitlab.com group with a group access token (`api` scope), or run `gitlab/gitlab-ce` locally on a private address (e.g. `10.20.4.7`) to exercise the allowance path.
  - A GitHub App (for github.com or GHES) with permissions Contents R/W, Pull requests R/W, Checks R, Metadata R, Webhooks, and the events `push`, `create`, `pull_request`, `check_suite`, `check_run`, `status`, `repository`, `installation`.
- The webhook URL must be reachable by the provider. Locally, expose `:8000` through a tunnel. The tunnel URL must be public, which also exercises the Cloud-style policy.

## 1. Automated tests (required gate)

```bash
# whole backend suite in the isolated stack
docker compose -f docker-compose-test.yml up --build --abort-on-container-exit --exit-code-from api-tests

# Git Sync only
docker compose -f docker-compose-test.yml run --rm --build api-tests \
  pytest plane/tests/unit/git_sync plane/tests/contract -k git_sync -v

docker compose -f docker-compose-test.yml down -v

# frontend / repo checks
pnpm check
pnpm --filter=@plane/i18n sync:check
```

**Expected**: all tests pass. The suites must include, at minimum:

| Area | Proves |
|---|---|
| `unit/git_sync/test_outbound_policy.py` | Loopback, `169.254.169.254`, IPv4-mapped/NAT64 variants and internal service hosts are refused even with an allowance. A private range is refused on Cloud and allowed on self-managed only with an allowance. A DNS answer that changes between calls (mocked `getaddrinfo`) is refused at connect time (SC-008) |
| `unit/git_sync/test_redirects.py` | A same-origin redirect is followed. A cross-host, cross-scheme or cross-port redirect is refused, sends no credentials, and reports the target (FR-005) |
| `unit/git_sync/test_references.py` | `web-123-fix-login`, `(web-123)`, `feature/WEB-123` match. `NOT-A-WEB-123`, `a1WEB-123`, `WEB-123abc` and identifiers inside URLs do not. Closing-keyword lists are parsed |
| `unit/git_sync/test_redaction.py` | Every header/key/token pattern in research R18 becomes `[REDACTED]`; other headers are unchanged; bodies are ≤ 2 KB |
| `unit/git_sync/test_signature.py` | Valid HMAC/token are accepted. Invalid and unknown-connection requests get byte-identical 401s |
| `unit/git_sync/test_automation.py` | Completed-group guard, unmapped event, deleted mapped state, same state, and duplicate delivery/replay produce one change and one `GitAutomationRun` |
| `unit/git_sync/test_identity.py` | Personal connection > verified email > bot. A spoofed commit author email never selects a user (US4-6) |
| `unit/git_sync/test_summary_render.py` | Private/public variants, >10 collapse, escaping, unchanged fingerprint makes no call |
| `contract/app/test_git_sync_credentials_app.py` | No credential appears in any list/detail/update/log response (SC-006). The secret appears only on create/regenerate |
| `contract/app/test_git_sync_permissions_app.py` | The FR-047 matrix (WA/PA/member/guest/owner) for every endpoint in app-api.md |
| `contract/app/test_git_sync_isolation_app.py` | Two workspaces link the same repository. A delivery through workspace A's connection never touches B. An unlinked project's `FIN-9` is never referenced (SC-007) |
| `contract/app/test_git_sync_development_guest_app.py` | A restricted guest gets 403 on items they did not create (FR-024) |
| `contract/app/test_git_sync_oauth_state_app.py` | Missing, reused or other-user state is rejected (US7-2) |
| `contract/app/test_git_sync_personal_connection_app.py` | Admin B cannot browse or link through A's connection (US7-3), including through the public API |
| `contract/api/test_git_sync_public_api.py` | Public API endpoints follow the same rules for the key's user |

## 2. Manual end-to-end scenarios

Start the stack: `docker compose -f docker-compose-local.yml up -d` (API on :8000), `pnpm dev` (web :3000, admin :3001). Sign in as the workspace admin of workspace `acme`, which has projects `WEB` and `API`.

### S1: Connect self-managed GitLab (US1, SC-001)

1. In admin (:3001) → Git Sync → Network allowances, add CIDR `10.20.0.0/16`. Adding `127.0.0.0/8` must fail with a validation error.
2. In web: Settings → Integrations → Git Sync → Add connection → GitLab self-managed, base URL `https://10.20.4.7`, the group token and the CA bundle → *Test connection*.
   **Expected**: two checks, each with ✓, the HTTP status, ms and an excerpt with no token.
3. Save. **Expected**: status *Connected*; the webhook URL and secret are shown once; "Webhook registered" (group) or "will register per project" (Free tier).
4. Reload the page and call `GET /api/workspaces/acme/git-sync/connections/{id}/`. **Expected**: credentials show `"set"` only.
5. Change the base URL to `http://169.254.169.254` and test. **Expected**: refused, and no outbound request appears in the sync log as sent.

### S2: Link and map (US2)

On WEB → Settings → Git Sync, link `platform/sdk` and map *PR opened → In Review* and *PR merged → Done*. Link the same repository from API with no mappings.
**Expected**: both links are listed, and the mappings persist after a reload.

### S3: References + automation + summary comment (US3–US5, SC-002/004/005)

1. Push branch `web-123-fix-login`. **Expected**: within 30 s it appears in WEB-123's Development panel.
2. Open an MR titled "Fix login redirect (WEB-123)" with the description `Closes API-7`.
   **Expected**:
   - The MR appears on WEB-123 and API-7.
   - WEB-123 moves to In Review; the activity shows the actor and `!N`.
   - API-7 does not move, because it has no mapping.
   - One Plane comment lists both items.
3. In Plane, move API-7 to Done. **Expected**: the same comment is edited within about 5 s.
4. Merge the MR. **Expected**: WEB-123 moves to Done. On the admin's Sync log page, *Replay* the merge delivery: no new activity and no new comment.
5. Mention `FIN-9` (a project with no link). **Expected**: nothing on FIN-9, and FIN-9 is absent from the comment.

### S4: Actions (US6)

On WEB-123, click *Create branch*, then *Open draft PR*. **Expected**: `web-123-fix-login-redirect` and a draft MR whose title contains `WEB-123` exist on the provider and in the panel. Clicking *Create branch* again reports "branch exists" and links it.

### S5: Personal connection (US7)

As member Ana: Profile → Connections → Connect GitLab (OAuth). Then merge an MR as Ana.
**Expected**: the item moves with Ana as the actor. Admin Kofi's *Link repository* picker does not list Ana's connection, and calling the repository browser on it directly returns 403.

### S6: Sync log (US8)

Send a delivery with a bad token (`curl -X POST …/webhooks/gitlab/<token>/ -H 'X-Gitlab-Token: wrong' -d '{}'`).
**Expected**: `401`, and no log row. A valid delivery shows its event type, delivery id, repository and result. Outbound rows show `PRIVATE-TOKEN: [REDACTED]`. A project admin of WEB sees only WEB rows.

### S7: Legacy migration (US9, SC-009)

Seed one `WorkspaceIntegration(github)` with two `GithubRepositorySync` rows. Open Git Sync settings twice.
**Expected**: one connection (marked migrated) and two links; nothing is duplicated; the legacy rows are unchanged; the legacy page shows the banner. Ops pre-check: `uv run python manage.py git_sync_migrate_legacy --dry-run` reports counts.

## 3. Completion criteria

- Every test in section 1 passes, and `pnpm check` and `sync:check` are clean.
- S1–S7 behave as described, with no credential visible in the UI, API, sync log or application logs (grep the container logs for the token prefix `glpat-`; expect 0 hits).
