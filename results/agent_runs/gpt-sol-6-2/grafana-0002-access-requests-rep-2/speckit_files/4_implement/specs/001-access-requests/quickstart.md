# Access Requests Validation

Run this guide against the implemented feature. Use an isolated Grafana database and test accounts, with SMTP capture and a test Slack workspace when validating external delivery.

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

## Post-rollout measurements

| Criterion | Comparison windows | Population and counting method | Owner |
| --- | --- | --- | --- |
| SC-002 | Compare the 90 UTC days starting on the actual GA date with the immediately preceding 90 UTC days. | Count unique help tickets in the same access-request category across the same support queues and customer cohort. Use the same classification rules in both windows and compare the percent change in counts. Target a 50% reduction. | Support Operations maintains the category and produces the counts. The Access Requests product owner reviews the comparison after the window closes. |
| SC-003 | Take the baseline immediately before each design partner first enables the feature and compare it with a snapshot at the close of September 30, 2027 UTC. | Use the same participating organizations in both snapshots. Count distinct human user–organization pairs with independently assigned, standing organization Admin access. Exclude temporary elevation grants and server administrator status. Compare the pooled counts and retain per-partner results. Target a 30% reduction. | The design partner's Grafana administrator supplies the snapshots. The Access Requests product owner aggregates and reviews the results. |

## Verification in the implementation environment

The OSS backend built and started with a SQLite database and a `/grafana` app subpath. The Playwright API scenarios passed for distinct approvals and duplicate votes, dashboard-originated elevation through a human approval, revocation with intake disabled, same-value independent access, inherited policy overrides, and permanent team grants. The same-value check confirmed that revocation kept the independently assigned dashboard permission and the organization membership required to use it. The lifecycle integration test also exercised expiry, durable retry and immediate reminders for a short grant.

The request form and policy editor Jest suites passed. They exercised the server-selected home and duration, safe rendering, unavailable fallback, and revision handling for an inherited policy. The TypeScript check and Rspack development build passed.

Run the opt-in Playwright project against a dedicated Grafana instance with intake configured and test accounts enabled.

```sh
GRAFANA_URL=http://localhost:3000/grafana GRAFANA_ACCESS_REQUESTS_E2E=1   pnpm e2e:playwright --project=access-requests --reporter=list
```

The browser reopening check requires Chromium's native libraries. The PostgreSQL and MySQL containers had not reached readiness in this environment. Live verification of managed data-source enforcement, Slack actions, SMTP and approved on-call sources requires configured integrations. Keep SC-001 and SC-004 open pending verified on-call and participant sessions. The SQLite lifecycle and live API cases provide partial evidence for SC-005.
