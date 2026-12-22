# Quickstart: Validating Access Requests

This guide shows how to prove the feature works end to end. Endpoint shapes are in [contracts/http-api.md](./contracts/http-api.md), tables in [data-model.md](./data-model.md), and design choices in [research.md](./research.md).

## Prerequisites

- The toolchain from `AGENTS.md`: Go per `go.mod`, Node per `.nvmrc`, `pnpm install --frozen-lockfile`.
- `conf/custom.ini`:

  ```ini
  [feature_toggles]
  accessRequests = true

  [access_requests]
  enabled = true
  sweep_interval = 10s
  max_grant_duration = 8h

  [smtp]
  enabled = true
  host = localhost:1025   ; e.g. `make devenv sources=smtp` (MailDev) to capture emails
  ```

- Start the backend with `make run` and the frontend with `pnpm start`. Sign in at `localhost:3000` as admin/admin.
- Fixtures, created through the UI or API as admin:
  - users `ines` (Viewer), `jonas` (Viewer) and `kemal` (Viewer);
  - folder `Payments` with subfolder `Prod`, and dashboard `Payments overview` in `Prod`;
  - give `jonas` the **Admin** permission on `Payments`;
  - make sure the `Viewer` basic role has **no** permission on `Payments`.

## Automated checks

```bash
# Backend unit tests (service, resolver, revert rules, Slack verification, egress guard)
go test ./pkg/services/accessrequest/...

# SQL-matrix integration tests (concurrency, partial-unique slots, sweeper)
go test -run TestIntegration ./pkg/services/accessrequest/...
make devenv sources=postgres_tests,mysql_tests && make test-go-integration-postgres

# Settings parsing and feature toggle generation
go test -run TestAccessRequests ./pkg/setting/
make gen-feature-toggles && git diff --exit-code pkg/services/featuremgmt/

# Frontend
pnpm exec jest --no-watch public/app/features/access-requests
pnpm typecheck && pnpm lint

# E2E (US1 happy path)
pnpm e2e:playwright e2e-playwright/access-requests/request-and-approve.spec.ts
```

The sweeper and on-call cache tests use `testing/synctest`. They must not sleep.

## Manual scenarios

Each scenario maps to a spec user story. "Expect" lines are pass criteria.

### 1. Request → approve → revert (US1)

1. As `ines`, open `/d/<payments-overview-uid>`.
   Expect the request card, not "Dashboard not found". It shows the title, folder path `Payments / Prod`, the org, approver **Jonas** (display name only, no email) and no description, tags or data source details.
2. Pick *View* and *15m*, enter a justification and submit.
   Expect state *Pending* and "Notified: in-app, email".
3. As `jonas`, open *Access requests → To review* and approve.
   Expect Ines's open page to navigate to the dashboard within about 5s, and an email in MailDev.
4. `GET /api/access-requests/<uid>` as `ines` shows `grant.endsAt`. After the end time plus `sweep_interval`, reloading the dashboard as `ines` gives the request card again, and the request shows *Expired*.
5. Repeat, but grant `ines` *Edit* directly via *Permissions* during the window.
   Expect that *Edit* is kept after expiry (FR-034).

### 2. Four-eyes and concurrency (US1 AS7, edge cases)

- Give `ines` Admin on a separate folder and make her the only Admin there. When she requests access to a dashboard in it, expect the approvers to be the org admins, not Ines. `POST …/decisions` as `ines` returns `403 notEligible`.
- Fire two approve calls for the same pending request at once (e.g. `xargs -P2 curl`). Expect exactly one `200` and one `409 "Request already approved"`. Expect a single decision row.

### 3. Policies (US2)

- On `Payments`, set a policy with approvers = team `payments-owners` (2 members), 2 approvals and max 4h.
- As `ines`, request access to the `Prod` dashboard with 5h. Expect `400 durationTooLong`.
- With 2h: after one approval, the request is still *Pending*. After the second member approves, it is *Approved*. A deny at any point → *Denied*.
- As `kemal` (no Admin on `Payments`), `GET /api/access-requests/policies/folder/<payments-uid>` returns `403`.

### 4. Role elevation (US3)

- As `kemal`, use dashboard **⋯ → Request elevation → Editor, 1h**. With no folder policy, expect the home to be folder `Prod` (the built-in default allows elevation there; research R-08). Elevation to *Editor* counts only from approvers whose basic role is at least Editor.
- Approving as `jonas` (a Viewer with folder Admin) returns `403 notEligible`, and Jonas is not listed as an approver.
- Approve as the org admin. `kemal`'s basic role becomes *Editor*, effective on the next request. After expiry it is *Viewer* again. If an admin set it to *Admin* during the window, it stays *Admin*.
- As org admin, set `roleElevationEnabled=false` via `PUT /api/access-requests/settings`. Expect the elevation menu item to disappear and API creation to return `403 elevationDisabled`.

### 5. On-call auto-approval (US4)

- Run a stub HTTPS endpoint that returns `{"oncall":["ines@example.com"]}`. Allowlist it with `oncall_egress_allowlist = 127.0.0.1/32` for the local stub. Configure a `custom` source with path `$.oncall[*]`.
- **Test source** shows status 200, `pathMatched: true` and the emails.
- With `ines` having a verified email, a request is *Approved* within 10s, with timeline actor "On-call schedule" and channel `oncall`.
- Remove `ines` from the stub and wait past `oncall_cache_ttl`. The next request stays *Pending*.
- Without the allowlist entry, **Test source** returns `destination not allowed` and no body. Try `https://169.254.169.254/` too: same result.

### 6. Slack (US5)

- Use a Slack contact point with a bot token and `signingSecret`, and attach it to the `Payments` policy. Creating a request posts one message with Approve and Deny buttons.
- Sign a `block_actions` payload with the secret (see [contracts/slack.md](./contracts/slack.md)) and POST it to `/api/access-requests/slack/interactions`. Expect the request to be approved, the decision channel to be `slack`, and the message to be updated.
- The same body with a bad signature, a timestamp older than 5 minutes, or replayed gets an ephemeral refusal. No decision is recorded, and `grafana_access_requests_slack_interactions_total{outcome=…}` increments.
- A contact point with no `signingSecret` produces a message with only **Open in Grafana**.
- A justification of `<!channel> <https://evil|click>` shows literally in Slack, email and the UI.

### 7. Team membership, extension, revoke (US6, US7)

- Request *Member* of `sre-platform`, approve as team admin, and check membership. With a 20-minute grant, a reminder email arrives at T−15m. Extend and approve, and `endsAt` moves (same grant UID).
- Revoke as approver. Membership is removed immediately, and the request shows *Revoked*.

### 8. Cross-org (US8)

- Create org B with a dashboard. As `ines` (org A only), open `/d/<uid>?orgId=<B>`. Expect the request page for org B.
- Approve as an org B admin. `ines` is in org B with role `None` and can read the dashboard. After expiry the membership is removed.
- With `allow_cross_org_requests = false`, the same link shows today's not-found page.

### 9. Resilience (FR-035, FR-036)

- Create a 15m grant, stop the server past `endsAt` and start it again. Expect the grant to be reverted at startup.
- With an active grant, set `accessRequests = false` and restart. Expect the grant to still be reverted on schedule.

## Observability checks

- `curl localhost:3000/metrics | grep grafana_access_requests_` lists the five metrics from [contracts/rbac-config-observability.md](./contracts/rbac-config-observability.md), and none has user, org or resource labels.
- The server log has `logger=accessrequests.audit` entries for every create, decide, refused attempt, apply, revert, revoke, cancel and policy change.
