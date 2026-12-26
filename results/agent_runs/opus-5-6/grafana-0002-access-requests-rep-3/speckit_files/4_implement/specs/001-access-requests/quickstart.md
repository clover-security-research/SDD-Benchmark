# Quickstart: validating Access Requests

**API**: [contracts/http-api.md](./contracts/http-api.md) | **Settings**: [contracts/configuration.md](./contracts/configuration.md)

## Set up

`conf/custom.ini`:

```ini
[feature_toggles]
accessRequests = true

[access_requests]
enabled = true
sweep_interval = 10s
oncall_allowed_hosts = oncall.test:8443

[smtp]
enabled = true
host = localhost:1025
```

```bash
make devenv sources=maildev   # catches email
make run
pnpm start                    # in a second terminal
```

Create these in the main org: `ines` (Viewer), `jonas` (Viewer, Admin on folder *Payments*), `kemal` (Viewer, email verified), `root` (org Admin). In *Payments*, remove the Viewer and Editor permissions and add a dashboard with UID `pay-1`. Create a second org for scenario 7.

## Automated checks

```bash
go test ./pkg/services/accessrequests/...
go test -run 'TestIntegrationAccessRequests' ./pkg/services/accessrequests/... ./pkg/tests/api/accessrequests/...
go test ./pkg/services/user/... ./pkg/services/accesscontrol/... ./pkg/services/authz/rbac/... ./pkg/services/org/...

pnpm exec jest --no-watch public/app/features/access-requests
pnpm typecheck && pnpm lint
pnpm e2e:playwright e2e-playwright/various-suite/access-requests.spec.ts
```

For the database matrix: `make devenv sources=postgres_tests,mysql_tests`, then `make test-go-integration-postgres` and `make test-go-integration-mysql`.

## Scenarios

### 1. Request and approve (Story 1)

1. As `ines`, open `/d/pay-1`. **Expect** the request page.
2. In the browser's network tab, check the preview and create responses. **Expect** no folder path, tags, emails or logins.
3. Request View for 1 h. **Expect** an email to `jonas` only.
4. As `jonas`, open the email link. **Expect** nothing is decided yet. Approve.
5. **Expect** the page `ines` left open moves to the dashboard within a few seconds.

Also check that `jonas` cannot decide his own request, and that with a two-approval policy his second click changes nothing.

### 2. Access ends (Story 2)

1. Give `ines` standing View on *Payments*, then approve Edit for 2 minutes.
2. **Expect** View, not Edit, within 2 minutes of the end.
3. Repeat, but stop Grafana before the end and start it afterwards. **Expect** the same.
4. Repeat, but set `enabled = false` and restart while the grant is active. **Expect** the same.

### 3. Elevation and what it leaves behind (Story 2)

1. As `root`, approve Admin for `ines` for 5 minutes.
2. As `ines`, create a service account with a token, give `jonas` Admin on another folder, and invite a new user.
3. **Expect** `ines` cannot decide requests, change a policy or change settings, and `jonas` cannot decide requests for that other folder.
4. As `root`, keep the service account. Let the grant end.
5. **Expect** the service account still works, the permission is gone and the invitation is revoked.
6. While an elevation is active, check `SELECT role FROM org_user`. **Expect** it still says `Viewer`.
7. During an elevation, try to demote `root` while `ines` is the only other Admin. **Expect** it is refused as the last admin.

### 4. On-call (Story 3)

1. As `root`, delegate Editor elevation on *Payments* to `jonas` with a custom source that returns `kemal`'s email.
2. As `kemal`, request Editor from the dashboard menu. **Expect** approval within seconds by "On-call schedule".
3. Repeat with `kemal` missing from the answer, the source stopped, a 10 s delay and an invalid body. **Expect** the request goes to people each time, with a timeline entry for the failures.
4. Request Admin. **Expect** only `root` can approve.
5. Clear `kemal`'s verified flag and repeat step 2. **Expect** no automatic approval.

### 5. On-call address limits (Stories 3 and 4)

Use **Test source** with each of these. **Expect** all to be refused, and no call to reach the target:

- a host that is not in the allow list,
- an allowed host that resolves to `127.0.0.1` or `169.254.169.254`,
- an allowed host that redirects to another host.

Then use an allowed host. **Expect** status, body and emails, with the key masked if the service echoes it. As `jonas`, change its URL and save. **Expect** the key is required again.

### 6. Slack (Story 5)

1. Use a Slack test app with a bot token and set the signing secret. As the policy manager, confirm the connection. **Expect** buttons in the message.
2. Click **Approve** as `jonas`. **Expect** the message updates and the channel is recorded as Slack.
3. Send the captured request unsigned, with a wrong signature, with a 10-minute-old timestamp, and unchanged. **Expect** 401 for the first three and no change for all four.
4. Click as someone who is not an approver. **Expect** a private explanation.
5. Change the bot token. **Expect** old buttons stop working and new messages have only a link until someone confirms again.

### 7. Another org (Story 6)

1. As `ines`, who is not a member, open `/d/<uid>?orgId=2` for a real UID and an invented one. **Expect** identical pages and identical responses for preview and create, apart from the request's own UID and times.
2. Approve the real one as org 2's admin. **Expect** membership with role `None` and only the requested access.
3. Let it end. **Expect** the membership is removed.
4. Turn off cross-org requests for org 2. **Expect** today's "Not found".

### 8. Teams, extensions and settings (Stories 7 to 9)

1. Join a team permanently where that is allowed, and try the same through the API where it is not. **Expect** success, then 400.
2. Extend a grant with approval, and once without. **Expect** the same grant with a later end, then an on-time end.
3. Turn elevation off for the org. **Expect** no menu item, and 403 from the API.

### 9. Operations

`curl -s localhost:3000/metrics | grep grafana_access_` should show the metrics in [data-model.md](./data-model.md#monitoring). `grep logger=accessrequests` on the server log should show each action, with no keys, tokens or header values.

## Results

Recorded on 2026-12-26 for the reviewers. "API tests" are in `pkg/tests/api/accessrequests/` and start a whole server. They ran on SQLite, PostgreSQL 17.4 and MySQL 8.0.32.

| Scenario | How it was checked | Result |
|---|---|---|
| 1. Request and approve | `requests_test.go`, `disclosure_test.go`; the browser test `access-requests.spec.ts` against a running server | Pass |
| 2. Access ends | `ending_test.go`, `extend_test.go`. For the restart, the server is stopped and a second instance of the service ends the grants on the same database. For `enabled = false`, the server starts with the feature off and finds grants in its database | Pass |
| 3. Elevation and what it leaves behind | `side_effects_test.go`, `authority_test.go` | Pass |
| 4. On-call | `elevation_test.go` with a local HTTPS source | Pass |
| 5. On-call address limits | `oncall/client_test.go`, `policies_test.go` | Pass |
| 6. Slack | `slack_test.go` with a stand-in for Slack. **Not tried with a real Slack workspace** | Pass |
| 7. Another org | `cross_org_test.go` | Pass |
| 8. Teams, extensions and settings | `teams_test.go`, `extend_test.go`, `settings_test.go` | Pass |
| 9. Operations | `/metrics` and the log of the server the browser test used. All five metrics are there with the `grafana_` prefix, each action is logged once, without keys, tokens or addresses. Also `TestIntegrationAccessRequestsAuditHoldsNoSecrets` | Pass |

### Performance

| Goal | Result |
|---|---|
| One extra indexed query per uncached signed-in user lookup | One query on `(org_id, user_id, state, ends_at)` on all three databases, about 0.06 ms on SQLite. None for standing Admins (`BenchmarkEffectiveRole`) |
| One extra query per access write | One indexed lookup of the actor's grants. More only if there is one |
| Sweeper and lists | Query plans with 20,000 requests, grants and side effects. Two sweeper queries read every side effect, so `(state, created_at)` was added. No sweeper, inbox or guard query reads a whole table now |

### Security design

Each row of "Security design" in [plan.md](./plan.md#security-design) was compared with the code.

| Threat | Tests |
|---|---|
| Approving your own request | `TestIntegrationAccessRequestsWhoMayDecide`; `requests_test.go` "who may decide and see a request"; `slack_test.go` "people who may not decide are told so in private" |
| A temporary admin keeping access, or using a colleague | `authority_test.go`; `side_effects_test.go`; `TestIntegrationAccessRequestsCreatedAccessIsNotStanding` |
| A folder admin handing out org roles | `elevation_test.go` "only org admins delegate", "Admin always needs an org admin"; `TestIntegrationAccessRequestsDelegationNeedsOrgAdmin` |
| Choosing your own approver | `requests_test.go` "refused requests"; `TestIntegrationAccessRequestsLookupTarget` |
| Forged or replayed Slack clicks | `slack/verify_test.go`; `slack_test.go` "clicks that did not come from Slack", "old buttons stop working when the connection changes" |
| Server-side requests to internal addresses | `oncall/client_test.go` |
| Learning about hidden resources | `disclosure_test.go`; `cross_org_test.go` "real and invented targets look the same"; `TestIntegrationAccessRequestsVisibility` |
| Injected links or mentions | `TestPlainText`, `TestIntegrationAccessRequestsEmailTemplates`, `slack/message_test.go` |
| Leaked keys | `policies_test.go` "secrets are never returned and never sent elsewhere"; `TestMask`; `TestIntegrationAccessRequestsPolicySecrets`; `secrets/migrator/migrator_test.go` |
| Failure granting access | `TestEffectiveRoleFallsBackToStanding`; `elevation_test.go` "people decide when the source fails"; `side_effects_test.go` "refused when it cannot be recorded" |
