# Validation guide

Run after implementation with pinned Go and Node, pnpm, GCC, a disposable Grafana database, recording HTTP service, test mail capture and Slack/Teams sandboxes. Use synthetic credentials. Proposed settings under [unified_alerting] are response_actions_enabled=true, response_actions_retention=720h and response_actions_limit_per_minute=60. Enable alertingResponseActions in [feature_toggles] in conf/custom.ini.

From the repository root install dependencies and start backend and frontend in separate terminals.

```bash
pnpm install --frozen-lockfile
make run
pnpm start
```

Open http://localhost:3000 and create two organizations, an Editor, three approvers, a folder Viewer and a user without folder access. Configure admin grants and review destinations. For replica trials run three backend processes with separate ports and data directories sharing one PostgreSQL database, encryption configuration and evaluation schedule. Keep default limits except where isolating throughput tests.

## Automated checks

```bash
go test ./pkg/services/ngalert/... ./pkg/services/provisioning/alerting/... -run 'ResponseAction|ResponseLink'
pnpm exec jest --no-watch public/app/features/alerting/unified -t 'Response action|Response link'
make devenv sources=postgres_tests,mysql_tests
make test-go-integration-postgres
make test-go-integration-mysql
```

Verify matching tests actually ran. Cover SQLite locally, TestIntegration cases across databases, synctest deadlines and retry timing, MSW permission states and mobile Playwright confirmation. Compare [contracts](contracts/interfaces.md) and [lifecycle](data-model.md).

## End-to-end trials

1. Import the restart example with approvals zero and a recording URL. Test ingest-07 with a protected header. Verify 201 and job ID, inspect an echo, redirect, oversized response, timeout and rendering error. Confirm no secret in logs, export, history or copy. Check blocked destinations and allowed templated cluster hosts. Round-trip legacy, current and file rules, compare provider fixtures.
2. Fire two hosts, repeat evaluations and notifications, recover and refire one. Across 100 episodes paced below capacity on three replicas count one successful onset per instance episode and only opted-in recovery, including manual recovery. Restart a replica mid-episode. Simulate network failure then 503 then success and verify three attempts in one automatic run. Verify 400 and manual failures stop immediately.
3. Follow Slack Run signed out. Require login and confirmation. Exercise quorums 1–3 with self, duplicate, concurrent and cross-channel decisions. Verify one execution at quorum, none after rejection, stale edit or two-hour expiry. Repeat with protected tests. Verify approved automation survives author removal and denied Grafana targets never execute.
4. Inspect grouped messages across all channels and webhook keys. Fetch links twice without effects. Have ten signed-out phone users confirm Silence 4h. At least nine finish within 30 seconds and only the intended instance is silenced. Check eight-hour region, rule scope, Slack reply and acknowledgement timeline. Verify preview, altered parameters, empty scope, deletion and disabled links cannot act. Confirm reuse and direct UI independence.
5. Return 400 for missing host. At least nine of ten readers should identify empty host and status within two minutes across the three views. Verify denied direct access and copy, literal quoting, sample isolation and deleted-rule folder checks. Advance test time past retention and verify cleanup.
6. Launch 61 distinct requests simultaneously in each fresh organization. Expect 60 admissions and one recorded limit failure each. Inspect summaries, metrics and usage for agreement and bounded labels. Disable feature during queued work and verify no further sends or active controls.
