# Validate access requests

Run these scenarios against the implemented backend and frontend. Use a disposable instance with SQLite, the repository-pinned Go and Node toolchains, GCC and pnpm. Configure SMTP to deliver to a local mail catcher. Prepare a Slack test contact point, a fixture rota approved by the operator, two orgs, an org admin, two independent approvers and a verified requester. Create a private parent/child folder and dashboard, data source and team with known standing permissions. Confirm the requester initially lacks the requested actions.

From the repository root install frontend dependencies and start backend and frontend in separate terminals. Enable the proposed flag and use a short test expiry interval.

```bash
pnpm install --frozen-lockfile
GF_FEATURE_TOGGLES_ENABLE=accessRequests GF_ACCESS_REQUESTS_EXPIRY_INTERVAL=1s make run
pnpm start
```

Sign in at localhost:3000. Under Administration → Users and access → Access requests enable requests and set an org default. Add overrides beside a home's Permissions. Use separate browser sessions for each identity. The [HTTP contract](contracts/http.md) gives the equivalent programmatic entry points and the [data model](data-model.md) defines the expected transitions.

| Scenario | Actions and expected observations |
|---|---|
| Shared dashboard and cross-org | Open the restricted link as a Viewer. Request View and identify approvers and destination from the confirmation. Have an approver identify target, duration, level and reason from the same card and approve. Verify automatic opening and both requester notifications. Repeat from a nonmember in org B: denial creates no membership, approval creates None in the owning org with only the approved permission. Disable cross-org and verify preview and create are refused. |
| Policy and disclosure | Preview in the child folder, override its parent policy locally and preview again. Compare requester, authorized admin, and channel card fields. Only permitted readers see private inventory, contact details and connection/routing metadata. Submit with an unrelated home, ambiguous owner or deleted target and verify no grant. Disable org elevation and try both menu and API. |
| Two decisions | Select two approvals. Approve from verified Slack, repeat the click, and inspect one vote and pending access. Open a decision email and inspect unchanged state, then approve as the other eligible user. Verify activation once and an editable original Slack message updated with actor, duration and outcome. Repeat with denial as the second decision. Exercise webhook link-only mode, self-vote, removed delegate, insufficient reviewers, email failure and replayed callback. Inbox remains usable. |
| On-call elevation | Configure a folder policy requiring two approvals. Test the permitted source and verify redaction. Request two hours of org Editor from its dashboard as a confirmed on-duty Viewer. Verify the schedule timeline entry, Editor action and activation latency. Repeat off duty, on timeout and with an unverified identity: each stays pending. Run provider fixtures for IRM, PagerDuty, both Opsgenie regions and selected custom response fields. Change policy/source and verify cache isolation. |
| Team membership | Try Member under a bounded policy and one allowing permanent membership. Verify only the latter accepts permanent and produces no deadline. Confirm ordinary team access. Repeat with existing or externally managed membership and preserve it after revocation. |
| Expiry, reminder and extension | Use separate runs with short timed resource, team and org grants. Each receives its immediate reminder. Extend one under fresh approval and check the same grant's deadline moves once. Deny another extension and let it expire. Race a late approval with expiry. Record that the original access disappears within one worker interval and a former Viewer returns to Viewer. |
| Reconciliation | Overlap two grants, independently assign the same level while active, revoke each twice and verify standing access through normal API calls. Repeat with a changed standing role. Exercise data-source Query, Edit and Admin separately through real access checks. Disable requests, restart after a deadline and check overdue reversion. Inject a write failure and verify the UI never reports usable access before enforcement succeeds. |
| Operations | Inspect metrics and accessrequests logs after these runs. In Enterprise also inspect the audit log for policy edits, human and automated decisions, failed application and worker reversion with attributable IDs. Check records for credential leakage. |

Run focused suites after implementation, including SQL matrix tests for concurrent decisions and projection writers. Use controlled clocks to cover the full two-hour window and fifteen-minute reminder without sleeping.

```bash
go test ./pkg/services/accessrequests/...
pnpm exec jest --no-watch public/app/features/access-requests
make devenv sources=postgres_tests,mysql_tests
make test-go-integration-postgres
make test-go-integration-mysql
```

Exercise the journeys with the repository Playwright harness and use independent sessions or replicas to verify the first authorization check after grant/reversion. Check disabled-by-default behavior separately on a clean instance.

## Rollout measurements

For SC-002, freeze the partner-org cohort, support queues and access-help ticket classification at GA. Count distinct qualifying ticket IDs opened in the first quarter after GA, deduplicating merged tickets. Record the query, date boundaries and count alongside the baseline. The target is at most 392 tickets.

For SC-003, export standing org Admin assignments for the same partner orgs at rollout and at the end of Q3 2027. Count distinct (org, user) pairs, excluding temporary access-request contributions and retaining independently assigned standing Admins. Record both snapshots and compute 100 × (baseline − final) / baseline. The target is at least 30%. Report a zero baseline separately because the percentage is undefined.

## Repeatable verification

Point the Playwright access-requests project at two disposable Grafana instances sharing a database and running the same build. Set the operator toggle on both instances, configure a short expiry interval and use an admin test account. Set `GRAFANA_ADMIN_USER` and `GRAFANA_ADMIN_PASSWORD` if the account differs from the development defaults.

```bash
GRAFANA_URL=http://localhost:3107 GRAFANA_REQUESTER_URL=http://localhost:3108 \
  ACCESS_REQUESTS_ENABLED=1 pnpm exec playwright test --project access-requests --workers=1
GRAFANA_URL=http://localhost:3109 pnpm exec playwright test --project access-requests -g 'separate reviewer'
```

Use an instance with the default toggle for the second command. The dashboard journey records the time from submission to the requester's successful dashboard access as a Playwright attachment. The deterministic on-call acceptance fixture measures SC-001 separately. Run `go test -v ./pkg/services/accessrequests -run TestIntegrationScheduleToConfirmedAccess` for the median of five schedule-approved grants. Repeat that measurement against the partner’s configured rota during rollout. During partner evaluation, independently ask requesters who will receive their request and ask reviewers to identify the target, level, duration and reason from the card. Count correct responses for SC-004.

The SQL-backed request and active-grant gauges report the same database totals on each replica. Aggregate with `max` across replicas sharing a database, retaining kind and state labels. Sum per-process decision histogram buckets and source-error counter rates across those replicas.

The OSS acceptance run uses the configured audit logger interface with a recording sink for HTTP and background events. To verify an Enterprise deployment, enable its audit sink, submit and approve a request, revoke the grant, and match the event IDs in the sink to the accessrequests server log.
