# Validation Guide

Run after implementing the plan. Use the Go and Node versions pinned by `go.mod` and `.nvmrc`, GCC for SQLite and pnpm for frontend dependencies.

```bash
pnpm install --frozen-lockfile
make run
pnpm start
```

Run the last two commands in separate terminals and open Grafana at http://localhost:3000. In local config enable the generated `accessRequests` toggle and instance admission setting documented by the implementation. Use the default expiry interval (60 seconds) and instance ceiling (8 hours). Create two orgs, nested folders containing dashboards, a data source and a team. Create independent requester, approver, org-admin and unrelated accounts. Use separate browser sessions and local email, Slack and schedule test fixtures.

| Scenario | Exercise and expected result |
|---|---|
| Restricted link and disclosure | Open an opted-in restricted dashboard as a signed-in requester, submit with the shown home, approve and observe the redirect after usable access. Send a mismatched home and expect rejection before solicitation. Open the record as an unrelated user and check ordinary unavailable. Confirm hidden resources, folder inventories, data source metadata and destination details remain private. |
| Owning org | Approve a cross-org data source Query request for a user absent from the org. Verify Query works and basic role is None. Revoke and verify the access contribution ends and None membership persists. Disable cross-org and retry the restricted link. |
| Approval channels | Exercise both thresholds, denial after a first approval, simultaneous approvals, replay, and requester exclusion. Verify email requires sign-in. Verify signed Slack decisions attribute the mapped actor, update the message and reject stale, mismatched and unidentified actions. Verify webhook fallback and delivery failure leave the Grafana request actionable. |
| Elevation | Register and test a schedule source. Verify an eligible on-call Viewer receives delegated Editor in under one minute and returns to Viewer on expiry. Repeat with off-call, ambiguous, failing and two-approval cases and observe human routing. Verify an unauthorized folder decision cannot grant an org role and diagnostics redact secrets. |
| Team and independent changes | Approve permanent Member and verify no reminder. Repeat with timed membership. Exercise overlapping approvals and an ordinary same-value membership, permission or role write during a grant. Revoke one contribution and verify all independent access survives. |
| Extension and cleanup | Approve a timed grant, use Extend from the reminder, and check fresh approval changes the existing end time. Let a second grant expire with a pending extension and verify the extension closes. Verify a short grant gets its reminder on activation and timed contributions end within one configured scan interval under normal operation. Restart a worker with pending apply or reversal work and verify recovery without duplicate grants. |
| Policy and telemetry | Check nearest folder inheritance and direct override, default and ceiling enforcement, separate elevation gating, and continued expiry after intake is disabled. Inspect lifecycle history, Enterprise audit where available, and metrics for bounded labels and no credentials. Remove a target before apply and verify unfulfillable status. |

After implementation, run the focused suites from the repo root.

```bash
go test ./pkg/services/accessrequests/...
pnpm exec jest --no-watch public/app/features/access-requests
```

Run the backend integration suite against SQLite, PostgreSQL and MySQL using the repository SQL test setup. Exercise available SQL and IAM permission/membership storage modes. Run the new Playwright workflow with `pnpm e2e:playwright` and its spec path. Review the [interface contract](contracts/http-and-ui.md) and [data model](data-model.md) for expected projections and transitions.

## Rollout measurements

- For SC-002, record the count of access-seeking support tickets in Q1 2027, the last full quarter before the planned May 12 GA. Compare it with Q3 2027, the first full quarter after GA, using the same support queues, ticket criteria and deduplication rules. The target is a 50% reduction. Recompute the windows if GA moves.
- For SC-003, capture a dated pre-enablement count of standing org Admin assignments for each design partner. Count distinct org and user pairs with a standing assignment, excluding temporary elevation. Repeat for the same org cohort at the end of Q3 2027 and compare the total with the baseline. The target is a 30% reduction.
