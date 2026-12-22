# Quickstart Validation

Run these checks after implementation in a disposable Grafana instance. Use the versions in go.mod and .nvmrc. Configure a local SMTP capture server, a Slack test contact point with message update capability, and deterministic test schedules. Prepare two orgs, a restricted dashboard in a child folder, a team, a data source, a requester and two distinct approvers. Create a role None member and an instance user outside the target org. Use separate browser sessions.

From the repo root, use `pnpm install --frozen-lockfile`, start `make run` and `pnpm start` in separate shells, and open http://localhost:3000. Enable the generated accessRequests feature toggle and set `[access_requests] enabled = true` in conf/custom.ini, then restart. Keep default expiry cadence and freshness for timing acceptance.


For verified Slack actions, configure the Slack app to send interactions to `/api/access-requests/slack/interactions`. Set `slack_installations_file` to an operator-managed JSON file readable by Grafana. Its top-level value is an array. Each entry contains `orgId`, `contactPointUid`, `appId`, `workspaceId`, `signingSecret`, and `actorIds` mapping Slack user IDs to Grafana user IDs. Use a contact point with a bot token and a channel for interactive messages and updates.

For a custom schedule, register a named HTTPS endpoint through `schedule_destinations` and select its name in the org policy. An explicitly configured private address must be a literal RFC 1918 or IPv6 unique-local address. Enter credentials through the policy form and check that the schedule test returns only provider, result status, and match count.

| Scenario | Action and expected outcome |
| --- | --- |
| Restricted entry and policy | Open the restricted links, preview and submit. Verify safe disclosure, owning org, explicit home and inherited parent rules. Override child policy and repeat. Try an ambiguous link, a mismatched home, role None, and cross-org on/off. Approved cross-org access creates role None membership and only the requested resource permission |
| Quorum and channels | Start a two-approval request and approve from verified Slack. The card and inbox show partial approval, with no access. Replay and attempt requester self-approval. A distinct eligible reviewer approves in Grafana via email. Check attribution and card updates. Repeat with denial as the second decision and verify no grant. Use a link-only Slack setup and verify authenticated review |
| Incident elevation | Submit temporary Editor as a verified on-call user. Verify usable access on the next authorization check and measure submission-to-access median below 60 seconds. Repeat with lookup outage, stale results, ambiguous identity and quorum two. Each falls back to human review. Run a policy test with credentials and verify redaction |
| Membership, duration and cleanup | Approve permanent Member under an explicit policy, then test a time-limited-only policy and both duration caps. Let a temporary grant expire at default cadence and verify removal within 60 seconds. Exercise early revoke, overlap and a same-value independent assignment, then check that remaining access still works |
| Extension and failures | Observe the reminder and Extend link, approve an extension, and check that the same grant has a later end. Try to approve a pending extension after expiry. Simulate a permission adapter failure and cleanup failure and check retries and state. Disable new requests with an active grant and confirm it still expires or can be revoked |
| Operational evidence | Check audit events, structured logs and finite metric labels. Verify role, team and resource changes across replicas immediately after successful reconciliation |

Run `go test ./pkg/services/accessrequests/...` and `pnpm exec jest --no-watch public/app/features/accessrequests`. Run the new workflow Playwright scenarios using `pnpm e2e:playwright` with their spec path. Run the SQL integration suite against SQLite, MySQL and PostgreSQL for transaction races and worker claims. See the [interface contract](contracts/interfaces.md) and [lifecycle rules](data-model.md) for expected state and error behavior.

## Local acceptance evidence

| Check | Observed result |
| --- | --- |
| Eligible on-call elevation (SC-001) | With a local HTTPS schedule and a verified email, 12 requests across separate orgs reached usable native Editor access without a human decision. Eight clients submitted concurrently. Elapsed time included queueing and the first successful native role check. Median was 4.05 seconds and maximum was 5.07 seconds. |
| Default-cadence expiry (SC-005) | With eight clients and 30 overlapping temporary org grants, the median observed lag after each deadline was 2.88 seconds and the maximum was 2.93 seconds. Native checks also confirmed dashboard, folder, and data source grants and cleanup, and removal of temporary org elevation without deleting role None membership. SQL integration cases cover overlapping contributions and independent same-value assignments. |
| Browser workflows | Three feature scenarios passed with an authenticated Playwright setup on a local production build. Coverage included unresolved and unsigned entry, role review and extension, revocation, permanent team membership, and cross-org restricted dashboard entry and return. |
| SQL and unit checks | SQLite, MySQL and PostgreSQL integration suites passed, including concurrent decisions and replica claims. Targeted Go API and middleware suites passed. All nine focused Jest tests passed. |
| Delivery and decisions | Integration tests used signed Slack action fixtures, a test Slack transport for updates to the original message, and captured notification output. Live workspace and SMTP delivery remain to be verified. |
| Native authorization | Local checks used Grafana's default native authorization configuration. Request-scoped Kubernetes permission writers and delegated single-org authorization still require acceptance coverage. New grants in these configurations fail closed. |

## Rollout acceptance

The spec schedules internal dogfood for 2026-12-15, design-partner preview for 2027-01-20, public preview in 13.2 for 2027-02-10, Cloud rollout from 2027-03-15, and GA in 13.4 for 2027-05-12. Local acceptance ran before these milestones. Preview participant counts, classified support ticket volumes, and participating org Admin inventories were unavailable.

- SC-004. During preview, count participants who start from a supported restricted resource link. Count first-attempt valid submissions without contacting an admin as successes. Divide successes by starts and compare with the 90% target.
- SC-002. Before GA, record a baseline using the access-seeking classification for the preceding quarter. Apply the same classification in the first quarter after GA and compare counts against the 50% reduction target.
- SC-003. Before rollout, snapshot standing org Admin assignment counts for participating design partners. Repeat for the same orgs at the end of Q3 2027 and compare against the 30% reduction target.
