# Validation quickstart

Run after implementation from the repository root. Use the Go version in go.mod, Node from .nvmrc, pinned pnpm, GCC and an isolated development database. Configure test SMTP capture, a test Slack workspace and an operator-approved schedule fixture. Use separate browser profiles for a requester, two reviewers and an org admin.

```bash
pnpm install --frozen-lockfile
GF_FEATURE_TOGGLES_ENABLE=accessRequests GF_ACCESS_REQUESTS_ENABLED=true make run
# In a second terminal
pnpm start
```

Open http://localhost:3000 with the local admin account. Create a Payments folder with a restricted dashboard, child and sibling folders, a team and a test data source with a capable permission provider. Remove inherited viewer rights for the restricted fixture. Assign two independent folder admins. Create a second org with a nonmember requester. Use [the contract](contracts/access-requests.md) for request fields and [the model](data-model.md) for state assertions.

## Acceptance runs

1. **Blocked link.** Open the dashboard as a None user. Check restricted fields are absent from the network response. Submit Edit with a reason. Check inbox and email, approve and observe automatic opening. Repeat with denial, a foreign link and cross-org disabled. Only successful foreign approval creates None membership. Check normal authorized navigation, missing UID and duplicate UID across orgs.
2. **Review.** Set two approvals and include the requester in a reviewer team. Verify no self-invitation or self-vote. Approve in Slack then through email as the same person. Expect one vote. Have the second reviewer approve or deny in separate runs. Inspect Slack updates and requester notices. Repeat with webhook confirmation, unavailable identity, rejected invalid signature and offline mail. Inbox stays usable. Move the dashboard before approval and verify no grant.
3. **Incident.** Set a two-hour contextual Editor policy. Compare a verified scheduled Viewer against an unscheduled Viewer. Check organization-wide Editor only for the match, credited to On-call schedule. Simulate stale, ambiguous and unavailable responses and expect human review. Test each provider and inspect sanitized Test source results. Advance fake time and verify Viewer restoration.
4. **Lifecycle.** Request two-minute timed Member. Check immediate Extend and no permanent choice. Approve an extension twice and verify one addition. Repeat with denial, expiry and early revocation. Keep an independent permission and overlapping grant throughout. Check actual authorization on another replica. Exercise a longer grant with fake time at the 15-minute reminder. Disable intake and restart workers during removal. Verify retries, visible failures and eventual cleanup.
5. **Policy.** Override a two-reviewer parent with one on a child and compare sibling behavior. Test Query, Edit and Admin on the data source through actual authorized operations. Reject excessive durations, foreign receivers and disallowed destinations. Disable org elevation and confirm both UI and API reject new elevation. Verify audit events and metrics contain no secrets.

## Automated checks

```bash
go test ./pkg/services/accessrequests/...
go test ./pkg/api -run AccessRequest
make devenv sources=postgres_tests,mysql_tests
make test-go-integration-postgres
make test-go-integration-mysql
pnpm exec jest --no-watch public/app/features/accessRequests
pnpm e2e:playwright e2e-playwright/access-requests
```

Use TestIntegration-prefixed SQL matrix tests for simultaneous final votes, competing workers, independent writes and extension/expiry races. Run SQLite and synctest clock cases in the normal suite. Include fault injection between mutation and verification. Run frontend checks against enabled, disabled and older backends.

## Release evidence

Measure median submission-to-effective time for confirmed matches (<60 seconds), every normal expiry lag (≤ configured interval), independent rights preserved and zero self-votes. In ten blocked-link trials require at least nine unaided submissions with correct reviewer identification. Compare first full post-GA quarter help tickets with the equal preceding pre-GA period for ≥50% reduction. Compare aggregate partner standing org Admin counts immediately before adoption and September 30, 2027 for ≥30% reduction. Use support and partner reports for these longitudinal checks.

## Operations

The request and grant gauges are database snapshots. Use `max by (kind,state) (grafana_access_requests)` across replicas sharing a database. Alert when `max(grafana_access_requests_oldest_overdue_seconds) > 120` for two minutes at the default cleanup interval. Scale the threshold to twice the configured interval. Check cleanup logs and database availability before restarting workers. Provider failure counters are per process and can be summed by provider.

## Implementation evidence (2026-12-25)

- The OSS binary and production frontend built locally. TypeScript, feature Jest tests, migration registry, service and HTTP integration tests passed. The SQL runs used SQLite, PostgreSQL and MySQL. To repeat the focused matrix, set GRAFANA_TEST_DB to postgres or mysql and run `go test -count=1 -run TestIntegrationAccessRequest ./pkg/services/accessrequests ./pkg/api`.
- Two local Grafana processes shared an isolated SQLite database. A None user received 403 on a dashboard before approval, 200 after approval and 403 after revocation. The Playwright replica test uses GRAFANA_URL for decisions and GRAFANA_REPLICA_URL for reads. A separate disabled instance returned 404 on intake. Manual folder and data source read checks showed the same 403, 200, 403 sequence. Team membership appeared in the signed-in user's team list during the grant.
- SC-01 has a successful keyboard submission and automatic return in Chromium. Ten independent unaided trials remain outstanding. SC-04 has fixture-based schedule tests only. No live provider latency is claimed. SC-05 has boundary, overlap, self-vote and disabled cleanup checks. Production-load expiry lag and standing-edit fault injection remain unqualified.
- Temporary access is composed at authentication and embedded RBAC evaluation from current SQL records, without rewriting standing assignments. This differs from the planned provider journal. Remote authorization providers, ambiguous Slack delivery, live SMTP and schedule credentials, and Enterprise audit export have not been qualified. Do not treat these checks as release sign-off.
- SC-02 reporting compares the first complete post-GA quarter with the previous quarter. SC-03 requires an adoption baseline and a partner standing Admin count on 2027-09-30. Neither measurement can be inferred from development fixtures.

The enabled-server Playwright run passed seven scenarios, including keyboard submission from a blocked dashboard and cross-replica enforcement. The disabled-server scenario passed separately. Live Slack, SMTP and schedule integrations remain unverified.
