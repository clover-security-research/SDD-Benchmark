# Tasks: Namespaced Admission Webhooks

**Input** [Plan](plan.md), [specification](spec.md), [research](research.md), [model](data-model.md), [interfaces](contracts/interfaces.md) and [validation guide](quickstart.md).

Paths are repository-relative. New Go files use hack/boilerplate/boilerplate.go.txt. Keep Kubernetes wiring outside staging. Use existing dependencies and leave module and workspace files untouched. Only generators may change generated files.

## Phase 1: Setup

- [X] T001 Verify Go 1.27, disposable etcd and generation prerequisites against quickstart.md and hack/install-etcd.sh. Capture the disabled admission baseline using the existing test/integration/apiserver/admissionwebhook package.
- [X] T002 Prepare reusable two-server fixtures with shared storage, configurable gates, TLS review recorder, audit sink and injectable clock in test/integration/apiserver/admissionwebhook/fixtures_test.go.

## Phase 2: Foundational prerequisites

Complete before any story. Use the API objects table in data-model.md as the field namespace for both kinds and their nested entries.

- [X] T003 [P] Add schema, defaulting, patch, conversion and round-trip cases for both kinds including forbidden selector input under permissive decoding in pkg/apis/admissionregistration/v1alpha1/namespaced_test.go.
- [X] T004 [P] Specify discovery, runtime overrides, flag errors, scoped permissions, status isolation, 422/403/409 responses and gate restart retention in test/integration/apiserver/admissionwebhook/registration_test.go per contracts/interfaces.md.
- [X] T005 [P] Race mixed-kind creates at nine across replicas and cover dry runs, cap reductions, failed attempts, abandoned reservations, deletion and namespace recreation in test/integration/apiserver/admissionwebhook/capacity_test.go.
- [X] T006 Define both kinds, lists, nested types, schema tags and stable protobuf numbers in staging/src/k8s.io/api/admissionregistration/v1alpha1/types.go and pkg/apis/admissionregistration/types.go per data-model.md § API objects for both configurations' webhooks and status, including status.coveredNamespaces, status.lastCallTime and status.lastError.
- [X] T007 Register kinds and lists in staging/src/k8s.io/api/admissionregistration/v1alpha1/register.go and pkg/apis/admissionregistration/register.go. Implement versioned defaults in pkg/apis/admissionregistration/v1alpha1/defaults.go per data-model.md § API objects (scope, matchPolicy, failurePolicy, timeoutSeconds, reinvocationPolicy, clientConfig and authSecretRef).
- [X] T008 Implement full post-write validation in pkg/apis/admissionregistration/validation/namespaced.go per data-model.md § API objects (webhooks, name, scope, rules, objectSelector, matchConditions, matchPolicy, failurePolicy, timeoutSeconds, sideEffects, admissionReviewVersions, reinvocationPolicy, clientConfig and authSecretRef). Reserve namespaceSelector before pruning in staging/src/k8s.io/api/admissionregistration/v1alpha1/types.go and reject its presence on create/update/patch.
- [X] T009 Extend pkg/apis/admissionregistration/fuzzer/fuzzer.go and run make update via Makefile for defaults, conversions, deepcopy, protobuf, OpenAPI, compatibility fixtures and client-go clients, apply types, listers and informers. Run T003.
- [X] T010 [P] Register the shared default-off v1.39 alpha gate in staging/src/k8s.io/apiserver/pkg/features/kube_features.go and wire registration in pkg/features/kube_features.go.
- [X] T011 [P] Implement and exercise revision-fenced conditional create in staging/src/k8s.io/apiserver/pkg/storage/interfaces.go and staging/src/k8s.io/apiserver/pkg/storage/etcd3/store.go per research.md, preserving ordinary create behavior.
- [X] T012 [P] Aggregate scoped main writes to admin and resource/status reads to view in plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go. Verify edit inheritance and absence of service grants.
- [X] T013 Validate the three FR-005 flags, defaults and phase/resource consistency in cmd/kube-apiserver/app/options/options.go and inject shared settings through pkg/kubeapiserver/options/plugins.go.
- [X] T014 Implement private CAS reservation, commit, deletion release and consistent reconciliation in pkg/registry/admissionregistration/namespaced/capacity.go using T011 and data-model.md § Derived state capacity transitions.
- [X] T015 Implement both registry strategies in pkg/registry/admissionregistration/namespaced/strategy.go per data-model.md § API objects for webhooks, status, generation, source namespace UID and verified team binding. Enforce subresource separation, internal-only status writes and authorized registration. Reject unsupported Team and pause writes until their handlers exist.
- [X] T016 Wire capacity and strategies into pkg/registry/admissionregistration/namespaced/storage.go and pkg/registry/admissionregistration/rest/storage_apiserver.go for contracted collection, item and status verbs and aliases. Pin alpha encoding in pkg/kubeapiserver/default_storage_factory_builder.go and gate only these resources in pkg/controlplane/apiserver/apis.go. Run T004–T005 with broad runtime config and explicit overrides.

## Phase 3: User Story 1 — Enforce local deployment rules (P1, MVP)

**Goal and independent test** Install a registry validator and sidecar mutator locally. Compare controller Pods and developer Deployments in two namespaces before and after rule edits and deletion. Only local reviews occur and platform restrictions hold.

### Tests

- [X] T017 [P] [US1] Cover contracts/interfaces.md review fields, full in-scope Secrets, dry runs, privileged and automated callers, selectors, CEL, order, IfNeeded, final policies, PSA and lifecycle isolation in test/integration/apiserver/admissionwebhook/local_test.go.
- [X] T018 [P] [US1] Cover initial grant mismatches, Service and URL TLS, malformed reviews, denial under Ignore, failed patch rollback and sanitized diagnostics in staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/delivery_test.go.
- [X] T019 [P] [US1] Exercise manifest and short-name creates, namespace handling and wrong-kind input for both aliases in staging/src/k8s.io/kubectl/pkg/cmd/create/create_namespaced_webhook_test.go.

### Implementation

- [X] T020 [US1] Load shared AdmissionConfiguration grants, public reasons and approved Namespace business keys in staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/config.go and pkg/kubeapiserver/options/plugins.go. Validate initial recipient, source, configuration, entry and trust pins per contracts/interfaces.md. Reject unsupported credentials and redirects until US4.
- [X] T021 [US1] Build synchronized configuration and Namespace informers, UID indexes, watch progress barriers, live miss checks and deletion cleanup in staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/source.go per data-model.md § Derived state. Share startup, readiness and shutdown across plugins via pkg/kubeapiserver/options/plugins.go. Disable dispatch and workers with the gate off.
- [X] T022 [US1] Resolve local candidates, Namespace object names, exclusions and virtual resource skips in staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/generic/webhook.go. Recheck current configuration and identities before disclosure, reject uncertain scope and reuse v1 matching and dry-run logic for all callers.
- [X] T023 [US1] Implement isolated HTTPS POST for authorized URL and cross-namespace Service recipients in staging/src/k8s.io/apiserver/pkg/util/webhook/namespaced.go using egress selection, resolver, separate trust pools, hostname verification and per-call deadlines without ambient credentials.
- [X] T024 [US1] Encode complete v1 reviews and validate response version, UID, decision and patch applicability in staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/delivery.go. Apply FR-011 policy and prefix, approved UTF-8 excerpt limits and safe fallback categories before any output. Drop unsafe warnings and tenant audit annotations.
- [X] T025 [US1] Append sorted tenant mutations after platform mutations in staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/mutating/dispatcher.go. Commit only valid patches from copies, protect Namespace fields by final diff and track UID/entry changes across sets in staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/mutating/reinvocationcontext.go. Rematch on IfNeeded.
- [X] T026 [US1] Dispatch tenant validators against final objects in staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/validating/dispatcher.go alongside existing validators. Preserve platform denials and final policy and Pod Security checks. Run T017–T018.
- [X] T027 [US1] Register nvwc and nmwc create commands with kind verification and normal manifest behavior in staging/src/k8s.io/kubectl/pkg/cmd/create/create.go and staging/src/k8s.io/kubectl/pkg/cmd/create/create_namespaced_webhook.go. Run T019.

## Phase 4: User Story 2 — Cover a whole team (P1)

**Goal and independent test** Register once for 40 verified members. Stamp a new branch Namespace and check its first deployment. Compare unrelated, excluded and spoofed targets for zero disclosure.

### Tests

- [X] T028 [P] [US2] Exercise FR-006 membership, first writes across replicas, source and target transfers, lost verification, recreated UIDs and mixed scopes in test/integration/apiserver/admissionwebhook/team_test.go.
- [X] T029 [P] [US2] Exercise proposed CREATE/UPDATE membership and GitOps patches replacing parent maps, ownership, verification and Pod Security fields in staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/mutating/namespace_test.go.

### Implementation

- [X] T030 [US2] Implement verified registration, binding preservation and authorized rebinding in pkg/registry/admissionregistration/namespaced/strategy.go per data-model.md § API objects scope and verified team binding. Require platform ownership protection as described in research.md.
- [X] T031 [US2] Index bound teams and compute distinct live coverage unions with invalidation on both watches in staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/source.go per data-model.md § Derived state membership and coverage.
- [X] T032 [US2] Integrate proposed platform-mutated membership and current live checks into staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/generic/webhook.go, including team-qualified grants, excluded sources and targets and transfer fencing. Enforce approved business-only changes in staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/mutating/dispatcher.go and run T028–T029.

## Phase 5: User Story 3 — Recover and diagnose failures (P1)

**Goal and independent test** Cause repeated timeouts, diagnose without logs, pause for 15 minutes and retry across overlapping hooks. Platform denials persist and expiry restores enforcement.

### Tests

- [X] T033 [P] [US3] Test pause boundaries, unchanged expiry, removal, overlapping unions, authorization, mixed edits and platform-mutated recovery requests with a fake clock in test/integration/apiserver/admissionwebhook/pause_test.go.
- [X] T034 [P] [US3] Verify contracts/interfaces.md status, Events, metric labels and audit arrays across replicas, duplicate completions, collisions, reinvocation, Ignore, concurrent validation and early returns in test/integration/apiserver/admissionwebhook/reporting_test.go.
- [X] T035 [P] [US3] Test ambiguity, incomplete discovery, qualified targets, conflicts, permissions and duration handling in staging/src/k8s.io/kubectl/pkg/cmd/admission/pause_test.go and diagnostic rendering in staging/src/k8s.io/kubectl/pkg/describe/describe_test.go.

### Implementation

- [X] T036 [US3] Validate metadata.annotations[admission.k8s.io/paused-until] in pkg/registry/admissionregistration/namespaced/strategy.go per data-model.md § Derived state. Exempt only authorized pause-only changes and internal reporting from tenant checks in staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/generic/webhook.go, comparing final changes after platform mutation while ignoring bookkeeping.
- [X] T037 [US3] Evaluate active unions before matching and refresh on writes, expiry and deletion in staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/pause.go per data-model.md § Derived state pause semantics.
- [X] T038 [US3] Buffer and flush ordered outcomes on all exits through staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/audit.go and both staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/mutating/dispatcher.go and staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/validating/dispatcher.go using the audit context. Preserve requester and collisions under full contract keys without patches.
- [X] T039 [US3] Record contract histogram, counter and OR-combined pause gauge in staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/metrics.go. Connect dispatch and timer updates and retire stale series.
- [X] T040 [US3] Persist private UID/entry streaks and deduplicate call IDs across replicas in pkg/registry/admissionregistration/namespaced/failures.go per data-model.md § Derived state completion transitions. Inject the backend through pkg/kubeapiserver/options/plugins.go.
- [X] T041 [US3] Queue sanitized completions and coalesced coverage outside admission in staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/reporter.go. Implement conflict retries, ordering, success clearing, loop prevention and UID-targeted warning transitions per data-model.md status.coveredNamespaces, status.lastCallTime, status.lastError and Derived state. Connect both dispatchers and source watches.
- [X] T042 [US3] Register admission pause in staging/src/k8s.io/kubectl/pkg/cmd/cmd.go and implement dual-kind resolution and optimistic merge patch in staging/src/k8s.io/kubectl/pkg/cmd/admission/pause.go. Render scopes, coverage, effective pause and expiry, latest result and Events in staging/src/k8s.io/kubectl/pkg/describe/describe.go. Run T033–T035.

## Phase 6: User Story 4 — Use a hosted policy service (P2)

**Goal and independent test** Send local and shared subscription reviews through an approved regional redirect. Verify the regional decision applies and unauthorized recipients receive nothing.

### Tests

- [X] T043 [P] [US4] Test exact grants, Secret replacement, missing keys, rotation within five minutes, both policies and absence of token leakage across output channels in test/integration/apiserver/admissionwebhook/credentials_test.go.
- [X] T044 [P] [US4] Test relative and absolute hops, unauthorized paths and queries, invalid certificates, downgrade, fourth redirect, POST preservation and shared timeout in staging/src/k8s.io/apiserver/pkg/util/webhook/namespaced_test.go.

### Implementation

- [X] T045 [US4] Resolve authorized keys live via the internal client in staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/credentials.go per data-model.md § API objects clientConfig and authSecretRef. Check consuming identity, team, destination, CA and exact Secret UID/key before use without tenant Secret grants.
- [X] T046 [US4] Implement explicit redirect handling in staging/src/k8s.io/apiserver/pkg/util/webhook/namespaced.go per contracts/interfaces.md. Reauthorize and rebuild each HTTPS POST and bearer header inside the original deadline. Integrate with staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/delivery.go and run T043–T044.

## Phase 7: Polish and cross-cutting concerns

- [ ] T047 [P] Add matched-load measurement in test/integration/apiserver/admissionwebhook/latency_test.go using quickstart.md with many unrelated teams. Separate barrier and miss costs, compare repeated warmed runs against disabled operation and require SC-004.
- [X] T048 [P] Extend specs/001-namespaced-admission-webhooks/quickstart.md with operator grant examples, trusted provisioning prerequisites, freeze/drain/revoke transfer sequence, rollback and SC-001–005 measurement owners, baselines and observation windows.
- [X] T049 Run make update via Makefile and inspect generated diffs including compatibility, RBAC, gate and metrics fixtures. Run quickstart.md unit and integration commands plus changed storage, transport, options, RBAC and kubectl packages. Resolve regressions and verify staging boundaries.
- [X] T050 Execute the disposable-cluster recovery and restart trial in specs/001-namespaced-admission-webhooks/quickstart.md and record isolation, diagnosis, recovery time and first-deployment results. Schedule longitudinal measurements separately from release checks.

## Dependencies & Execution Order

Setup → foundation → US1 → US2 → US3 → polish. US1 → US4 → polish. US3 uses US2 coverage unions. US4 can proceed after US1 with local grants. Verify team grants after US2 and leakage through reporting after US3. Serialize shared dispatcher and plugin wiring edits.

Within each story write the contract cases first, implement in listed order, then run the story cases and independent scenario. Keep the gate off outside disposable trials until all safeguards pass.

## Parallel examples

- Foundation — T003–T005 together, then T010–T012 after generation.
- US1 — T017, T018 and T019 use separate integration, dispatcher and CLI fixtures.
- US2 — T028 and T029 split membership and mutation checks.
- US3 — T033, T034 and T035 split recovery, telemetry and CLI checks.
- US4 — T043 and T044 split credential integration and transport tests.
- Polish — T047 and T048 can proceed together.

## Implementation Strategy

Stop after T027 for a local-only MVP demonstration with approved unauthenticated TLS recipients. Add verified delegation, then recovery and reporting, then hosted authentication. Repeat earlier scenarios after each increment and complete the release checks before rollout.

## Implementation notes

- T005 and T014 use one revision-fenced etcd transaction across both collections. There is no separately committed reservation to abandon or reconcile. Storage tests cover cancellation, cap reductions and recreation after both prefixes are cleared.
- The recovery and two-server fixtures share namespaced_test.go and fixtures_test.go. The real TLS recorder, audit and mutation rollback cases live in credentials_test.go. Clock-controlled pause and telemetry cases run next to the strategy and dispatcher code.
