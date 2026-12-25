---
description: "Implementation tasks for Namespaced Admission Webhooks"
---

# Tasks: Namespaced Admission Webhooks

**Input** — [Specification](spec.md), [plan](plan.md), [research](research.md), [data model](data-model.md), [alpha contract](contracts/admission.md) and [acceptance scenarios](quickstart.md).

Paths are repository-relative. Each story starts with acceptance tests. Use the named quickstart cases and demonstrate the missing behavior before implementing it. New Go files use the repository license header.

## Phase 1 — Setup

- [X] T001 Build shared local etcd, multi-apiserver, identity, fake-clock and recording TLS endpoint fixtures in `test/integration/apiserver/admissionwebhook/namespaced_fixtures_test.go`. Allow tests to assert zero calls and configure independent platform and team decisions.

## Phase 2 — Foundation

- [X] T002 [P] Cover alpha discovery, serialization/defaults, status isolation, apply ownership, mixed-kind HA cap races, dry runs, finalizers, stale updates and disable/re-enable with retained data in `test/integration/apiserver/admissionwebhook/namespaced_storage_test.go` (StorageLifecycle).
- [X] T003 [P] Define and register internal, external and list types in `pkg/apis/admissionregistration/types.go` and `staging/src/k8s.io/api/admissionregistration/v1alpha1/types.go`, including conversion, lifecycle and generator inputs. Implement both configurations' TypeMeta, ObjectMeta, webhooks and status per [data-model.md](data-model.md) (`NamespacedValidatingWebhookConfiguration.TypeMeta`, `NamespacedValidatingWebhookConfiguration.ObjectMeta`, `NamespacedValidatingWebhookConfiguration.webhooks`, `NamespacedValidatingWebhookConfiguration.status`, `NamespacedMutatingWebhookConfiguration.TypeMeta`, `NamespacedMutatingWebhookConfiguration.ObjectMeta`, `NamespacedMutatingWebhookConfiguration.webhooks`, `NamespacedMutatingWebhookConfiguration.status`).
- [X] T004 [P] Register the default-off alpha gate in `pkg/features/kube_features.go`; plumb and validate the contract's three flags and defaults through `pkg/kubeapiserver/options/options.go` and control-plane initialization.
- [X] T005 [P] Add the resource-neutral limited-write primitive in `staging/src/k8s.io/apiserver/pkg/storage/interfaces.go` and `staging/src/k8s.io/apiserver/pkg/storage/etcd3/store.go`. Compare occupancy revision and object preconditions in one transaction, retry conflicts and preserve storage codecs, revisions and watch semantics per [data-model.md](data-model.md) (`Occupancy.total`, `Occupancy.storage revision`).
- [X] T006 Implement defaulting, conversion and field-path validation in `pkg/apis/admissionregistration/v1alpha1/defaults.go` and `pkg/apis/admissionregistration/validation/validation.go` for [data-model.md](data-model.md) (`Entry.scope`, `Entry.clientConfig`, `Entry.namespaceSelector`, `Entry.reinvocationPolicy`, `Destination and credential.service` including namespace/name/port/path, `Destination and credential.URL`, `Destination and credential.caBundle`, `Destination and credential.authSecretRef` including namespace/name/key). Preserve corresponding cluster field semantics, enforce the contract's review version, limits and defaults, and reject explicit namespaceSelector even on permissive decoding paths.
- [X] T007 Wire both namespaced stores, strategies, status endpoints, table and short names through `pkg/registry/admissionregistration/rest/storage_apiserver.go`. Implement model transitions and field ownership, enforce combined capacity on every insertion path (including create-on-update), release on physical deletion, clean empty namespace bookkeeping and return contract Status codes. In `pkg/controlplane/apiserver/apis.go` gate only the new resources and honor explicit runtime-config.
- [X] T008 [P] Aggregate the contract verbs for admin and view and grant the health writer separate status access in `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go`. Verify namespace binding boundaries in the package tests.
- [X] T009 [P] Define, register and load a single versioned operator admission policy for both plugins through `pkg/kubeapiserver/options/admission.go`. Validate consumer, origin/path, dial ranges, safe messages and delegated metadata at startup with deny-by-default grants per [data-model.md](data-model.md) (`Policy.destinations`, `Policy.delegated Namespace label and annotation keys`, `Policy.safe message catalog`).
- [X] T010 Run `make update` from `Makefile` to generate API machinery, protobuf, apply/OpenAPI, clients, informers, listers and gate artifacts. Review the diff and run StorageLifecycle for the storage and serving paths.

## Phase 3 — US1: Enforce one rule across a team's namespaces (P1, MVP)

**Independent test** — Deny a developer Pod and GitOps Deployment across 40 payments namespaces including the first request after assignment. Count zero payments calls outside verified coverage.

- [X] T011 [P] [US1] Add TeamCoverage in `test/integration/apiserver/admissionwebhook/namespaced_coverage_test.go` including privileged identities, empty/unverified labels, excluded homes/targets, transfer, recreation and first request on another replica.
- [X] T012 [P] [US1] Add matcher and revision-barrier tests in `staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/generic/namespaced_match_test.go` for lagging watches, stale positives, local scope, selectors, rule equivalence, CEL, management requests and unrelated cluster-scoped resources.
- [X] T013 [US1] Enforce independent assign authorization for old/new ownership and verify final persisted Namespace state in `pkg/registry/core/namespace/strategy.go`; reconcile operator-approved UID/team bootstrap inventory in `pkg/controlplane/apiserver/namespaced_membership.go`. Protect attestation, persist it atomically with membership and share verification with admission per [data-model.md](data-model.md) (`Membership.Namespace name`, `Membership.UID`, `Membership.configured label key`, `Membership.authorized team value`).
- [X] T014 [US1] Build shared synchronized local/team indexes in `staging/src/k8s.io/apiserver/pkg/admission/configuration/namespaced.go`. Fence negative results at a revision after request arrival using watch progress or consistent reads. Recheck home UID, scope, exclusions, pause and membership before dispatch. Handle Namespace CREATE by authorized incoming assignment and suppress Team dispatch on transfer/removal.
- [X] T015 [US1] Extend `staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/generic/webhook.go` to select indexed candidates before applying cluster matching logic; exempt both config kinds and status, skip paused entries using server time on every pass and avoid per-config scans, Secret reads and endpoint calls on misses.
- [X] T016 [US1] Implement authorized credential-free HTTPS Service delivery in `staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/generic/namespaced_transport.go`. Apply operator identity, path, TLS and dial-target checks with egress selection, disable ambient credentials and implicit redirects, and fail closed on unsupported credentials/destinations until US3.
- [X] T017 [US1] Register team validation via `pkg/kubeapiserver/options/plugins.go` and `staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/validating/dispatcher.go`; gate invocation and default enablement, inject shared dependencies, use standard v1 review and UID/response validation, apply Fail/Ignore only to call failures, and return identity-prefixed catalog-safe denial reasons. Preserve existing validators on the final object.
- [X] T018 [US1] Implement both manifest-kind-checked create aliases in `staging/src/k8s.io/kubectl/pkg/cmd/create/create.go` and test namespace handling, wrong-kind errors and registration in its command tests.
- [X] T019 [US1] Implement the paired uncovered-request benchmark in `test/integration/apiserver/admissionwebhook/namespaced_benchmark_test.go` and measure the barrier with empty and unrelated registries per quickstart before building additional dispatchers.

## Phase 4 — US2: Apply team defaults under platform policy (P1)

**Independent test** — Observe platform defaults at the team mutator and its sidecar at final validation. Persist delegated Namespace labels and reject a protected-field change from the same privileged reconciler.

- [X] T020 [P] [US2] Add MutationOrder in `test/integration/apiserver/admissionwebhook/namespaced_mutation_test.go` covering platform defaults, tie-breaks, two-way IfNeeded, final platform/team validation, Pod Security, dry run and authorized Namespace CREATE/UPDATE.
- [X] T021 [P] [US2] Test complete post-patch Namespace comparisons including removal/replacement of parent maps, attestation, ownership and security labels under either failurePolicy in `staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/mutating/namespaced_patch_test.go`.
- [X] T022 [US2] Implement private-copy patch application in `staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/mutating/namespaced_patch.go`; compare against the invocation input, allow only operator-delegated keys and reject forbidden changes regardless of identity, scope or failurePolicy.
- [X] T023 [US2] Extend `staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/mutating/dispatcher.go` and `pkg/kubeapiserver/options/plugins.go` with gate-controlled team mutation after cluster mutation and MutatingAdmissionPolicy. Sort by config name, namespace and declared entry order. Share chain reinvocation while isolating plugin state by UID/entry, preserve existing policy integrations and suppress team patch audit annotations.

## Phase 5 — US4: Diagnose a rejection and restore deployments (P1)

**Independent test** — Identify a timed-out fail-closed webhook, patch a 15-minute pause, retry, verify independent denials and advance the clock to observe enforcement resume.

- [X] T024 [P] [US4] Add Recovery and Observability cases in `test/integration/apiserver/admissionwebhook/namespaced_recovery_test.go` covering both failure policies, explicit denial, pause expiry/removal, permissions, events, status ordering, collision/reinvocation audit, metrics and confidential response handling.
- [X] T025 [P] [US4] Add command tests in `staging/src/k8s.io/kubectl/pkg/cmd/admission/pause_test.go` for qualification, ambiguity, namespaces, duration bounds and patch contents.
- [X] T026 [US4] Validate changed pause annotations on both kinds in `pkg/apis/admissionregistration/validation/validation.go`, including create, malformed or excessive deadlines and unchanged timestamps on later edits. Verify config management and status remain reachable during outages.
- [X] T027 [US4] Implement and register admission pause in `staging/src/k8s.io/kubectl/pkg/cmd/admission/pause.go` and `staging/src/k8s.io/kubectl/pkg/cmd/cmd.go` using discovery and a normally authorized metadata patch. Add scope, coverage, safe health and deadline to `staging/src/k8s.io/kubectl/pkg/describe/describe.go`.
- [X] T028 [US4] Centralize identity-prefixed diagnostics for both dispatchers in `staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/generic/namespaced_diagnostics.go`. Use exact catalog matches and contract UTF-8 byte cap, HTTP status or local reasons. Apply the same disclosure boundary to errors, events, status and logs; discard arbitrary returned warnings and annotations.
- [X] T029 [US4] Project the index and ordered dispatch observations to status in `staging/src/k8s.io/apiserver/pkg/admission/configuration/namespaced_health.go` per [data-model.md](data-model.md) (`Health.status.coveredNamespaces`, `Health.lastCallTime`, `Health.lastError`). Coalesce by UID, retry conflicts against stored timestamps and aggregate consecutive failures into the contract Events. Count an explicit denial as a completed exchange.
- [X] T030 [US4] Register and update the three metric families with exact contract names/labels in `staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/generic/namespaced_metrics.go`; bound reasons, aggregate pause collisions by OR, expire without traffic and remove obsolete series.
- [X] T031 [US4] Collect concurrency-safe per-request records from both dispatchers and flush once before final audit emission including early denials in `staging/src/k8s.io/apiserver/pkg/endpoints/filters/audit.go` per [data-model.md](data-model.md) (`Invocation.Request UID`, `Invocation.configuration UID/kind/home/name`, `Invocation.entry`, `Invocation.round`, `Invocation.sequence`, `Invocation.completion time`, `Invocation.verdict`, `Invocation.mutation`, `Invocation.safe diagnostic`). Use contract key and array encoding, preserve collisions and requester identity, and verify team patches are absent.

## Phase 6 — US3: Call a hosted policy engine (P2)

**Independent test** — Capture authenticated v1 reviews through three approved regional redirects with dedicated and shared credentials. Verify rotation and zero deliveries to unauthorized hops.

- [X] T032 [P] [US3] Add DestinationGrant in `test/integration/apiserver/admissionwebhook/namespaced_destination_test.go` covering complete v1 payloads including authorized Secrets, both grant modes, rotation, denial application and credential-safe diagnostics.
- [X] T033 [P] [US3] Test per-hop authorization, ambiguous/relative paths, wrong CA, blocked dial targets, fourth redirect, timeout and absence of ambient credentials in `staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/generic/namespaced_transport_test.go`.
- [X] T034 [US3] Implement on-demand privileged Secret resolution and owner grant parsing in `staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/generic/namespaced_credentials.go` per [data-model.md](data-model.md) (`Policy.Owner grants in Secret metadata`). Match key, consumer and destination within one grant even for local Secrets. Return a uniform safe resolution failure.
- [X] T035 [US3] Extend `staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/generic/namespaced_transport.go` for hosted URLs, cross-namespace Services and explicit redirect POSTs. Normalize and independently authorize each hop against operator and credential grants before dial or disclosure, preserve review UID/body and enforce one deadline and three-hop limit.

## Phase 7 — Polish and cross-cutting verification

- [X] T036 Run `make update` from `Makefile`, inspect generated diffs, run focused API, registry, admission and kubectl tests, then `make verify`. Resolve regressions and confirm gate-off cluster behavior and stored-object retention across restarts.
- [ ] T037 Execute every named scenario and paired benchmark in `specs/001-namespaced-admission-webhooks/quickstart.md`. Record test names and p99 deltas for both loads (each below 1 ms); verify the manual recovery flow and 40-namespace self-service trial. Record rollout measurement owners and baseline sources for SC-001 and SC-003 separately from CI outcomes.

T036 ran the full verification workflow. See [the verification results](quickstart.md#build-and-verification) for repository-wide failures and focused reruns. T037 remains open on SC-004. The functional scenarios and recovery trial passed. Both paired benchmark runs exceeded the latency budget.

## Dependencies and parallel execution

Setup → foundation → US1 → US2 → US4 → US3 → final verification is the delivery order. US2 consumes US1 matching and transport. US4 observability exercises both dispatchers. US3 needs US1 transport and can start its fixture tests alongside US2 or US4. Its final confidentiality checks use US4 diagnostics.

Within each story the first two test tasks can proceed in parallel in separate files after their prerequisites. US1 pairs TeamCoverage with matcher tests, US2 pairs ordering with patch tests, US4 pairs recovery with CLI tests, and US3 pairs vendor acceptance with transport tests. Foundation storage tests, API definitions, gate wiring and the storage primitive also have separate starting points. Serialize generator runs and edits to shared registration and dispatch files.

## Implementation strategy

Deliver phases 1–3 as the validator MVP and check isolation, freshness and uncovered latency before expanding scope. Demonstrate mutation, recovery and hosted delivery at their respective independent checkpoints. Complete the full acceptance suite before alpha rollout.
