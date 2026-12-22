# Implementation Plan: External Secret Backends & Rotation for Actions

**Feature identifier**: `001-external-secret-backends` | **Checkout**: detached HEAD at `23836eb610` | **Date**: 2026-11-29 | **Spec**: [spec.md](spec.md)

## Summary

Add opt-in Actions external secrets for Gitea 1.29. Organization owners manage Vault and AWS Secrets Manager connections and explicit grants. At runner claim, Gitea verifies job provenance and environment approval, resolves declared references with independently scoped provider authorization, and hands the results to the assigned runner as masked secrets. Vault adds job-specific dynamic leases and narrowly scoped passthrough. Each delivery uses the current backend state.

## Technical Context

| Area | Design |
| --- | --- |
| Language | Go 1.27, toolchain 1.27.4, Go HTML templates and existing frontend components |
| Dependencies | Existing chi handlers, XORM, Connect RPC runner protocol, ActionsLib v1.5.2 and Actions OIDC infrastructure. Use AWS SDK for Go v2 STS and Secrets Manager clients with injected transport and explicit credentials. Use Vault's HTTPS API through the same policy boundary. |
| Storage | Existing supported SQL engines for encrypted configuration, grants, approvals and redacted audit. Runtime-only delivery values and lease handles. |
| Testing | Go unit and SQLite integration tests, migration validation and a targeted Playwright workflow. Real Vault and AWS acceptance runs establish independent provider authorization. |
| Target and scope | Gitea server and supported Actions runners. Instance flag defaults off. Organization-owned repositories and the two launch providers. |
| Performance | Bound request deadlines, concurrency and response sizes on job startup and periodic checks. Keep network calls outside database transactions and measure startup and backend-observable rotation latency. |

## Constitution Check

**Before research:** The constitution file is an unfilled template with no ratified gates. Repository development and contribution rules supply the applicable checks.

**After design:** The design follows router → service → model/module dependencies, preserves the existing runner secret interface for compatible runners, and uses the established settings, migration, API and audit mechanisms. No exceptions to recorded repository rules are required. Provider policy enforcement and runner masking are acceptance gates.

## Project Structure

| Area | Repository placement |
| --- | --- |
| Settings and schema | `modules/setting/actions.go`, `custom/conf/app.example.ini`, `models/actions/`, `modelmigration/` |
| Authorization and lifecycle | `services/actions/` for scheduling, reusable-workflow context, approvals, OIDC signing, task pickup and cancellation; provider adapters in a dedicated Actions service subpackage |
| Parsing and network policy | `modules/actions/jobparser/`, ActionsLib job schema support where needed, `modules/egress/` |
| Management UI and API | `routers/web/org/setting/`, `templates/org/settings/`, `options/locale/locale_en-US.json`, `routers/api/v1/org/`, `modules/structs/`, `routers/api/v1/swagger/` |
| Audit, jobs and metrics | `models/audit/`, `routers/web/repo/actions/`, `routers/api/actions/runner/`, `modules/metrics/` |
| Verification | Adjacent Go unit tests, `tests/integration/`, `tests/e2e/` and migration tests |

Design artifacts are [research.md](research.md), [data-model.md](data-model.md), [contracts/interfaces.md](contracts/interfaces.md) and [quickstart.md](quickstart.md).

## Implementation Design

1. **Configuration and management (FR-001–004, FR-011).** Add the disabled-by-default setting and organization-owned records. Share authorization and validation between the UI and API. Use existing instance-key encryption, transactionally update grants and configuration generation with redacted audit records, and run bounded periodic health checks. Recheck egress for all provider calls. Ignore an in-flight health result if the configuration generation changed.
2. **Job eligibility and delivery (FR-004–008).** Preserve declarative references through parsing and reusable expansion. Resolve against the invoking run's trusted identity, inputs and matrix. Persist environment approvals against the concrete job attempt and hold it before runner assignment. Deny fork-origin and untrusted code using original run provenance regardless of approvals and reruns, including fork-origin `pull_request_target`. Once claimed, resolve references outside the assignment transaction. After provider calls, recheck task ownership, job state, and policy generation before returning the payload. Fail the job via normal status propagation on a resolution error and release all partially acquired credentials. Keep ordinary transport/claim cleanup for abandoned responses. Publish metadata-only summaries through existing job-view access checks.
3. **Provider lifecycle (FR-006, FR-008–010).** Use the provider profiles in [research.md](research.md). Acquire a fresh lease for each dynamic reference, track it against the task, and renew under current eligibility before expiry. Treat runner loss, terminal status, cancellation, grant or connection invalidation and feature disablement as cleanup signals. Coordinate through durable task state and policy generations, schedule release promptly outside transactions, and retry bounded failures until provider expiry. Protect against late provider responses by releasing acquisitions made for invalidated tasks. Failed startup sends no partial payload. A running job with a revoked or expired lease is failed and the runner receives the existing cancellation signal. AWS does fresh managed reads only.
4. **Observability and rollout (FR-011–012, SC-001–005).** Audit management changes and all resolution and lease outcomes using organization audit scopes. Publish aggregate metric samples for configured organizations, resolutions, lease activity and observable rotation delay. Mark reuse unavailable for the launch profiles. Confirm masking before log persistence, including direct runner uploads, and prevent built-in output and summary paths from persisting tracked secret values. Validate both providers, the disabled path, permissions, and failure transitions using the [quickstart](quickstart.md).
