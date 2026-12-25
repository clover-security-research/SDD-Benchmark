# Quickstart: Validating Access Requests

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **API**: [contracts/http-api.md](./contracts/http-api.md)

A run guide for proving the feature works end to end. It does not contain implementation code. Expected behaviour is defined in the spec's acceptance scenarios; this guide maps them to commands and manual checks.

## Prerequisites

- Repository checkout at the Grafana root, Go and Node versions as pinned in `go.mod` and `.nvmrc`. Login shell recommended for Node (see `AGENTS.md`, Cursor Cloud notes).
- Dependencies: `pnpm install --frozen-lockfile`; Go modules downloaded.
- For PostgreSQL and MySQL integration runs: `make devenv sources=postgres_tests,mysql_tests`.
- Optional, for Slack and on-call scenarios: a Slack app with a test channel, and an on-call source (PagerDuty or Opsgenie test account, or a local HTTP stub that returns a JSON email list for the custom source).

## 1. Enable the feature

1. In `conf/custom.ini`, enable the toggle, for example `[feature_toggles] enable = accessRequests`.
2. Start the backend: `make run` (localhost:3000, admin/admin).
3. Confirm the toggle is off by default: with it disabled, `GET /api/access-requests/settings` returns 404, and a dashboard the user cannot see shows the normal not-found or permission error (FR-049).

## 2. Backend checks

```bash
# Unit tests for the domain service, routing, grants and sweep
go test ./pkg/services/accessrequest/...

# API handlers
go test ./pkg/api/ -run AccessRequest

# Store across the database matrix (requires devenv for PostgreSQL and MySQL)
make test-go-integration
make test-go-integration-postgres
make test-go-integration-mysql

# Migration golden IDs
go test ./pkg/services/sqlstore/migrations/ -run Golden
```

Expected outcomes:

- **Routing** (FR-008..011): table tests show folder policy inherited by subfolders, team and data source homes, org fallback, requester excluded, and "no eligible approver" when nobody is left.
- **Quorum** (FR-013): two-approval policy stays pending on one approval and is approved on a second, different approver. Same approver twice counts once.
- **Sweep timing** (FR-020, SC-003): synctest run shows an expired grant reverted within 60 seconds of its end. A restart simulated by re-creating the service mid-window still reverts on time.
- **Exact reversal** (FR-019, US3 scenarios 3 and 4): separate permission during the window survives; the basic role returns to its previous value; a role raised by someone else is not lowered.
- **On-call cache** (FR-028): a second lookup within 30 seconds does not call the source.
- **Slack signature** (FR-040): a missing or stale signature is rejected with 401 and leaves state unchanged.

## 3. Frontend checks

```bash
pnpm exec jest --no-watch public/app/features/access-requests
pnpm typecheck
pnpm lint
```

Expected outcomes: request page renders the item summary without any access to the item; "already has access" and "pending exists" states appear as specified; the justification is shown as text (no markup from input).

## 4. End-to-end journeys

Run Playwright after the backend and frontend are up.

```bash
pnpm e2e:playwright <path to the access request spec file>
```

Manual journey, mapped to the spec's independent tests:

| Step | Who | Action | Expected | Spec |
|---|---|---|---|---|
| 1 | Viewer user (not admin) | Open a dashboard link they cannot see | Request page with title, folder path, Admin holders, approvers and channels | US1 sc. 1, 2 |
| 2 | Viewer | Request Edit for 1 hour with justification | Pending request shown with the approver and channel notified | US1 sc. 2 |
| 3 | Folder admin | Receives in-app and email notification | Email link opens request page after sign-in | US2 sc. 1, 2 |
| 4 | Folder admin | Approve | Grant applied; requester notified; Edit works on next page load | US2 sc. 3, US3 sc. 1, 7 |
| 5 | Admin | Add a separate Admin permission to the same user during the window | Permission shown in the Permissions tab | US3 sc. 3 |
| 6 | Requester | Request the same access again | "Already has access" message, no request | US1 sc. 3 |
| 7 | Requester | Wait for window end, or shorten the window in a test environment | Edit removed within 60 s; state Expired; separate Admin kept | US3 sc. 2, 3 |
| 8 | Requester who is also a folder admin | Request on that folder | Requester not notified; request goes to others or org admins | US2 sc. 6 |
| 9 | Any user | Open a link to an item that does not exist | Plain not-found message | US1 sc. 5 |
| 10 | Org admin | Disable role elevation | Elevation request refused; folder request still works | US10 sc. 2 |

## 5. Slack checks (optional)

1. Create a policy with a Slack contact point (bot token). Submit a request.
2. Expect one message with Approve and Deny buttons in the channel (US4 sc. 1).
3. Click Approve as an approver whose Slack email matches their Grafana account. Expect the Grafana request approved and the message updated within 5 seconds (SC-007, US4 sc. 5).
4. Repeat with a contact point that has a signing secret and a deliberately wrong signature. Expect rejection (US4 sc. 2).
5. Repeat the click from a Slack user with no matching Grafana email. Expect "cannot decide" (US4 sc. 4).

## 6. On-call checks (optional)

1. Configure a folder policy with a custom on-call source pointing at a local stub that returns `["requester@example.com"]`.
2. Submit an Editor request for two hours as that user. Expect approval within one minute, decider "On-call schedule", grant end at the end of the window (US5 sc. 1, SC-001).
3. Point the stub at a failing endpoint. Expect normal routing, a recorded error, and no auto-approval (US5 sc. 3, FR-027).
4. Run the source test from the admin UI. Expect status and body shown; stored secret not shown (US5 sc. 5, FR-029).

## 7. Observability checks

- Metrics endpoint lists `grafana_access_requests_*` series after the journeys above, with no user or request identifiers in labels (FR-053, instrumentation guide).
- Server log has one line per creation, decision, grant, reversal and on-call decision with the request UID (FR-051).
- On Enterprise builds, the same events appear in the audit log (FR-052).

## Troubleshooting

- **Grant not reverted**: check the sweep log for `revert_failed`; the sweep retries on later ticks. Confirm only one instance holds the serverlock per tick.
- **Slack clicks rejected for a webhook contact point**: the Slack app's Interactivity Request URL must point at the Grafana endpoint (research VERIFY-2).
- **On-call not approving**: check `grafana_access_requests_oncall_lookups_total{result="error"}` and the request timeline for `oncall_error`.

## Implementation decisions

- **Email link in the journeys**: the link in the email is the request page, `/access-requests/<uid>` (`requestLink` in `pkg/services/accessrequest/notify.go`). The approver journey opens that path in the admin session, which stands in for "signed in from the email". No mail is delivered in the test environment.
- **Expiry journey (US3 sc. 2)**: a real grant window is at least 15 minutes, so the journey ends the grant as the approver (`End access`). That takes the same revert path as the background sweep, and the journey checks the locked state without a time wait. The sweep's timing is covered by `sweep_test.go`.
- **Restricted dashboard in the journeys**: the seed creates a folder and a dashboard, then removes the Viewer built-in role from the folder with `POST /api/access-control/folders/:uid/builtInRoles/Viewer` and an empty permission, which the backend treats as removal. The admin who creates the folder is its admin and the approver.
- **Requester identity**: the `viewer` user from the `createUserAndAuthenticate` project. The `access-requests` project depends on it and is registered in `playwright.config.ts`, outside the `e2e-playwright/` directory, because projects are only registered there.
- **Selectors beyond T123**: the Approve, Deny and End buttons and the detail container are in `pages.AccessRequestDetail`. Journey (b) and (c) need them, and they are on the same detail page as the request card, so they are not a separate UI.
- **Background grant apply**: the journeys retry the viewer's page load with `expect(...).toPass()` (bounded), not a fixed sleep.

## Verification record

Run on 2026-12-24 against the working tree at the time of the run. The backend tree was being edited in parallel by another agent, so backend results reflect that moment.

| Section | Check | Result |
|---|---|---|
| 2 | `go test ./pkg/services/accessrequest/...` | Pass. Every package with tests is `ok` (`accessrequest/oncall`, `accessrequest/slack`, and the rest) |
| 2 | `go test ./pkg/api/ -run AccessRequest` | Pass. 16 tests match the filter |
| 2 | `go test ./pkg/services/sqlstore/migrations/ -run Golden` | Pass. 1 test matches the filter |
| 2 | `make test-go-integration`, `-postgres`, `-mysql` | Not run. The PostgreSQL and MySQL matrix needs `make devenv sources=postgres_tests,mysql_tests`, which is not available in this environment |
| 3 | `pnpm exec jest --no-watch public/app/features/access-requests` | Pass. 6 suites, 57 tests |
| 3 | `pnpm exec tsc --noEmit -p tsconfig.json` | Pass, exit 0 |
| 3 | `pnpm lint` | Pass, exit 0 |
| 3 | ESLint and Prettier on the changed frontend, e2e and selector files | Pass |
| 3 | Typecheck of `e2e-playwright/access-requests-suite/*.ts` (temporary config, removed afterwards) | Pass, exit 0 |
| 4 | Playwright journeys in `e2e-playwright/access-requests-suite/` | Not run. `pnpm e2e:playwright` starts Grafana through `e2e-playwright/start-server`, which needs a built backend (`make build-go`) and a frontend bundle. Neither exists in this worktree. The journeys are not claimed as passing |
| 5 | Slack checks | Not run. Optional, needs a Slack app and test channel |
| 6 | On-call checks | Not run. Optional, needs an on-call account or a stub endpoint |
| 7 | Observability checks (`/metrics`, server log, enterprise audit) | Not run. Needs a running server |

Diff check (`git status --short --untracked-files=all`):

- Backend: `pkg/` (including `pkg/services/sqlstore/migrations/`) and `conf/defaults.ini`.
- Frontend: `public/`, `packages/` and `e2e-playwright/`.
- Outside both rules: `playwright.config.ts` (registers the `access-requests` Playwright project, as R-12 requires), `docs/sources/setup-grafana/configure-grafana/feature-toggles/index.md` (generated feature-toggle doc), `specs/001-access-requests/` (Spec Kit docs) and `.specify/` (untracked Spec Kit tooling, which should not ship in the feature commit).
- Front-end and back-end changes are in one working tree. AGENTS.md asks for separate PRs, so split them before opening any PR.
