# Quickstart & Validation Guide: Access Requests & Just-in-Time Access

**Feature**: `001-access-requests` | **Plan**: [plan.md](./plan.md)

This guide shows how to check end to end that the feature works. It does not contain the implementation. For endpoint shapes, see [contracts/http-api.md](./contracts/http-api.md); for the Slack callback, [contracts/slack-interactions.md](./contracts/slack-interactions.md); for tables and state rules, [data-model.md](./data-model.md).

## Prerequisites

- Go and Node versions pinned in `go.mod` / `.nvmrc`. `pnpm install --frozen-lockfile`.
- Generated code is up to date after the toggle, Wire and swagger changes: `make gen-feature-toggles`, `make gen-go`, `make swagger-gen`, `make i18n-extract`.
- `conf/custom.ini`:
  ```ini
  [feature_toggles]
  iam.accessRequests = true

  [access_requests]
  enabled = true
  sweep_interval = 10s
  max_grant_duration = 8h
  allow_cross_org_requests = true
  ```
- Run `make run` (backend, `localhost:3000`, admin/admin) and `pnpm start` (frontend).
- Seed data (UI or API as admin): org 1 with users `viewer1` (Viewer), `editor1` (Editor, Admin on folder `Prod`), `admin2` (org Admin). Folder `Prod` → subfolder `Payments` → dashboard `Payments overview` (no permissions for Viewers). Team `SRE`. Org 2 with a dashboard `Freight`.
- Optional: a Slack app with a bot token (`chat:write`, `users:read`, `users:read.email`) and a signing secret, a tunnel to the local instance (for Slack callbacks), and a small HTTPS stub that returns `{"oncall":[{"email":"viewer1@example.com"}]}`. Run the stub on a public test host, or add its host to `oncall_allowed_hosts` for local runs.

## Automated checks

| Scope | Command | Expectation |
|-------|---------|-------------|
| Backend unit (service, routing, appliers, revert rules, Slack signature, safeclient, JMESPath) | `go test ./pkg/services/accessrequests/...` | Pass. Sweeper and expiry tests use `testing/synctest` (no sleeps) |
| Backend integration (store, migrations, conditional updates, unique `pending_key`) on the DB matrix | `go test -run TestIntegration ./pkg/services/accessrequests/...` and `make test-go-integration-postgres` / mysql | Pass on SQLite, MySQL and Postgres |
| Migration IDs | `go test -run TestMigrationIDs ./pkg/services/sqlstore/migrations/` | Golden file includes the new migration IDs |
| API (HTTP handlers through test server) | `go test -run TestAccessRequestsAPI ./pkg/services/accessrequests/api/...` | Pass |
| Settings parsing | `go test -run TestAccessRequestsSettings ./pkg/setting/` | 24h ceiling, defaults |
| Frontend | `pnpm exec jest --no-watch public/app/features/access-requests` | Pass |
| E2E | `pnpm e2e:playwright e2e-playwright/various-suite/access-requests.spec.ts` | Pass |
| Lint/types | `make lint-go`, `pnpm lint`, `pnpm typecheck` | Clean |

## Manual scenarios

Each scenario lists the steps and the expected outcome. They map to the spec's user stories and success criteria.

### S1 — Core loop (US1, SC-002, SC-003, SC-005)
1. As `viewer1`, open the URL of `Payments overview`. **Expect** a request page (not "not found") with View/Edit/Admin, a pre-filled duration and a justification field, and approver names but no emails.
2. Choose View, set 1 minute (with a test policy max), add a justification and submit. **Expect** a pending page that lists who was asked. `editor1` and `admin2` get an in-app badge and an email (check the SMTP log or MailHog via `make devenv sources=smtp` if available).
3. As `editor1`, open *Access requests* → *To decide* → the request, and approve. **Expect** `viewer1` can reload the dashboard immediately, the timeline shows "Approved by editor1 · web", and the requester is notified.
4. Wait for the end time plus one `sweep_interval`. **Expect** `viewer1` gets not-found or the request page again, and the request is *Expired*. Check `GET /api/access-requests/{uid}` and grant `changes` show `previousLevel:""`.
5. Repeat, but during the window have `admin2` give `viewer1` a permanent View on the folder. **Expect** that after expiry `viewer1` keeps access (SC-005).
6. Restart the server while a grant is active and keep it down past `ends_at`. **Expect** a revert within one interval after startup (SC-003).

### S2 — Validation and guards (US1-6/7, Edge Cases, FR-007/010/013)
- `POST /api/access-requests` with `durationSeconds` above the max → `400 accessrequests.durationTooLong`, and the message states the maximum.
- Submit the same request twice → `409 accessrequests.duplicate` with `existingUid`.
- Send `home` set to another folder → `400 accessrequests.homeMismatch`.
- As `editor1` (folder Admin), request Admin on a dashboard in `Prod` → `alreadyGranted` / redirect.
- In a test org whose only org admin is the requester, request membership of a team that has no team admins → `400 accessrequests.noApprover`.
- As the requester, call `POST /{uid}/approve` on their own request → `403 notApprover`. In no channel can the requester decide their own request (SC-004).
- As an unrelated Viewer, `GET /{uid}` → `404`.

### S3 — Two approvals and policies (US4, FR-016, FR-033, FR-035)
1. As `editor1`, open the `Prod` folder → *Access requests* tab, set required approvals = 2, max 4h, and save. Try a max of 30h → rejected (instance max 8h).
2. Request a dashboard in `Payments` (the subfolder inherits). **Expect** the policy shows "Inherited from Prod", 2 approvals are needed, and the same approver approving twice (web, then API) counts once. A second distinct approver approves → *Approved*.
3. Approve and deny concurrently (two parallel `curl` calls) on a fresh request. **Expect** exactly one final state. Access exists only if it is *Approved*.
4. As `viewer1`, `GET /api/access-requests/policies/folder/<ProdUID>` → `403 policyForbidden`.

### S4 — Slack (US2, FR-038/039, SC-004, SC-008)
1. In Alerting → Contact points, edit a Slack contact point (bot token) and set **Signing secret**. Point the Slack app's Interactivity URL at `/api/access-requests/slack/interactions/1/<cpUid>` (via the tunnel). Select it in the `Prod` policy.
2. Create a request. **Expect** one Slack message with Approve/Deny. Click Approve as a Slack user whose email matches `editor1`. **Expect** the grant is applied, the message changes to "Approved by editor1 · 1h", and the timeline shows channel *slack*.
3. Replay the captured callback with `curl` (same headers and body) → no second decision. Change one byte in the body → `401`. Send a timestamp older than 5 minutes → `401`.
4. Click as a Slack user who does not map to an approver → ephemeral "you are not an approver" and no decision.
5. Remove the signing secret → new messages show only *Open in Grafana*. Callbacks → `401`.

### S5 — On-call auto-approval and elevation (US3, FR-027/028/029, SC-001)
1. As `admin2`, set the org default policy's on-call source to Custom (stub URL, `emailsPath` = `oncall[].email`) and click **Test source**. **Expect** `ok`, the HTTP status and the email list, with no body or headers shown.
2. As `viewer1`, use *Request elevation* → Editor, 2h. **Expect** *Approved* within 10 s by "On-call schedule", and the role is Editor.
3. Use a fake clock or a short max to let it expire. **Expect** the role is back to Viewer. Repeat, but have `admin2` change the role to Admin during the window. **Expect** Admin is kept.
4. Make the stub return 500 or hang for more than 5 s. **Expect** fallback to human approval, `grafana_access_requests_oncall_lookup_errors_total{source="custom"}` increases, and a log line is written.
5. SSRF: set the custom URL to `https://127.0.0.1/`, `https://169.254.169.254/`, `http://…` or a host redirecting to a private IP. **Expect** **Test source** returns `blocked_destination` / `non_https` and no request is made to the internal host.
6. Turn off role elevation in `/admin/access-requests`. **Expect** the menu entry is hidden and a direct API submission returns `kindNotAllowed`.
7. Put an on-call source on the `Prod` folder policy, then request elevation as an on-call user. **Expect** no auto-approval (only the org default can auto-approve elevation).

### S6 — Reminder, extend, revoke (US5)
1. Create a 20-minute grant (with `reminder_lead_time = 15m`). **Expect** a reminder with *Extend* after about 5 minutes.
2. Extend by 1h and approve. **Expect** the same grant UID with the new `ends_at` = approval time + 1h, and no second grant.
3. Revoke from the request page as `editor1`. **Expect** access is gone immediately, the request is *Revoked* and the requester is notified.

### S7 — Teams and cross-org (US6, US7)
1. With a `SRE` team policy that allows permanent membership, request *Permanent* → after approval the member has no end time. With it disallowed, the option is hidden and the API returns `permanentNotAllowed`.
2. Time-boxed membership for a user who is already a member → `alreadyGranted`. For a non-member, after expiry the membership is removed.
3. As `viewer1` (org 1 only), open org 2's `Freight` link and a made-up UID in org 2. **Expect** identical previews. Submit for `Freight`. An org 2 admin approves, so `viewer1` is in org 2 with role `None` and can open `Freight`. After expiry, both the permission and the org 2 membership are gone. With `allow_cross_org_requests=false`, the user sees the normal not-found page.

### S8 — Observability (FR-043/044)
- `curl -s localhost:3000/metrics | grep grafana_access_requests_` shows the metrics in [contracts/ui-and-config.md](./contracts/ui-and-config.md), with no user, org or UID labels.
- The server log has `logger=accessrequests.audit` lines for create, decision, grant_applied and grant_reverted, and contains no justification text or secrets.
