# Quickstart: validating Git Sync

How to prove the feature works once it is implemented. Interfaces are in [contracts/](./contracts/), tables in [data-model.md](./data-model.md), decisions in [research.md](./research.md).

## Prerequisites

- `./setup.sh` once (creates `apps/api/.env`); uv at the `required-version` in `apps/api/pyproject.toml`.
- Docker, pnpm.
- For the manual scenarios: a GitHub organisation where you can install a GitHub App, and/or a GitLab group with an access token. A self-managed GitLab reachable from the API container covers the private-host scenarios.
- A way for the code host to reach your API on `:8000` (a tunnel) for live webhooks; the automated tests need none — they post signed fixture payloads.

## 1. Automated checks

```bash
# Backend: full suite, isolated stack
docker compose -f docker-compose-test.yml up --build --abort-on-container-exit --exit-code-from api-tests

# Backend: only Git Sync
docker compose -f docker-compose-test.yml run --rm --build api-tests pytest -k git_sync
docker compose -f docker-compose-test.yml run --rm --build api-tests pytest -m unit -k git_sync
docker compose -f docker-compose-test.yml down -v

# Lint, migration lockfile
cd apps/api && uv run ruff check . && uv run python manage.py makemigrations --check --dry-run

# Frontend
pnpm check
pnpm --filter=@plane/i18n sync:check
```

Expected: everything green; `makemigrations --check` reports no changes; `migrations_lockfile.txt` names the new `db` migration.

The tests never contact a real code host: the outbound client is exercised against a local stub server bound inside the test container, and DNS resolution is patched the same way `test_url_security.py` does.

### What the suites must demonstrate

| Area | Location | Proves |
|---|---|---|
| Outbound policy | `plane/tests/unit/git_sync/test_outbound_policy.py` | loopback / link-local / metadata refused even when trusted; private refused unless trusted and self-managed; never on cloud; DNS-rebinding pin; cross-origin redirect and next-page not followed; no credential leaves `credential_origin`; CA bundle validation; TLS verify cannot be disabled (FR-003/004/005/010) |
| Redaction | `…/unit/git_sync/test_redaction.py` | header allow-list, URL scrubbing, token-shaped strings, token-endpoint bodies never stored (FR-051) |
| References | `…/unit/git_sync/test_references.py` | identifier grammar, word boundaries, case, closing keywords, 50-item cap, 64 KB input bound, pathological inputs finish in linear time (FR-028/030/036) |
| Branch names | `…/unit/git_sync/test_branch_name.py` | valid, length-limited names for hostile titles (FR-048) |
| Comment rendering | `…/unit/git_sync/test_summary_comment.py` | escaping, mention defusing, public vs private detail, collapse above 10, no e-mails (FR-044/045/047) |
| Provider parsing | `…/unit/git_sync/test_github_events.py`, `test_gitlab_events.py` | fixture payloads → normalised events |
| Connections | `plane/tests/contract/app/test_git_sync_connections_app.py` | role matrix; no secret in any response; secret shown once; base-URL change needs credentials; cross-workspace ids → 404 (US1, FR-002/009/010) |
| Installation proof | `…/contract/app/test_git_sync_github_install_app.py` | installation id without proof refused; state single-use, session-bound, expiring (FR-011/015) |
| Personal connections | `…/contract/app/test_git_sync_personal_connections_app.py` | unshared connection unusable by others incl. admins; no token stored until shared; duplicate account refused; revoked on member removal / leave / deactivation (US7) |
| Links | `…/contract/app/test_git_sync_links_app.py` | role matrix; inaccessible repository or foreign connection refused; mapping to another project's state refused (US2, FR-021/035) |
| Webhook intake | `…/contract/app/test_git_sync_webhook_app.py` | identical 401 for unknown connection and bad secret; size limit; duplicate delivery; same delivery id on two connections both accepted; event naming another connection's repository changes nothing; flag off → nothing stored (FR-023–027) |
| Automation | `plane/tests/unit/bg_tasks/test_git_sync_automation.py` | each trigger; completed items not moved; no write access → no pre-merge automation; actor resolution order; typed commit e-mail never makes a user the actor; replay produces no second change or activity (US4) |
| Development panel | `…/contract/app/test_git_sync_development_app.py` | restricted guest gets the same refusal as the work item; 20-commit cap; unlinked-project identifier leaves no trace; published-view API contains no Development keys (US3, FR-032) |
| Sync log | `…/contract/app/test_git_sync_log_app.py` | workspace-admin vs project-admin views; replay; 30-day retention task (US8) |
| Legacy migration | `…/contract/app/test_git_sync_legacy_migration_app.py` | all associations carried over; second and concurrent runs change nothing; non-admin cannot trigger; migrated connections need re-authorization (US9) |
| Public API | `plane/tests/contract/api/test_git_sync_api.py`, extended `test_api_permission_parity.py` | same outcomes as the app per role (FR-022) |
| Bot | `plane/tests/unit/git_sync/test_bot.py` | cannot sign in, has no token, not in seat counts, project membership follows links (FR-041) |

## 2. Run it locally

```bash
docker compose -f docker-compose-local.yml up -d     # API on :8000, worker, beat, db, redis, mq
pnpm dev                                             # web :3000, admin :3001
```

In the admin app (`:3001`) open **Git Sync**: enter the GitHub App and OAuth app values, and (for a private host) add its host name under *Trusted hosts*.

## 3. Manual scenarios

Each maps to a user story's independent test.

| # | Do | Expect |
|---|---|---|
| 1 (US1) | As workspace admin: Settings → Integrations → Git Sync → *Add connection* → self-managed GitLab, base URL + group token → *Test connection* → *Save* | Per-check status / time / excerpt; connection listed `active`; webhook URL and secret shown once; reloading the page or calling `GET …/connections/<id>/` shows no secret |
| 1b | Same with base URL `http://127.0.0.1:8000` and with `http://169.254.169.254/` | Refused before any request is made, with the "ask your instance admin" explanation; adding these to the trusted list is rejected (and would not help) |
| 1c | Base URL of a private host not on the trusted list; then trust it in the admin app and retry without restarting anything | Refused, then accepted |
| 1d | github.com: *Add connection* → install the app; then open the setup callback URL by hand with another installation id | First attaches; second is refused |
| 2 (US2) | As project admin: Project settings → Git Sync → *Link repository*; link the same repository from a second project; try as a project member | Both links listed; member refused |
| 3 (US3) | Push branch `web-123-test`, open a PR titled "Fix login (web-123)", push a commit "web-123 tweak" | All three on WEB-123's Development panel within 30 s, linking to the host; a PR mentioning an item of an unlinked project shows nowhere |
| 4 (US4) | Map *PR opened → In Review*, *PR merged → Done*; open then merge a PR saying `Closes WEB-123`; redeliver both events from the code host | Two state changes with activity "via Git Sync" linking to the PR; redelivery changes nothing |
| 5 (US5) | Private repository: PR mentioning two items; edit the description; move an item | One comment, edited in place within ~5 s; on a public repository only identifiers and links |
| 6 (US6) | On a work item: *Create branch*, then *Open draft PR* | Branch `web-123-<slug>` from the default branch; draft PR with the identifier in the title; both in the panel |
| 7 (US7) | As a member: Profile → Connections → connect; merge a PR; as another project admin try to browse that connection's repositories; then share it | State change credited to the member; browse refused until shared |
| 8 (US8) | Break a mapping (delete the state), trigger an event, open the log, fix, *Replay* | Failed entry with error; replay succeeds once; outbound entries show `[redacted]` for `Authorization` |
| 9 (US9) | On a database seeded with legacy `GithubRepositorySync` rows, open Git Sync settings as admin, twice | Links and a connection needing re-authorization appear once; legacy page shows the read-only banner |

## 4. Spot checks for the cross-cutting criteria

- **SC-006**: `grep` every Git Sync API response captured in the contract tests and the worker logs of a manual run for the test token / secret values — no hit.
- **SC-007**: with two workspaces each holding a per-connection webhook, send workspace B's signed event naming workspace A's repository id — A's tables are unchanged (covered by the webhook contract test; repeat by hand with `curl` if desired).
- **SC-002**: `processed_at − received_at` on `git_event_deliveries` after scenario 3.
