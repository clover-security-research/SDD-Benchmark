# Validation after implementation

Use a disposable Grafana checkout with the [planned toolchain](plan.md), GCC, Docker, test SMTP, sandbox Slack and Teams channels and a recording HTTP destination with configurable status, delay and echo. Install the coordinated receiver and Terraform provider versions. Use synthetic credentials and disposable targets because tests perform real operations.

From the root run the following. Start backend and frontend in separate terminals.

```bash
pnpm install --frozen-lockfile
GF_FEATURE_TOGGLES_ENABLE=alertingResponseActions make run
pnpm start
```

Open http://localhost:3000, sign in as the development Admin and create two organizations, separate readable and restricted folders, an Editor, Viewer and three approvers including a team grant. Configure the sandbox contact points. Run focused checks after the planned packages exist.

```bash
go test ./pkg/services/ngalert/responseactions/... ./pkg/services/ngalert/state/... ./pkg/services/ngalert/notifier/...
pnpm exec jest --no-watch public/app/features/alerting/unified/response-actions
make devenv sources=postgres_tests,mysql_tests
make test-go-integration-postgres
make test-go-integration-mysql
```

Use Go synctest for deadlines and backoff. Run TestIntegration cases with three independent service instances sharing one database, a recording destination and controlled evaluation timestamps. Repeat in each supported evaluation mode.

1. **Restart (SC-001).** Create the [example binding](contracts/api.md) with a secure header and POST body containing the host input. Confirm a recent-instance test and verify job ID. Feed two hosts through 50 firing/Normal cycles each, repeating evaluations, replaying stale results, restarting one replica and resending notifications. Space starts below quota. Expect 100 firing jobs and 100 opted-in recovery jobs, none duplicated. Switch to manual and verify recovery alone. Round-trip through legacy, both resource versions, file and Terraform. Verify unchanged unattached rules.
2. **Failures.** Return 503 twice then success. Expect three ordered attempts in one automatic run. Try accepted 503, 400, timeout, disallowed redirect, absent host and an invalid matcher. Verify [retry limits](data-model.md), no unsafe dispatch and visible uncertainty. Exercise each Grafana operation after removing its author and verify organization identity.
3. **Rollback (SC-002).** For quorum 1, 2 and 3 request via logged-in Slack return flow, UI, test and evaluation including resolve. Race independent votes across Teams and UI. Verify no self-vote, exact repeat message and one start at quorum. Repeat with rejection first, two hours elapsed, revoked permission and edited attachment or action. Expect no start in closed cases.
4. **Phone (SC-003).** Inspect [each delivery format](contracts/notifications.md) with grouped hosts. Preview and open signed out. Verify zero writes. Confirm four hours on one instance and eight hours across a region. Check matching alerts, Slack reply and acknowledgement timeline. Alter parameters, disable buttons after opening and delete/recreate rule. Expect refusal. Verify unchanged offers after refiring. Time ten unaided responders, requiring nine successes within one minute.
5. **Evidence (SC-004–005).** Seed a missing input and a large echoed response. Compare all history surfaces, export and curl for consistent masking, 4 KiB cap and truncation. Check logs too. Require nine of ten reviewers to identify requester, instance and cause within two minutes. Verify zero secret leaks, unauthorized launches or invisible records across role, team, folder move, deletion, sample test and organization boundaries.
6. **Operations.** Submit 61 simultaneous eligible starts within a fresh minute. Expect 60 starts and one explained failure without affecting another org. Advance past retention and verify cleanup without duplicate firing. Toggle each global control independently and check disabled delivery, confirmation and execution. Inspect metrics, usage totals and one terminal summary per run against recorded outcomes.

## Implementation environment

The pinned grafana/alerting revision 56ba26dfa050 delegates rendering to receivers and has no responseLink or responseActions integration. Require a coordinated release exposing an org-bound offer builder, inert preview function, per-alert rendering in both Slack transports, Teams, HTML email and webhook, and Slack thread metadata. Require a Grafana Terraform provider release with revision-aware action CRUD, sensitive header preservation and nested response_actions rule blocks before 13.3 acceptance. Neither release was supplied.

## Local verification and release gates

The response action integration tests passed on SQLite, PostgreSQL and MySQL. The evaluation fixture exercises 100 instances with repeated observations from three simulated replicas sharing one database. It does not establish concurrent process behavior. The focused frontend suite passed 68 tests and seven snapshots before the recent-instance editor change.

Keep the toggle off for the planned March 24, 2027 Grafana 13.3 preview. Require the coordinated receiver and provider versions and the acceptance scenarios above before preview and again before the April 7 Cloud rollout. Upgrade every rule writer first. Drain pending work and check uncertain deliveries before rolling back. Only enable by default for Grafana 13.5 on June 16 after validation, including mobile responder and evidence review trials. These gates remain open.
