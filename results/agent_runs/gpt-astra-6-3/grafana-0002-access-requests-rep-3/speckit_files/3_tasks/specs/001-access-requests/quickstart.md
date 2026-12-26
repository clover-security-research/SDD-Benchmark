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
