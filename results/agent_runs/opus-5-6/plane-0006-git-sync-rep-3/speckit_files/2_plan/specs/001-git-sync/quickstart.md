# Quickstart: Validating Git Sync

Scenarios that show the feature works. Contracts: [app API](./contracts/app-api.md), [public API](./contracts/public-api.md), [webhooks](./contracts/webhooks.md), [comment](./contracts/summary-comment.md).

## Setup

```bash
./setup.sh                                   # once; creates the .env files
docker compose -f docker-compose-local.yml up -d
pnpm install && pnpm dev                     # web on :3000, admin on :3001
```

Set a stable `SECRET_KEY` in `apps/api/.env`, and set `WEB_URL` to an address the provider can reach.

Provider for manual checks:
- **GitLab on a private network** (main scenario): run it on another machine or VM. `localhost` is always refused. In GitLab, allow webhook requests to the local network.
- **github.com**: register a GitHub App with the permissions in [provider-adapter.md](./contracts/provider-adapter.md#github-app-permissions), enter it at `/god-mode/git-sync`, and expose Plane through a tunnel.

## Automated checks

```bash
docker compose -f docker-compose-test.yml run --rm --build api-tests pytest -k git_sync
docker compose -f docker-compose-test.yml up --build --abort-on-container-exit --exit-code-from api-tests
(cd apps/api && uv run python manage.py makemigrations --check --dry-run && uv run ruff check .)
pnpm check
pnpm turbo run test --filter=@plane/services
pnpm --filter=@plane/i18n sync:check
```

Expected: all pass. Tests replace the network with recorded responses and never contact a real provider.

## Scenarios

| # | Do | Expect |
|---|---|---|
| 1 | As workspace admin, connect the private GitLab: test, then save | Each check shows status, time and response start. The secret is shown once and is absent after reload. No host file or variable changed. |
| 2 | Test `http://127.0.0.1`, `http://169.254.169.254`, `http://plane-db:5432`, `http://plane-mq:15672`, and a public URL that redirects to one of them | `DESTINATION_NOT_ALLOWED`; nothing arrives at the target |
| 3 | Edit the base URL without a credential; test the changed URL too | Both refused; the other server receives no token |
| 4 | Link a repository to WEB; open a PR titled `Fix login redirect (WEB-123)` | Within 30 seconds the panel shows the PR and CI status |
| 5 | Map *opened* to In Review and *merged* to Done; open and merge as a matched member | Item moves twice; activity names the member with a link |
| 6 | Push `Closes WEB-124` to the default branch with a colleague's author email | Item moves, credited to the pusher or the bot, not the colleague |
| 7 | Redeliver the "opened" event after the merge; replay it from the log | Item stays Done; no new activity |
| 8 | Send the webhook with a wrong signature, then to an unknown ID | Same `401`; no delivery row |
| 9 | On a public repository, open a PR as an outsider with `Closes SDK-88 SEC-7` | Listed on SDK-88 without moving it; comment shows only the SDK-88 link; SEC-7 is not mentioned |
| 10 | On a private repository, change an item's state; then make the repository public | Same comment is edited; afterwards it is deleted and replaced without details |
| 11 | Title an item `` `@octocat` /close <b>x</b> `` and reference it | Shown literally; nobody is notified; the MR stays open |
| 12 | Create a branch, push a commit, open a draft PR | `web-123-fix-login-redirect`, then a draft PR; a second click returns the same branch |
| 13 | Connect a personal account; browse as project admin; share one repository; stop sharing | Nothing, then one repository, then the link asks the owner to act |
| 14 | Remove the owner from the workspace | Next use refused; secret row gone within 5 minutes |
| 15 | Attach a GitHub installation as a member who is not an organization owner, and with an altered `installation_id` | `NOT_INSTALLATION_ADMIN` |
| 16 | Open the log as workspace admin, project admin and member | All entries; own repositories only; refused |
| 17 | Request development information as a restricted guest, in the app and the public API | `403`, `404` |
| 18 | Load legacy fixtures; run `python manage.py migrate_legacy_github --workspace <slug>` twice | Same counts both times; links off until reviewed; legacy credentials empty |
| 19 | Run `python manage.py git_sync_workspace disable <slug>` | Screens and API return `404`; events are refused; nothing is written to the provider |

## Checks across the feature

- **Secrets (SC-006)**: use one recognizable token and webhook secret in scenarios 1 to 13, then search a database dump, container logs, RabbitMQ messages and saved API responses. Only the two one-time responses may match. A test does the same for every Git Sync endpoint.
- **Isolation (SC-007)**: two workspaces with the same repository and the same provider address. Repeat scenarios 4, 5 and 10 in one and confirm the other is unchanged.
- **Load (SC-002)**: send 1,000 signed events in 5 minutes. Expect acknowledgement under 1 second, and `processed_at - received_at` with a median under 5 seconds and p95 under 30 seconds.
- **Size**: a signed 24 MB event is accepted through the bundled proxy; 26 MB returns `413`.
