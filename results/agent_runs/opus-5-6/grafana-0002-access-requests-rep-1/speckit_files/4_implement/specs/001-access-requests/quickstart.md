# Quickstart: validating Access Requests

Runnable checks that the feature works end to end. Endpoint details are in [contracts/rest-api.md](./contracts/rest-api.md), tables in [data-model.md](./data-model.md).

## Setup

In `conf/custom.ini`:

```ini
[feature_toggles]
accessRequests = true

[access_requests]
enabled = true
sweep_interval = 10s

[smtp]
enabled = true
host = localhost:1025
```

```bash
make devenv sources=maildev   # optional: view email on the maildev web UI
make run                      # http://localhost:3000
pnpm start                    # second terminal
```

Create (admin/admin):

- Users `ines` (Viewer), `jonas` (Viewer), `kemal` (Viewer), `fay` (Viewer), each with an email address
- Folder *Payments*, with the default Viewer and Editor permissions removed and `fay` as folder Admin
- Subfolder *Checkout* holding dashboard *Errors* (`DASH`)

```bash
G=http://localhost:3000/api
req() { curl -s -u "$1" -H 'Content-Type: application/json' "${@:2}"; }
req ines:pw $G/access-requests -d '{"kind":"resource","target":{"kind":"dashboard","uid":"'$DASH'"},"level":"View","duration":300,"justification":"Checking errors"}'
```

## Scenarios

### 1. Ask, approve, end (Story 1)

1. As `ines`, open `/d/$DASH`. **Expect** the request page, showing only "Dashboard" and the UID.
2. Open `/d/does-not-exist`. **Expect** the same page apart from the UID. The two `GET /target` responses differ only in `uid`.
3. Submit for View, 5 minutes. As `fay`, approve from the inbox. **Expect** the dashboard to open in `ines`'s tab within about 3 seconds.
4. After 5 minutes and one sweep, reload as `ines`. **Expect** the request page, and the request showing *Expired*.
5. Repeat and revoke as `fay`. **Expect** the very next request from `ines` to fail.

### 2. Own requests (Story 1)

As `fay`, request Edit on a dashboard outside *Payments*, then on one inside it after adding them as sole approver. **Expect** `403 accessrequests.own-request` on self-approval, and the org admin notified instead.

### 3. Two approvals and inheritance (Story 2)

Set *Payments* to two approvals by `jonas` and `fay`. Request `DASH`. **Expect** pending after one approval, approved after the second; a denial at any point is final.

### 4. Elevation (Story 3)

1. Give `kemal` View on `DASH`. Request Editor from its menu. **Expect** only org admins asked.
2. As org admin, delegate elevation on *Payments*. Repeat. **Expect** the folder's approvers asked.
3. As `fay`, change the approvers. **Expect** delegation suspended and the next request sent to org admins.
4. During an active elevation, set `kemal`'s role to None as org admin. **Expect** role None after the window.

### 5. Access created under a grant (FR-027)

Give `kemal` temporary org Admin. As `kemal`: make `ines` an Editor, add `ines` to a team, invite a new user, create a service account with a token, and create a folder. **Expect** a notice on each screen, and after the grant ends: every one of those gone, the invitation link refused, and the token returning `401`. The folder remains without `kemal` as Admin.

Also check that `kemal` can't decide requests or edit policies while elevated, and that the last standing admin can't be demoted.

### 6. On call (Story 4)

```bash
python3 -c 'import http.server as h
class H(h.BaseHTTPRequestHandler):
  def do_GET(s): s.send_response(200); s.end_headers(); s.wfile.write(b"{\"emails\":[\"kemal@example.com\"]}")
h.HTTPServer(("0.0.0.0",8099),H).serve_forever()'
```

1. Enter `http://<LAN address>:8099/` as a custom source. **Expect** `destination-not-allowed` and no hit on the server.
2. Add it to `oncall_allowed_destinations`, restart, save. As `kemal`, whose email was set by an admin, submit. **Expect** approval by "On-call schedule" within 10 seconds.
3. Stop the server, wait out the reuse time, submit again. **Expect** pending, approvers notified within about 5 seconds.
4. Verify `ines`'s email, then turn email verification off and change it to one the source returns. **Expect** no automatic approval, even though `email_verified` is still true.
5. List and try `http://127.0.0.1:8099/`. **Expect** refusal even though it is listed.

### 7. Slack (Story 5)

Needs a Slack test app with a bot token (`chat:write`, `users:read`, `users:read.email`), its signing secret on the contact point, and a public URL for Grafana set as the Interactivity URL.

1. Submit a request. **Expect** one message with buttons. Approve. **Expect** the message to update and the decision recorded with channel "Slack".
2. Send the endpoint an unsigned, a wrongly signed and an old request. **Expect** `401` each time and no state change. These cases are automated in `pkg/services/accessrequests/slack`.
3. Remove the signing secret. **Expect** the next message to have a link only, and older buttons to refuse.

### 8. Extend, teams, cross-org (Stories 6 to 8)

- Request 16 minutes. **Expect** a reminder after about a minute. Extend and approve. **Expect** one grant with a later end and no gap.
- Request membership of a team that doesn't allow permanent. **Expect** `permanent` refused through the API. Add the user separately during the window. **Expect** them to stay a member.
- As a non-member, open `/d/<uid>?orgId=2` and submit. **Expect** membership with role None on approval, removed at the end. Set `allow_cross_org = false`. **Expect** today's 404.

### 9. Restart and switch-off

Approve a 5-minute grant, stop Grafana, and start it after 6 minutes with `accessRequests = false`. **Expect** the grant ended at startup.

### 10. Two servers

Run two servers on one PostgreSQL database behind different ports. With a user active on both, approve and revoke on one. **Expect** the next request on the other to reflect it each time.

## Automated checks

```bash
go test ./pkg/services/accessrequests/... ./pkg/services/accesscontrol/... ./pkg/services/authz/rbac/...
go test ./pkg/services/org/... ./pkg/services/team/... ./pkg/services/user/... ./pkg/services/sqlstore/migrations/...
make devenv sources=postgres_tests,mysql_tests && make test-go-integration-postgres test-go-integration-mysql
make lint-go

pnpm exec jest --no-watch public/app/features/access-requests
pnpm typecheck && pnpm lint
pnpm e2e:playwright e2e-playwright/various-suite/access-requests.spec.ts
```

With both switches off, the existing suites must pass unchanged (SC-010).

## Results of the last run

2026-12-25, on one server with SQLite unless noted. Emails and the pages were checked by the automated tests; the scenarios used the API, and scenario 1 also a browser.

| Scenario | Result |
|---|---|
| 1. Ask, approve, end | Passed, through the API and in Chromium with `e2e-playwright/various-suite/access-requests.spec.ts` |
| 2. Own requests | Passed in the integration tests |
| 3. Two approvals and inheritance | Passed |
| 4. Elevation | Passed |
| 5. Access created under a grant | Passed |
| 6. On call | Passed with a custom source, including the refused destinations. PagerDuty, Opsgenie and Grafana IRM **not run** against the real services; tests use sample payloads |
| 7. Slack | **Not run** against Slack, which needs an app and a public address. An unsigned click is refused; tests use sample payloads |
| 8. Extend, teams, cross-org | Passed, except `allow_cross_org = false`, which was only covered by the middleware tests |
| 9. Restart and switch-off | Passed |
| 10. Two servers | Passed as an integration test on PostgreSQL and MySQL |

`TestMigratorLocking` on PostgreSQL and `TestLowerCaseMigration` on MySQL fail, and fail the same way without this feature.
