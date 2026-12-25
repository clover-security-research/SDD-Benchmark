# Validate access requests

Run these scenarios against the implemented backend and frontend. Use a disposable instance with SQLite, the repository-pinned Go and Node toolchains, GCC and pnpm. Configure SMTP to deliver to a local mail catcher. Prepare a Slack test contact point, a fixture rota approved by the operator, two orgs, an org admin, two independent approvers and a verified requester. Create a private parent/child folder and dashboard, data source and team with known standing permissions. Confirm the requester initially lacks the requested actions.

From the repository root install frontend dependencies and start backend and frontend in separate terminals. Enable the proposed flag and use a short test expiry interval.

```bash
pnpm install --frozen-lockfile
GF_FEATURE_TOGGLES_ENABLE=accessRequests GF_ACCESS_REQUESTS_EXPIRY_CHECK_INTERVAL=1s make run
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
