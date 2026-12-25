# Implementation Plan: External secret backends and rotation for Actions

**Feature** `001-actions-external-secrets` · **Checkout** detached HEAD · **Date** 2026-12-25 · **Release** 1.29 · [Specification](spec.md)

## Summary

Resolve each explicit external reference on the Gitea server when a trusted job starts. An organization owner grants an exact resource and field. The provider separately authorizes the verified repository and deployment environment. Deliver the selected field through the runner's masked secrets channel only after all required references succeed. Pilot Vault AppRole first, then qualify AWS Secrets Manager with IAM and customer-managed KMS keys against the same acceptance criteria.

## Technical Context

| Area | Decision |
| --- | --- |
| Runtime | Gitea Go module `gitea.dev`, Go 1.27, toolchain 1.27.4. Target the existing Gitea web service and compatible Gitea Actions runners. |
| Components | chi web/API handlers, XORM transactions, Go templates, Actions jobparser and actionslib, Connect runner RPC, existing Prometheus collector. Use Go's HTTP client for Vault and AWS SDK for Go v2 service clients for STS and Secrets Manager. |
| Storage | Add portable schema in the existing Actions database. Keep connection authentication material encrypted with the instance secret. Separate cleanup metadata from the in-memory job secret map. |
| Performance | No added provider round trips for ordinary jobs. Bound provider timeouts and concurrency independently of runner polling. The default 60-second cache limit is an upper bound. Measure hit/miss and rotation lag without prescribing a latency SLA. |
| Compatibility | Default off. Pre-feature jobs lacking verifiable origin cannot receive external secrets. Existing stored secrets and existing runner support continue on their current path. |
| Testing | Go unit tests with controlled time and provider responses, SQLite integration and migration tests, supported database CI, runner interoperability and live provider qualification. |

## Constitution Check

**Before research:** Pass. The constitution file is an unratified template with no operative principles. Repository contribution rules apply. Base design on the existing Actions service, repository guidelines, and the explicit job request and workload identity precedents recorded in [research](research.md).

**After design:** Pass. The design follows the router → service → model → module dependency direction. Database changes use a versioned migration. A single authorization path serves settings and API mutations. Provider calls run outside database transactions. Feature rollout requires proved provider and runner capabilities. No constitution exception is required.

## Project Structure

| Location | Responsibility |
| --- | --- |
| `modules/setting/actions.go`, `custom/conf/app.example.ini` | Register `EXTERNAL_SECRETS = false` and `EXTERNAL_SECRETS_CACHE_TTL = 60s` under Actions. Zero TTL disables reuse. Reject negative durations. Document both in the companion configuration cheat sheet. |
| `modules/actions/jobparser/`, `services/actions/` | Parse requests, carry caller provenance and inputs through reusable workflows and reruns, gate task assignment, supervise leases and handle terminal transitions. Keep provider adapters in a focused Actions service subpackage. |
| `models/actions/`, `models/audit/`, `modelmigration/v29/` | Persist grants, revisions, approvals, audit and cleanup state. Register schema and migration. Follow existing transaction and audit conventions. |
| `routers/api/v1/`, `modules/structs/`, `routers/web/org/`, `templates/org/settings/` | Implement owner-scoped CRUD, health and grant views using shared service checks. Add English UI strings in `options/locale/locale_en-US.json`. Regenerate Swagger. |
| `routers/api/actions/runner/`, `routers/api/actions/job_summary.go`, repository Actions views | Deliver prepared jobs, supervise active attempts and render authorized server-recorded reference summaries. Coordinate runner changes through the versioned workflow contract. |
| `modules/egress/`, `modules/metrics/` | Reuse the instance egress policy and extend the existing metrics collector. |
| `tests/integration/`, package-local Go tests | Exercise actual settings, REST and runner entry points with controlled backends. |

### Resolution and lifecycle

1. Gate both foreground actions and background workers on the feature switch. Management validation checks HTTPS destination, port and allowed addresses. Reject userinfo, URL queries and fragments. For every provider request, including authentication, status, SDK retries and cleanup, use a bounded client with the instance security policy and checked dialer. Reject redirects and refuse proxy paths where the actual destination cannot be enforced. Do not use ambient SDK endpoint overrides or metadata credential discovery.
2. Parse workflow expressions into request descriptors without materializing secrets in stored YAML. At dispatch establish immutable origin, calling repository, current execution attempt and verified deployment approval. Resolve inputs into one canonical provider resource. Check every request against the live connection and grant revision before provider access. See the [workflow contract](contracts/workflow.md).
3. Perform backend work under attempt-scoped authority. Bypass value caching when fresh read authorization and current version cannot be independently verified. Recheck attempt state and grant revisions after I/O before committing delivery. Release partial acquisitions and finish the task with a classified credential error on failure. Never hold an assignment transaction open during network I/O.
4. Keep material in process memory only. On duplicate polls or failover, use conditional ownership of the preparation attempt. An ambiguous issue/delivery outcome fences that attempt and triggers cleanup before a fresh attempt can start. Lease supervision checks authorization and renewal deadlines, signals cancellation on loss and relies on a runner watchdog to stop work during disconnection. Durably schedule cleanup at every terminal transition. While disabled make zero backend calls, cease renewal and resume pending cleanup on re-enable if still needed.
5. Aggregate metrics by provider, outcome and access mode. Count distinct participating organizations from successful resolution records over the stated reporting window. Count reference decisions, hits and misses, active/renewed/released/expired leases. For rotation lag record the first successful delivery of a changed version once per connection/resource/version, using the provider's authoritative activation timestamp. Track unknown timestamp coverage separately. Never substitute fetch time for rotation time or use paths, keys or organization names as metric labels.

### Delivery order and verification

Land configuration, schema, owner controls and the guarded HTTP transport first. Integrate origin capture, deployment approvals and runner capability negotiation before enabling resolution. Qualify static Vault reads, failure rollback and masking before dynamic leases. Qualify AWS separately. Enable direct access only on installations satisfying every contract boundary, including loss of connectivity at job end. Validate the pilot against [quickstart.md](quickstart.md) before enabling the flag in production.

### Feature documents

- [Research and provider decisions](research.md)
- [Data model and transitions](data-model.md)
- [Provider adapter contract](contracts/provider.md)
- [Management contract](contracts/management.md)
- [Workflow and runner contract](contracts/workflow.md)
- [Validation quickstart](quickstart.md)
