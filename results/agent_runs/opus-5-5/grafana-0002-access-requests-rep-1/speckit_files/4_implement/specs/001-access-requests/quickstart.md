# Quickstart: Validating Access Requests & Just-in-Time Access

**Feature**: `001-access-requests` | **Plan**: [plan.md](./plan.md)

This guide proves the feature works end to end. It references the contracts and data model rather than repeating them: API shapes in [contracts/rest-api.md](./contracts/rest-api.md), Slack in [contracts/slack-actions.md](./contracts/slack-actions.md), on-call in [contracts/oncall-sources.md](./contracts/oncall-sources.md), configuration in [contracts/settings.md](./contracts/settings.md), states in [data-model.md](./data-model.md).

## Prerequisites

- Go and Node versions pinned in `go.mod` / `.nvmrc`; `pnpm install --frozen-lockfile`.
- `conf/custom.ini`:

  ```ini
  [feature_toggles]
  accessRequests = true

  [access_requests]
  enabled = true
  sweep_interval = 10s
  max_grant_duration = 8h
  oncall_allowed_destinations = 127.0.0.1/32   ; only for the local custom on-call stub below

  [smtp]
  enabled = true
  host = localhost:1025                          ; e.g. `make devenv sources=maildev`
  ```

- Start: `make run` (backend, `localhost:3000`, admin/admin) and `pnpm start` (frontend).
- Seed users via the UI or `/api/admin/users`: `ines` (Viewer), `jonas` (Viewer), `kemal` (Viewer), `org-admin2` (Admin). Create folder `Payments` → subfolder `Prod` → dashboard `Settlement latency`; give `jonas` **Admin** on `Payments`.

## Automated checks

```bash
# Backend unit tests (service, routing, eligibility, sweeper with synctest, SSRF guard, Slack signature)
go test ./pkg/services/accessrequests/...

# Store + end-to-end API integration tests (SQLite by default; DB matrix in CI)
go test -run TestIntegrationAccessRequests ./pkg/services/accessrequests/... ./pkg/tests/api/accessrequests/...

# Migrations golden IDs
go test -run TestOSSMigrationIDsGolden ./pkg/services/sqlstore/migrations/

# Frontend
bash -lc 'pnpm exec jest --no-watch public/app/features/access-requests'
bash -lc 'pnpm typecheck && pnpm lint'

# E2E (Story 1)
bash -lc 'pnpm e2e:playwright e2e-playwright/various-suite/access-requests.spec.ts'
```

Expected: all pass. Lint: `make lint-go`; generated code up to date after `make gen-go`, `make gen-feature-toggles`, `make i18n-extract`.

## Manual scenarios

| # | Scenario (spec ref) | Steps | Expected outcome |
|---|---|---|---|
| 1 | Request page instead of 404 (Story 1.1, FR-002) | As `ines`, open the dashboard URL | Request page with title + folder path only (no description/tags/admins), level picker, duration default 1h, justification |
| 2 | Submit and routing (Story 1.2, 2.1) | Request *View*, 2h, justification | State *pending*; approvers list shows `jonas` and org admins' display names; channels "In-app, Email"; email in SMTP sink for `jonas`; `jonas`'s nav badge shows 1 |
| 3 | Approve + auto-open (Story 1.3, FR-004) | As `jonas`, open `/access-requests` → approve | `ines`'s open request page navigates to the dashboard within ~5s; `ines` appears with *View* on the dashboard *Permissions* tab; timeline shows created/approved/applied |
| 4 | Expiry (Story 1.4, SC-003) | Repeat with a short window: set policy on `Payments` with max 15m, request 15m; or use the integration test that advances time | ≤ 2 min after end: request *Expired*, permission removed, any prior direct level restored |
| 5 | Self-approval impossible (FR-020, SC-004) | As `jonas`, request *Edit* on another dashboard in `Payments` | `jonas` is not listed as approver; `POST …/approve` as `jonas` → `403 accessrequests.notEligible` |
| 6 | Two approvals (Story 2.3) | Policy on `Payments`: `requiredApprovals=2`; two eligible approvers approve | Pending after first, approved after second; same approver twice counts once; any deny → denied |
| 7 | Max duration (Story 2.4) | Policy max 4h; request 6h | `400 accessrequests.durationTooLong` naming 4h |
| 8 | Client cannot pick home (FR-011) | `POST /requests` for a dashboard with an extra `"home": {"kind":"folder","uid":"<folder ines admins>"}` | Request's home is the dashboard's folder; extra field ignored |
| 9 | Elevation without org-admin config (FR-015/016) | As a user who created their own folder, set elevation fields on that folder's policy | `403`; elevation request from a dashboard in it goes to org admins only |
| 10 | On-call auto-approval (Story 3.1–3.3) | As org admin, set *Payments* elevation on-call source `custom` → local stub (e.g. `python3 -m http.server` serving `{"oncall":[{"email":"kemal@…"}]}` on 127.0.0.1) with selector `oncall[].email`; click **Test source**; then as `kemal` request elevation to Editor 2h from the dashboard ⋯ menu | Test source shows status 200, body, extracted email; request approved < 10s with actor "On-call schedule"; stop the stub → next request stays pending with "auto-approval unavailable" and `grafana_access_requests_oncall_lookup_errors_total{source="custom"}` increments |
| 11 | SSRF refusal (FR-033) | Remove `127.0.0.1/32` from `oncall_allowed_destinations`; Test source against `http://169.254.169.254/latest/meta-data/` and `http://127.0.0.1:…` | `400 accessrequests.destinationNotAllowed`, no outbound connection |
| 12 | Role revert guard (Story 3.4, FR-026) | During `kemal`'s elevation, org admin sets him to Admin; let grant end | Role stays Admin; timeline `revert_skipped_changed` |
| 13 | Slack (Story 4) | Create a Slack contact point with bot token and `signingSecret` (once the alerting schema field is available) or set `slack_app_signing_secret`; link it in the `Payments` policy; expose Grafana with a tunnel and set the Slack app's interactivity URL to `/api/access-requests/slack/actions` | One message with Approve/Deny; approve as Slack user whose email = `jonas` → message "Approved by Jonas …"; replaying the request body after 5 min or with a modified body → `401`, counted in `grafana_access_requests_slack_actions_rejected_total`; contact point without secret → only *Open in Grafana* |
| 14 | Reminder, extend, revoke (Story 5) | 30-min grant; wait for T-15m; use **Extend**, approve; separately revoke another grant | Reminder email + in-app; same grant's `endAt` moves (no second grant); revoked access gone on next page load, card shows *Revoked by …* |
| 15 | Separately granted access kept (Story 5.4, SC-009) | During `ines`'s View grant, add `ines` to a team that has View on the dashboard; let grant end | `ines` still has access via the team |
| 16 | Teams (Story 6) | `ravi` requests to join `sre-platform`; policy without permanent → permanent refused; time-boxed approved then expires | Member during window, removed after; pre-existing members never removed |
| 17 | Cross-org (Story 7) | Create org 2 with a dashboard; open `/d/<uid>?orgId=2` as `ines` (org 1 only) | Request page for org 2; after approval by org-2 folder admin, `ines` is in org 2 with role `None` + View; after expiry the membership is removed. With `cross_org_requests=false` → existing not-found |
| 18 | Org admin controls (Story 8) | `/admin/access-requests`: disable elevation; then disable the feature | Elevation option hidden and API `400 accessrequests.elevationDisabled`; with feature disabled, pages show existing errors and active grants still expire on schedule |
| 19 | Visibility and rate limits (FR-046, FR-048) | As an unrelated Viewer, `GET /requests/{uid}` of someone else's request; fire 50 previews quickly; create 21 pending requests | `404`; `429`; 21st → `422 accessrequests.tooManyPending` |
| 20 | Plain-text rendering (FR-037) | Justification `<img src=x onerror=alert(1)> <!channel> @here` | Rendered literally in UI, email and Slack; no mention triggered |

## Observability check

`curl -s localhost:3000/metrics | grep grafana_access_requests_` shows the collectors listed in research R17; server logs contain `logger=accessrequests` entries for create/decide/apply/revert without secrets or justification-embedded tokens.

## Results

Recorded during `/speckit-implement`:

| Check | Result |
|---|---|
| `go test ./pkg/services/accessrequests/...` (service, store, eligibility, sweeper with synctest, rate limits, `oncall/`, `slack/`) | Pass |
| `go test ./pkg/services/navtree/... ./pkg/setting/ ./pkg/api/frontendsettings/ ./pkg/services/accesscontrol/ossaccesscontrol/` | Pass |
| `TestIntegrationAccessRequests*` in `pkg/tests/api/accessrequests` (resource, policies, elevation, team, cross-org, disabled), SQLite | Pass, except `TestIntegrationAccessRequestsElevationOnCall`, which could not be built because the host disk was full |
| `TestOSSMigrationIDsGolden` | Fails until a human regenerates the golden file (see tasks.md Implementation Notes) |
| Frontend: `tsc --noEmit`, ESLint, `jest public/app/features/access-requests` | Pass (65 tests) |
| Playwright spec `access-requests.spec.ts` | Not run (needs a running Grafana with the feature enabled) |
| Manual scenarios 1–20 | Not run in this environment; scenarios 2–9, 12, 14, 16–19 are covered by the automated service and API tests |
