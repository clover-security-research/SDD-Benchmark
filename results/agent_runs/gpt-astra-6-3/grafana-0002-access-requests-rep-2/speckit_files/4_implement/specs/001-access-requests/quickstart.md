# Validation after implementation

Use repository-pinned Go and Node, pnpm, GCC, SQLite, a test SMTP sink, sandbox Slack contact points and controlled schedule fixtures. From the repository root run:

```sh
pnpm install --frozen-lockfile
make gen-feature-toggles
make gen-go
make i18n-extract
go test ./pkg/services/accessrequests/... ./pkg/api -run AccessRequest
pnpm exec jest --no-watch public/app/features/accessRequests
make run
```

Run `pnpm start` separately. First verify intake is off at localhost:3000. Restart with these proposed conf/custom.ini settings and enable the test org in Administration.

```ini
[feature_toggles]
enable = accessRequests

[access_requests]
enabled = true
max_duration = 8h
expiry_check_interval = 60s
cross_org = true
schedule_freshness = 30s
```

Check operator maximum cannot exceed 24h. Configure approved fixture destinations, SMTP and Slack. Create two orgs, a None requester, a Viewer, two folder admins, a team admin, an org admin and an unrelated user. Create nested restricted folders, dashboard, team and data source with managed permission support. Use separate browser profiles and inspect [responses](contracts/access-requests.md) and [transitions](data-model.md).

1. Open a blocked dashboard signed out. Sign in, verify redaction in network responses, request four hours Edit and approve in inbox. Confirm automatic navigation and actual edit. Repeat across orgs with denial then approval. Verify only approval creates None membership. Disable cross-org and confirm preview and submit disappear. Try invalid home, moved target and unrelated detail access. Expect no disclosure or grant.
2. Require two approvals on parent. Approve via Slack then email as same reviewer. Expect one vote. Deny as second reviewer and verify timeline, Slack and both requester notices. Repeat with concurrent distinct approvals for one grant. Test self, removed reviewer, unverifiable callback, replay and late decisions. Zero invalid votes may count. Exercise bot and webhook fallback with SMTP unavailable.
3. Authorize dashboard elevation and request two hours Editor as on-duty Viewer. Measure to first successful Editor operation, under 60 seconds each run and median. Confirm oncall actor and restoration. Repeat off duty, stale, malformed and failed across all providers. Expect human review. Test disallowed redirects and secret redaction. Verify child override leaves sibling unchanged and org veto wins. Source tests create no requests.
4. Approve short timed membership, extend from immediate reminder, cross original deadline then revoke. Verify late approval cannot revive it. Repeat for each grant type with overlaps, independent identical assignments and changed roles. Check next access after removal and 100% cleanup within one interval under normal operation. Confirm permanent membership survives. Disable intake mid-grant, restart workers and simulate failed writes and removals. Verify retries, alerts, history and eventual cleanup.
5. Inspect bounded metrics, logs and Enterprise audit events for each transition. Run SQL concurrency cases with `make devenv sources=postgres_tests,mysql_tests`, `make test-go-integration-postgres` and `make test-go-integration-mysql`. Run proposed browser suite with `pnpm e2e:playwright access-requests.spec.ts`.

Before preview observe ten first-time users, requiring nine unaided submissions with correct reviewers and expiry. Track preview 13.2 (2027-02-10), Cloud (2027-03-15) and GA 13.4 (2027-05-12). Compare same-category tickets for first full quarter after GA against preceding quarter (50% reduction) and partner standing Admin counts at rollout versus end Q3 2027 (30% reduction).

## Rollout evidence

Product research owns SC-04. Recruit ten first-time requesters before preview, give each a restricted link and a stated access need, and record unaided completion, selected level and whether the participant correctly identifies expiry and reviewers. Count prompts as assisted attempts. Report the numerator and denominator without collecting reasons.

Support operations owns SC-02. Freeze ticket categories and organization cohort before GA, export the previous quarter's counts, and repeat for the first full quarter after GA. Partner security owns SC-03. Snapshot distinct standing partner Admin holders at rollout and at the end of Q3 2027 using the same organizations and excluding timed grants. Report absolute counts alongside percentage changes and flag zero baselines.

At preview, Cloud and GA checkpoints the release owner records test evidence, cleanup health and rollback readiness. Future outcome measurements remain separate from build acceptance.
