# Quickstart: Validating Git Sync

**Feature**: `001-git-sync-integration` | Plan: [plan.md](./plan.md) | Contracts: [contracts/](./contracts/) | Data model: [data-model.md](./data-model.md)

This is a validation guide: how to run the feature locally and prove each user story works. It does not contain implementation code.

## Prerequisites

- Docker + Docker Compose, Node and `pnpm` as required by the root `package.json`, and `uv` at the version pinned in `apps/api/pyproject.toml`.
- `./setup.sh` run once (generates `apps/api/.env`).
- For provider end-to-end checks (optional): a GitLab instance you control (e.g. `docker run gitlab/gitlab-ce` on a private network) with a group + group access token (`api` scope, Owner), and/or a GitHub App registered on github.com or GHES. Without these, use the automated tests (provider HTTP is mocked).

## 1. Automated tests (required)

```bash
# Backend: full suite in the isolated stack
docker compose -f docker-compose-test.yml up --build --abort-on-container-exit --exit-code-from api-tests

# Backend: only Git Sync tests while iterating
docker compose -f docker-compose-test.yml run --rm --build api-tests \
  pytest plane/tests/unit/git_sync plane/tests/contract/app/test_git_sync_*.py plane/tests/contract/api/test_git_sync_*.py

# Migration graph and lockfile are consistent
cd apps/api && uv run python manage.py makemigrations --check --dry-run

# Frontend
pnpm --filter=@plane/services test
pnpm check            # format, lint, types (all packages and apps)
pnpm --filter=@plane/i18n sync:check

docker compose -f docker-compose-test.yml down -v
```

Expected: all green. The Git Sync test modules must include the security cases listed in §4.

## 2. Run the app

```bash
docker compose -f docker-compose-local.yml up -d     # API on :8000, worker, beat, db, redis, mq
pnpm dev                                             # web :3000, admin :3001
```

Seed instance settings in God mode (`http://localhost:3001` → Git Sync): GitHub App fields (if testing github.com) and, for a GitLab on a private Docker network, add that network's CIDR to **Allowed private networks**.

Provider webhooks must reach your API: for a provider on the same Docker network use `http://api:8000/...`; for github.com use a tunnel and set the App's webhook URL to `<tunnel>/api/git-sync/webhooks/github/`.

## 3. Story walkthroughs (manual end-to-end)

| # | Steps | Expected outcome |
|---|---|---|
| US1 | Workspace admin → Settings → Integrations → Git Sync → Add GitLab (self-managed), base URL + group token + group path → **Test connection** | Two checks (`version`, `group`) each with status, elapsed ms, ≤2 KB excerpt. Wrong token → `auth_failed`; wrong URL → `dns`/`connection_refused`; `http://127.0.0.1` or `http://169.254.169.254` → `destination_not_allowed` and no request in provider/access logs |
| US1 | Save | Webhook URL shown; secret shown once; GitLab group → Settings → Webhooks lists Plane's hook (automatic) ; `GET …/connections/<id>/` response has `has_access_token: true` and no token |
| US1 | Remove the private CIDR in God mode, test again | `destination_not_allowed` with help text |
| US2 | Project WEB settings → Git Sync → Link repository → search → pick; repeat for project API with the same repo | Two links; changing mappings on one does not affect the other |
| US2 | `POST …/git-sync/links/` with a `provider_repository_id` the token cannot see | `422 GIT_SYNC_REPOSITORY_NOT_ACCESSIBLE` |
| US3 | In the repo: branch `web-1-fix-login`, MR "Fix login (WEB-1)", push a commit "WEB-1 API-1 tweak" | Within seconds WEB-1 panel lists branch, MR (state, draft, CI), commit; API-1 lists the commit; `XWEB-1`/`web-1abc` not matched |
| US3 | Log in as a restricted guest (project with `guest_view_all_features=false`) | Panel only on own items; `GET …/issues/<other>/development/` → 404 |
| US4 | Map PR opened → In Review, PR merged → Done; open then merge an MR referencing WEB-1 | WEB-1 moves twice; activity shows mapped member + "via !<iid>"; replay the delivery from the log → no new activity |
| US4 | MR from an account with no Plane mapping says `Closes WEB-2` | Panel shows it, state unchanged; merge by mapped maintainer → Done credited to maintainer |
| US5 | Open MR referencing WEB-1 and WEB-2 | One Plane note on the MR with both rows; edit description to drop WEB-2 → same note edited within ~5 s |
| US5 | Make repo public (no opt-in) | Note shows identifiers + links only |
| US6 | On WEB-3 click **Create branch** | Branch `web-3-<slug>` exists on provider and appears in panel; second click → "already exists – use it?" |
| US7 | Profile → Connections → Connect GitLab (gitlab.com) | Personal connection listed; another user connecting same account → refused; disconnect → links via it show "Needs a new connection" |
| US8 | Settings → Git Sync → Log | Outbound entries show `Authorization`/`PRIVATE-TOKEN` as `[REDACTED]`; project admin sees only own project entries |
| US9 | Seed legacy rows (`github_repositories`, `github_repository_syncs`, `workspace_integrations`) via Django shell, open Git Sync settings as WA twice | Equivalent connection + links once; unusable credential → "Needs re-authorization"; legacy page read-only |

## 4. Security validation checklist (must pass before merge)

Covered by automated tests; re-check manually where noted.

- [ ] Destination policy: loopback, link-local/metadata, `0.0.0.0`, IPv4-mapped IPv6, NAT64, Plane-internal hostnames (`plane-db`, `plane-redis`, …) refused even when inside an allowed private CIDR; DNS answer changing between check and connect cannot bypass (pinned IP); cross-host redirect not followed; same-host redirect to a blocked IP refused.
- [ ] Webhooks: wrong signature, unknown connection, disabled connection → identical 401; payload naming a repository linked only in another workspace changes nothing there; same delivery id on two connections both processed; > 5 MB → 413 without stored body.
- [ ] Secrets: no API response, log entry, error message or Sentry breadcrumb contains a token, private key or webhook secret (grep the DB `git_sync_log_entries` and API responses for the test token values).
- [ ] Attribution: commit author email equal to a member's email does not attribute; mapped user without edit rights → bot.
- [ ] OAuth: callback with foreign/missing/expired state or different signed-in user creates nothing.
- [ ] Permissions matrix (WA/PA/member/guest/other project) for every endpoint in [contracts/app-api.md](./contracts/app-api.md).

## 5. Performance spot-check

With the worker running, fire 100 signed GitLab MR deliveries (pytest helper `plane/tests/unit/git_sync/fixtures/` payloads replayed with `curl`) and check `git_event_deliveries.processed_at - received_at`: p50 ≤ 5 s, p95 ≤ 30 s; webhook HTTP responses < 1 s.
