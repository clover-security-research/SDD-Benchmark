# Implementation Plan: External secret backends and rotation for Actions

**Feature** `001-actions-external-secrets` · **Checkout** detached at `23836eb610` · **Date** 2026-12-25 · [Specification](spec.md)

## Summary

For Gitea 1.29, resolve declared job environment references when a trusted runner claims a job. Gitea decides which exact fields the attempt may request. Vault or AWS independently decides whether its workload identity may read the resource. Keep authentication, reads, freshness checks and lease cleanup behind the same instance egress policy. Enable the feature only after testing both the provider profile and the runner handoff.

## Technical Context

| Area | Implementation choice |
| --- | --- |
| Language and framework | Go 1.27 (toolchain 1.27.4), chi web/API routers, XORM, Go HTML templates. Use existing Actions YAML and Connect runner integration in `gitea.dev/actionslib`. |
| Dependencies | Standard Go HTTP client for the bounded Vault API surface. Use official AWS SDK for Go v2 service clients and SigV4, with explicit endpoints, credential sources and checked transport. Pin and tidy modules during implementation. |
| Storage | Gitea's supported SQL databases hold owner policy, encrypted connection material and lifecycle metadata. Resolved values stay in memory. Provider-side IAM policies and freshness evidence belong to the backend operator. |
| Testing | Go table tests for policy and parser, SQLite integration with deterministic provider doubles and a real runner protocol client, migration CI for supported databases, launch-provider pilot with backend audit enabled. |
| Target | Existing Gitea web service and compatible Gitea runners. Default off. Pilot on Vault and AWS before the 5 February 2027 freeze. |
| Performance and scale | One batch per claimed external job. Deduplicate identical authorized references within an attempt. Bound provider calls with deadlines, cancellation and the existing task-pick concurrency limit. Measure latency and operation counts on both pilot providers. The 60-second default limits reuse and gives no freshness guarantee by itself. |

## Constitution Check

Before research, `.specify/memory/constitution.md` contains only template placeholders and establishes no ratified gates. Repository instructions apply. Development targets and the backend, frontend, development, testing and refactoring guides were checked. GitHub workload identity and GitLab explicit job secret declarations informed the design. [Research](research.md)

After design, the proposed dependencies follow routers → services → models → modules. The interfaces keep owner configuration separate from task-bound delivery. Existing SQL, settings, templates, API documentation and test conventions cover the Gitea changes. Provider guarantees and runner compatibility require pilot evidence before a profile can be enabled. No constitutional exceptions are required.

## Project Structure

| Location | Responsibility |
| --- | --- |
| `modules/setting/actions.go`, `custom/conf/app.example.ini` | Add the default-off switch and reuse duration. Follow the companion configuration cheat-sheet workflow in `docs/development.md`. |
| `models/actions/`, `modelmigration/v29/`, `modelmigration/migrations.go` | Register organization connections, exact grants, approvals, cleanup state and sanitized events. Register the next migration in sequence. |
| `modules/egress/`, proposed `services/actions/externalsecret/` | Reuse instance policy and implement scoped provider operations and authority checks. Take context and bounded timeouts on every operation. |
| `services/actions/`, `modules/actions/jobparser/`, `routers/api/actions/runner/` | Parse job declarations and preserve caller authority through expansion, claim, handoff, renewal and cancellation. |
| `services/cron/tasks_actions.go`, `modules/metrics/collector.go` | Schedule bounded reachability probes, reconcile terminal or abandoned leases and expose aggregate metrics. |
| `routers/web/web.go`, `routers/web/org/`, `routers/web/repo/`, `templates/org/settings/`, `templates/repo/actions/` | Owner settings, attempt-specific approvals and job reference summaries. Localize visible strings in `options/locale/locale_en-US.json`. |
| `routers/api/v1/`, `modules/structs/`, `routers/api/v1/swagger/` | Owner management endpoints and safe request/response DTOs. Regenerate and validate Swagger. |
| `tests/integration/` and adjacent Go test files | Cover both router families, task claim, policy withdrawal, runner disconnect, concurrency and stored-secret compatibility. |

Design artifacts live alongside this plan in [research.md](research.md), [data-model.md](data-model.md), [contracts/](contracts/) and [quickstart.md](quickstart.md).

## Implementation sequence

1. Land settings, additive schema, shared owner authorization and transactionally audited management. Check actual organization ownership on every read and write. Existing web/API owner helpers can also admit site administrators. Preserve REST token-scope and repository visibility checks.
2. Implement instance-policy HTTP transport and separate provider adapters. Verify endpoints on save and at dial time, including auth and health. Reject redirects, proxy routes without verifiable upstream enforcement, ambient endpoint overrides and implicit SDK credential discovery. Require verified TLS. Periodic probes update timestamps and safe reachability classifications without reading a secret.
3. Recognize the restricted reference grammar during job parsing. Preserve expressions in queued YAML. Compute authority from the run, caller chain, immutable workflow source, attempt, active task and repository ownership. Admit only reviewed trusted source events (initial profile: protected trusted push and authorized dispatch on approved immutable source); deny PR-derived or indeterminate execution, including privileged triggers and untrusted checkout/code inputs. Require owner-approved workflow revisions and bounded input use for the trusted deployment profile. Run approval alone does not establish deployment trust.
4. Block environment-bound external jobs until an owner approves the specific job, environment and immutable attempt. Recheck the approval, effective source, runner ownership and current grant immediately before reads, delivery and renewal. Authorize the entire expanded batch before any read. Bind prepared results to current policy revisions using conditional writes. Abort and release on concurrent withdrawal. Keep provider I/O outside SQL transactions.
5. Extend the claimed-task path in `services/actions/task.go`. Perform all-or-nothing resolution and rewrite only the outbound job environment to collision-free secret aliases. Select qualified, administrator-controlled runners that support masking before diagnostics and enforcing lease deadlines during disconnects. Qualify or extend the external runner/actionslib protocol and pin compatible releases before enabling jobs that need these guarantees. Handle permanent external failures as terminal jobs and notify dependents. Compensate partial acquisition and delivery failures before a new claim can reuse anything.
6. Reconcile leases on terminal task updates, cancellation, timeout, runner loss and server restart. Serialize renewal/release with revision-checked operations and a single durable claimant per lease. A late renewal must trigger cleanup. Never extend the runner deadline until renewal and continued authority are confirmed. On feature disable, cease backend calls including probes and renewal, fence direct access locally and let bounded leases expire.
7. Surface safe events to job viewers, path details to narrower authorized principals and aggregates to operators. Count distinct adopting organizations with active grants, resolutions by result, validated hits / completed resolutions, and active and issued dynamic leases. For rotation latency measure provider-confirmed effective time to first current resolution per resource/epoch, emit once, and expose pending rotations and last request time separately. Mark unavailable timing evidence unknown. Keep repository names, paths, versions and tokens out of metric labels.
8. Validate both profiles and the lifecycle races in the quickstart. Require backend audit correlation and retained-data checks for release. Ship latest-only resolution, leaving version selection outside 1.29.
