# Access Requests Validation

Run this guide against the implemented feature. Test names and the feature toggle below are proposed by this plan. Use an isolated Grafana database and test accounts, with SMTP capture and a test Slack workspace when validating external delivery.

## Setup

1. From the repository root, run `pnpm install --frozen-lockfile`. Start the backend with `make run` and the frontend asset server with `pnpm start` in separate terminals.
2. Confirm the access request action is absent with default self-managed settings. Enable the implemented instance setting and `accessRequests` feature toggle in local configuration, then restart Grafana. In the owning org enable intake and role elevation.
3. Create a parent and child folder, dashboards in the child and at root, a team, and a data source with a tested permission provider. Create a requester with no membership in the owning org, a requester with role None, a folder admin, a team admin and two distinct org approvers. Use separate browser sessions.
4. Configure an org default, a parent folder override, a Slack contact point, SMTP and a permitted test schedule. Use two-vote and one-vote policies as specified below. Keep the default instance expiry interval for timing acceptance.

## Checks

| Scenario | Run and expected outcome |
| --- | --- |
| Restricted link and cross-org | Open a dashboard's explicit org link in the nonmember session. Submit from the card using the default duration. Confirm limited disclosure, correct home and route. Approve as folder admin. The open request page switches org and opens the dashboard. The user has role None and only the expected resource access. Repeat with cross-org disabled and check generic unavailable. |
| Policy and disclosure | Submit against the child, root dashboard and a child override. Verify parent inheritance, org fallback and override on subsequent submissions. Lower the eligible count and verify org-admin fallback or a pending routing problem. Compare an ordinary reader's preview with a nonreader's and try invalid, ambiguous and deleted targets. Reject unauthorized policy writes and source tests. |
| Two votes and denial | Approve through a signed-in email link, then through a second actor's verified Slack action. Verify no grant after the first vote, one grant after the second and both timeline entries. Replay and race votes, attempt self-voting and deny a fresh pending request. Verify no grant for the denial and requester updates in app and email. Check link fallback when authenticated Slack actions are unavailable. |
| Elevation | Submit on-call and off-call requests from the same dashboard. For the verified responder under a one-vote policy, measure less than one minute to usable role and verify attribution. Repeat with two votes, a failed lookup and elevation disabled. Test each configured provider, sanitized failures and rejected destinations. |
| Team and data source | Request Member on a temporary-only team, then enable permanent membership and exercise revoke. Exercise Query, Edit and Admin on a managed data source and verify the ordinary authorization checks. In an OSS stub configuration verify unavailable. |
| Extension and cleanup | Verify a reminder 15 minutes before expiry or immediately for a shorter grant. Approve an extension and confirm the same grant end moves forward. Try approval after expiry and check cancellation. With overlapping independently assigned access, revoke one grant and let another expire. Verify only feature contributions are removed, within one check interval for expiry. Repeat with intake disabled. |
| Retry and maintenance | Inject a transient apply, revert or notification failure in a test deployment. Verify pending status until resolution, durable recovery after restart, no duplicate grant and correct independent access. Inspect bounded metrics and sanitized logs, and Enterprise audit where available. |
| Usability | Give participants a restricted link and measure first-attempt submissions without admin help. Acceptance target is at least 90%. |

## Automated validation

After implementation adds the planned tests, run `go test ./pkg/services/accessrequests/...`, `pnpm exec jest --no-watch public/app/features/access-requests`, and the feature's Playwright scenarios through `pnpm e2e:playwright`. Run SQL matrix integration tests using the repository's backend testing setup. Exercise all assignment adapters with same-value independent writes, overlapping grants, concurrent decisions, stale extensions and retries. See the [HTTP contract](contracts/http.md), [experience contract](contracts/experience.md) and [data model](data-model.md) for expected responses and state transitions.
