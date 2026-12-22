---
description: "Implementation tasks for Actions external secret backends"
---

# Tasks for External Secret Backends & Rotation for Actions

**Input** — [Specification](spec.md), [plan](plan.md), [research](research.md), [data model](data-model.md), [interfaces](contracts/interfaces.md), and [quickstart](quickstart.md).

**Format** — IDs are sequential. `[P]` marks tasks that can run alongside the companion tasks identified below once their prerequisites are met. Story labels match the specification.

**Planning decisions** — The data model lists fields in prose. Citations below use its entity names and field labels. Reachability ships with US1, managed reads with US2, dynamic leases with US3, and passthrough with US4. Use the next available migration version when implementing.

## Phase 1 — Setup

- [X] T001 Add the disabled-by-default Actions flag in `modules/setting/actions.go` and document it in `custom/conf/app.example.ini`.
- [X] T002 [P] Add the AWS SDK v2 STS and Secrets Manager dependencies in `go.mod` and `go.sum` and run `make tidy`.

## Phase 2 — Foundational

- [X] T003 [P] Add connection and grant persistence in `models/actions/external_secret_backend.go`, including transactional revision updates on mutations and instance-key encryption. Implement the canonical definitions in `data-model.md` for `Backend connection.ID`, `Backend connection.org ID`, `Backend connection.name`, `Backend connection.provider`, `Backend connection.endpoint`, `Backend connection.auth kind`, `Backend connection.public provider settings`, `Backend connection.encrypted auth material`, `Backend connection.enabled`, `Backend connection.passthrough opt-in`, `Backend connection.policy generation`, `Backend connection.last checked timestamp`, `Backend connection.reachability result`, `Usage grant.ID`, `Usage grant.connection ID`, `Usage grant.all-repositories flag`, `Usage grant.repository IDs`, `Usage grant.environment name`, and `Usage grant.canonical resource paths`.
- [X] T004 [P] Add attempt decisions and delivery ownership metadata in `models/actions/external_secret_delivery.go`. Implement the definitions in `data-model.md` for `Environment decision.Job attempt ID`, `Environment decision.repository ID`, `Environment decision.normalized environment`, `Environment decision.status`, `Environment decision.reviewer ID`, `Environment decision.timestamp`, `Active delivery.Task ID`, `Active delivery.attempt`, `Active delivery.runner ownership`, `Active delivery.connection/grant revision`, and `Active delivery.lease-owner heartbeat`.
- [X] T005 [P] Add the redacted organization audit schema and event types in `models/audit/external_secrets.go` and `models/audit/action.go`. Implement the definitions in `data-model.md` for `Audit event.Timestamp`, `Audit event.scope`, `Audit event.actor/repository/environment/job IDs`, `Audit event.connection/grant ID`, `Audit event.reference alias or approved safe identifier`, `Audit event.event type`, and `Audit event.outcome`.
- [X] T006 [P] Implement bounded HTTPS requests through a direct policy-controlled transport in `modules/egress/actions_external_secrets.go`. Validate configured endpoints and every dial destination, block redirects, and apply the same policy to AWS STS and all Vault requests.
- [X] T007 Register the new tables and indexes with a versioned migration in `modelmigration/migrations.go` and `modelmigration/v29/v370.go` after T003–T005. Verify upgrading a pre-feature database preserves existing jobs and settings.

## Phase 3 — US1 Connect a backend and grant access (P1, MVP)

**Goal** — Organization owners can manage both provider connections and exact grants and see when each backend was last reachable.

**Independent test** — Configure a Vault connection and an AWS connection, save a grant for each, and wait for their scheduled probes. Confirm owners see status and public settings, non-owners are denied on both surfaces, and a disallowed destination receives zero requests.

- [X] T008 [P] [US1] Add API contract coverage in `tests/integration/api_org_external_secrets_test.go` for all connection and grant methods, pagination, partial updates, owner and token scope checks, error statuses, feature disablement and write-only credentials.
- [X] T009 [P] [US1] Add focused probe and egress tests in `services/actions/externalbackend/health_test.go` for policy changes, blocked requests, redacted failures and stale-generation probe results.
- [X] T010 [US1] Implement shared owner-authorized connection and grant management in `services/actions/external_secrets_management.go`, with typed provider settings, endpoint and resource validation, and redacted audit records committed with mutations.
- [X] T011 [P] [US1] Implement bounded periodic reachability probes for both providers in `services/actions/externalbackend/health.go` and schedule them in `services/actions/init.go`. Apply a result only to the generation it checked.
- [X] T012 [P] [US1] Wire the owner-only feature-gated web routes in `routers/web/web.go` and `routers/web/org/setting/external_secrets.go`. Add navigation, forms, and probe status in `templates/org/settings/actions_external_secrets.tmpl` and `options/locale/locale_en-US.json`.
- [X] T013 [P] [US1] Expose the v1 management contract in `routers/api/v1/api.go` and `routers/api/v1/org/external_secrets.go`, with separate request and safe response types in `modules/structs/external_secrets.go` and Swagger declarations in `routers/api/v1/swagger/org.go`.

## Phase 4 — US2 Resolve a workflow reference within its grant (P1)

**Goal** — Trusted jobs retrieve current values as masked job secrets using their verified calling context.

**Independent test** — Dispatch a reusable workflow with multiple inputs, repositories, environments and trigger origins. Observe delivery only for the matching grant and provider policy after approval, backend attribution to the caller, and zero issuance to fork-controlled jobs, including maintainer reruns.

- [X] T014 [P] [US2] Cover job declaration, reusable invocations, alias collisions and unsupported expressions in `modules/actions/jobparser/external_secrets_test.go`.
- [X] T015 [P] [US2] Cover untrusted triggers including fork-origin pull_request_target, reruns, environment approval, provider denial, unsupported runners, claim invalidation and persistence masking in `tests/integration/actions_external_secrets_test.go`.
- [X] T016 [US2] Preserve and validate concrete job declarations in `modules/actions/jobparser/external_secrets.go` and `modules/actions/jobparser/validate.go`, adding ActionsLib job schema support if needed for round trips. Implement the definitions in `data-model.md` for `External reference.Job declaration alias`, `External reference.connection name`, `External reference.path template`, `External reference.field key`, and `External reference.delivery mode`.
- [X] T017 [P] [US2] Implement independently authorized Vault JWT login and current KV string reads in `services/actions/externalbackend/vault.go`, using broker-specific signed claims from `services/actions/oidc.go` and verified repository and environment role mappings.
- [X] T018 [P] [US2] Implement AWS regional STS AssumeRole and fresh AWSCURRENT string-key reads in `services/actions/externalbackend/aws.go`, with explicit bootstrap credentials, trusted session tags, task attribution and an exact-ARN session policy.
- [X] T019 [US2] Carry verified caller identity, original provenance, resolved inputs and matrix through `services/actions/reusable_workflow.go` and `services/actions/context.go`. Evaluate allowed scalar path expressions, canonicalize resources and require one complete grant in `services/actions/external_secrets.go`, including current repository ownership and approved attempt environment.
- [X] T020 [US2] Gate assignment on attempt-specific environment approval in `services/actions/schedule_tasks.go` and `services/actions/rerun.go`. Add repository-admin approval and denial in `routers/web/repo/actions/view.go`, `routers/web/web.go`, `templates/repo/actions/view.tmpl`, and `options/locale/locale_en-US.json`.
- [X] T021 [US2] Integrate supported-runner task pickup and secret delivery in `services/actions/task.go` and `routers/api/actions/runner/runner.go`. Resolve outside assignment transactions, recheck state, ownership and policy generation before delivery, clean up abandoned or failed acquisitions, propagate redacted pre-step failures, and audit per-reference outcomes.
- [X] T022 [US2] Keep values and credentials out of durable logs, including direct runner uploads, outputs and summaries in `routers/api/actions/runner/runner.go` and `services/actions/external_secret_masks.go`. Keep masks in the delivery owner and enforce supported runner masking.

## Phase 5 — US3 Honor rotation, revocation, and lease expiry (P1)

**Goal** — Each delivery sees current backend state, and each Vault dynamic credential has its own bounded lifecycle.

**Independent test** — Rotate and revoke managed values within 60 seconds and verify the next attempt sees the new value or fails. Acquire two concurrent leases, cancel one, and verify the other remains active. Force renewal and release failures and verify cancellation, redacted outcomes and bounded expiry.

- [X] T023 [P] [US3] Cover immediate rotation and revocation, with no fallback on unavailable reads, in `tests/integration/actions_external_secret_rotation_test.go`.
- [X] T024 [P] [US3] Cover dynamic lease ownership, partial startup failure, late acquisition, renewal, independent cancellation and release retries in `services/actions/external_secret_leases_test.go`.
- [X] T025 [US3] Add per-task Vault service tokens and dynamic acquisition, renewal and release calls in `services/actions/externalbackend/vault_lease.go`, enforcing explicit provider lifetime bounds.
- [X] T026 [US3] Implement the in-memory lease coordinator in `services/actions/external_secret_leases.go` using durable nonsecret ownership from T004. Implement the definitions in `data-model.md` for `Job lease.Task ID`, `Job lease.reference`, `Job lease.provider expiry`, `Job lease.explicit maximum lifetime`, `Job lease.renewability`, `Job lease.release state`, and `Job lease.opaque handle`. Emit redacted lifecycle audits, reconcile stale owners, renew under current authorization and retry release within provider lifetime.
- [X] T027 [US3] Route dynamic acquisitions through the claim flow in `services/actions/task.go`. Connect terminal transitions, cancellation, runner loss and policy invalidation to reconciliation in `services/actions/cancel.go`, `services/actions/clear_tasks.go`, and `services/actions/external_secrets_management.go`. Release late and partial acquisitions and signal task failure and runner cancellation if an active lease expires or is revoked.

## Phase 6 — US4 Authenticate a job tool and review usage (P2)

**Goal** — Approved tools can use explicitly enabled Vault passthrough, and owners and operators can review redacted usage.

**Independent test** — Compare disabled, unsupported and approved passthrough. Verify the approved credential reaches only its granted resource and loses access on termination. Compare owner audit, authorized job summaries and aggregate metrics against a known trial.

- [X] T028 [P] [US4] Cover passthrough opt-in and enforceable scope, unsupported AWS passthrough, and revocation in `services/actions/externalbackend/vault_passthrough_test.go`.
- [X] T029 [P] [US4] Add targeted Playwright coverage for owner management and authorized job reporting in `tests/e2e/actions-external-secrets.test.ts`, and verify redacted audit, summaries, and metric counts in `tests/integration/actions_external_secret_reporting_test.go`.
- [X] T030 [US4] Issue Vault passthrough credentials in `services/actions/externalbackend/vault_passthrough.go` only for exact-resource roles with verified claims, bounded lifetime and revocation. Reject inherited permissions outside that profile and unsupported providers. Enforce per-connection opt-in and reuse the lease coordinator in `services/actions/external_secrets.go` and `services/actions/external_secret_leases.go`.
- [X] T031 [P] [US4] Surface external secret events in the owner’s audit history via `routers/web/org/setting/audit.go`. Show completed-resolution aliases and connection names under existing job-view checks in `routers/web/repo/actions/view.go`, `templates/repo/actions/view.tmpl` and `options/locale/locale_en-US.json`.
- [X] T032 [P] [US4] Register aggregate metrics in `modules/metrics/collector.go` and instrument management, resolutions and leases in `services/actions/external_secret_metrics.go`. Count enabled organizations with configured backends, outcomes and lease activity. Omit reuse ratio for launch profiles and report rotation latency only with trustworthy provider timing.

## Phase 7 — Polish and cross-cutting verification

- [X] T033 Document owner setup, policy requirements, workflow syntax, runner compatibility and lifecycle behavior in `docs/actions-external-secrets.md`.
- [X] T034 Run formatting, Swagger generation, focused Go and Playwright tests, migration tests and applicable lint targets from `Makefile` and `docs/testing.md`. Check the generated API against `specs/001-external-secret-backends/contracts/interfaces.md`.
- [ ] T035 Execute the real Vault and AWS acceptance scenarios in `specs/001-external-secret-backends/quickstart.md`, including disabled legacy behavior, provider-side identity and authorization, immediate rotation, lease isolation, failed release, durable sentinel scans and measured pilot onboarding. Record results against SC-001–SC-005 in `specs/001-external-secret-backends/quickstart.md`.

## Dependencies and execution order

`Setup → Foundation → US1 → US2 → US3 → US4 → Polish`

US2 uses connections and grants from US1. US3 extends US2 pickup with dynamic lease handling. US4 passthrough depends on US3 lifecycle enforcement. Run each story’s verification at its checkpoint. Write its tests before changing the corresponding behavior and confirm they fail for the intended reason.

## Parallel examples

- Foundation — T003–T006 touch separate files. Register the migration after the model and audit definitions are available.
- US1 — Start T008 and T009 together. After T010, T011–T013 can proceed together.
- US2 — Start T014 and T015 together. Implement T017 and T018 together. Wire pickup after both adapters and the eligibility and approval paths are ready.
- US3 — Start T023 and T024 together. Implement the Vault lifecycle before wiring the coordinator and task hooks.
- US4 — Start T028 and T029 together. After T030, T031 and T032 can proceed together.

## Implementation strategy

Complete setup, foundation and US1 first. Validate owner management, scoped grants and reachability as the MVP checkpoint. Add US2 for the first end-to-end managed secret delivery, then US3 for dynamic leases and US4 for passthrough and usage reporting. Run launch acceptance after all four stories are integrated.
