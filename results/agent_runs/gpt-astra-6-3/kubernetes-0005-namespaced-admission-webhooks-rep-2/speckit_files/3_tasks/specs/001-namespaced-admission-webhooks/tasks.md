# Tasks: Namespaced Admission Webhooks

**Input** [Specification](spec.md), [plan](plan.md), [research](research.md), [model](data-model.md), [interfaces](contracts/interfaces.md) and [quickstart](quickstart.md).

## Format and path conventions

Paths start at the repository root. [P] marks work that can run concurrently within the indicated group. Story numbers follow spec.md. Use the Go header from `hack/boilerplate/boilerplate.go.txt`, keep core imports out of staging and regenerate outputs exclusively with `make update`. Model citations use dotted paths for nested fields described in prose.

## Phase 1: Setup

- [ ] T001 Verify Go 1.27, etcd, certificates and build prerequisites in `hack/lib/golang.sh` and `hack/install-etcd.sh`, then baseline the package commands in `specs/001-namespaced-admission-webhooks/quickstart.md`.
- [ ] T002 Build reusable two-server shared-etcd fixtures with adjustable gates, clock, trusted and tenant identities, policy records, recording TLS endpoints, metrics and audit capture in `test/integration/apiserver/admissionwebhook/fixture_test.go`.

## Phase 2: Foundational prerequisites

Complete before any story. Keep activation confined to test clusters until both stages and recovery pass.

- [ ] T003 [P] Add schema, decoding, defaulting and round-trip cases for both kinds including permissive namespaceSelector input and invalid combinations in `pkg/apis/admissionregistration/validation/namespaced_test.go` and `pkg/apis/admissionregistration/v1alpha1/defaults_test.go`.
- [ ] T004 [P] Specify lifecycle and operator contracts in `test/integration/apiserver/admissionwebhook/lifecycle_test.go` covering disabled overrides, partial startup, CRUD, all-namespace watches, status isolation, Invalid versus Forbidden, aliases, mixed tenth-slot races, dry runs, lowered limits and off/on UID retention.
- [ ] T005 [P] Register the default-off versioned alpha gate in `pkg/features/kube_features.go` and implement all three replacement flags and input checks from contracts/interfaces.md in `cmd/kube-apiserver/app/options/namespaced_webhooks.go`.
- [ ] T006 Define both kinds, lists, separate entry schemas, forbidden selector presence tracking and client/status structures in `staging/src/k8s.io/api/admissionregistration/v1alpha1/types.go` and `pkg/apis/admissionregistration/types.go` per data-model.md Configuration.TypeMeta, Configuration.ObjectMeta, Configuration.webhooks, Configuration.status, Configuration.status.coveredNamespaces, Configuration.status.lastCallTime, Configuration.status.lastError, Configuration.status.entryFailures (per-entry counters), Entry.namespaceSelector and Entry.reinvocationPolicy.
- [ ] T007 Register types in `staging/src/k8s.io/api/admissionregistration/v1alpha1/register.go` and `pkg/apis/admissionregistration/register.go`, wire conversions and defaults in `pkg/apis/admissionregistration/v1alpha1/register.go` and `pkg/apis/admissionregistration/v1alpha1/defaults.go` per data-model.md Entry.scope, Entry.timeoutSeconds, Entry.failurePolicy, Entry.clientConfig.service.port and Entry.clientConfig.authSecretRef.namespace, resolving home after request namespace assignment.
- [ ] T008 Adapt cluster validators in `pkg/apis/admissionregistration/validation/namespaced.go` per data-model.md Configuration.webhooks, Entry.name, Entry.rules, Entry.rules.operations, Entry.rules.apiGroups, Entry.rules.apiVersions, Entry.rules.resources, Entry.rules.scope, Entry.matchPolicy, Entry.objectSelector, Entry.matchConditions, Entry.sideEffects, Entry.failurePolicy, Entry.timeoutSeconds, Entry.admissionReviewVersions, Entry.reinvocationPolicy, Entry.namespaceSelector and Entry.scope.
- [ ] T009 Validate destination and credential shape in `pkg/apis/admissionregistration/validation/namespaced.go` per data-model.md Entry.clientConfig, Entry.clientConfig.url, Entry.clientConfig.service, Entry.clientConfig.service.namespace, Entry.clientConfig.service.name, Entry.clientConfig.service.path, Entry.clientConfig.service.port, Entry.clientConfig.caBundle, Entry.clientConfig.authSecretRef, Entry.clientConfig.authSecretRef.namespace, Entry.clientConfig.authSecretRef.name and Entry.clientConfig.authSecretRef.key.
- [ ] T010 Run `make update` from `Makefile` and verify schemes, defaults, conversions, protobuf, OpenAPI, fixtures, client-go clients, apply configurations, listers and informers for both kinds against T003 and `staging/src/k8s.io/api/admissionregistration/v1alpha1/types.go`.
- [ ] T011 Implement optional per-home revision comparison and advance in the create transaction in `staging/src/k8s.io/apiserver/pkg/storage/etcd3/store.go`, exposing the guard via `staging/src/k8s.io/apiserver/pkg/storage/interfaces.go`. Read revision before consistent combined counts, retry conflicts, skip dry-run writes and preserve unguarded behavior.
- [ ] T012 Add namespaced main and control-plane-only status strategies in `pkg/registry/admissionregistration/namespaced/strategy.go` and stores in `pkg/registry/admissionregistration/namespaced/storage.go` per data-model.md Configuration.kind, Configuration.ObjectMeta.namespace, Configuration.ObjectMeta.name, Configuration.ObjectMeta.uid, Configuration.homeNamespaceUID, Configuration.generation and Configuration.status. Protect server fields, attach T011 across both prefixes including paused records, prevent update bypass and allow edits above quota.
- [ ] T013 Wire flags, selective discovery, aliases, alpha encoding and hard-gated stores in `pkg/controlplane/instance.go` and `pkg/registry/admissionregistration/rest/storage_apiserver.go`. Reject non-colocated stores, partial enablement or missing required plugins. Run T004.
- [ ] T014 Define injected selection, delivery and observation interfaces in `staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/generic/namespaced.go` and wire lifecycle and operator configuration through `pkg/kubeapiserver/admission/config.go` and `pkg/kubeapiserver/admission/initializer.go`. Keep disabled requests on the existing path and fail closed on missing required state.

## Phase 3: User Story 1 - Enforce a team rule once (P1, MVP)

**Independent test** One validator denies disallowed Pods and Deployments in two payments namespaces and on the first request in a third. Unrelated targets receive no calls. Local revisions and deletion affect only home.

### Tests

- [ ] T015 [P] [US1] Cover the API and CLI contracts for view, edit, admin, create flags, file input and redacted describe in `test/integration/apiserver/admissionwebhook/access_test.go` and `staging/src/k8s.io/kubectl/pkg/cmd/create/create_namespaced_webhook_test.go`.
- [ ] T016 [P] [US1] Exercise quickstart coverage across 40 namespaces, all caller classes, replacement flags, transfer, recreation, unverified owners, exclusions, stale watches, mixed entries, ties, CEL and local CRUD in `test/integration/apiserver/admissionwebhook/coverage_test.go`.
- [ ] T017 [P] [US1] Test v1 review and denial contracts, side effects, invalid responses, both failure policies and zero unauthorized bytes in `staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/generic/namespaced_test.go`.
- [ ] T018 [P] [US1] Implement BenchmarkNamespacedAdmissionWebhooksUnmatched with paired enabled/disabled p99 reporting in `test/integration/apiserver/admissionwebhook/unmatched_test.go`.

### Implementation

- [ ] T019 [P] [US1] Aggregate main writes into admin and reads including status into view in `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go`. Restrict policy records, status writes and credential resolution to designated identities.
- [ ] T020 [P] [US1] Register both alias constructors and contract flags in `staging/src/k8s.io/kubectl/pkg/cmd/create/create.go` and `staging/src/k8s.io/kubectl/pkg/cmd/create/create_namespaced_webhook.go`, retain create -f and render scope, destination, pause and status safely in `staging/src/k8s.io/kubectl/pkg/describe/describe.go`.
- [ ] T021 [US1] Implement trusted provisioner checks, protected ownership writes even when dispatch is off, conditional platform-policy ConfigMap approval consumption, dry-run checks and UID confirmation before dependent traffic in `pkg/kubeapiserver/admission/membership.go`. Revoke on transfer/deletion and reject reused approvals per data-model.md Membership and selection.
- [ ] T022 [US1] Build home UID and verified owner indexes in `pkg/kubeapiserver/admission/selection.go`. Fence both watches with fresh progress or consistent lists, read namespaces consistently, invalidate on grants and lifecycle changes, enforce proposed Namespace targeting, exclusions, home identity, ordering and distinct coverage per data-model.md Entry.scope and Configuration.homeNamespaceUID. Run T018 through the source before expanding dispatch.
- [ ] T023 [US1] Authorize home/team, recipient, resolved address and resource class before dialing in `pkg/kubeapiserver/admission/grants.go`. Require explicit permission for either Secret payload and reject unsupported credential paths until US3.
- [ ] T024 [US1] Build isolated direct HTTPS POST transport in `staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/generic/transport.go` with authorized address binding, Service DNS or URL TLS identity, custom/system roots, no ambient credentials or automatic redirects and per-call deadlines.
- [ ] T025 [US1] Adapt ordered entries to ShouldCallHook in `staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/generic/webhook.go` and reuse review conversion and verification in `staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/generic/review.go`. Preserve all contract request fields, dry-run checks and explicit denials. Apply failure policy only to failures, prefix safe decisions and suppress untrusted response content, annotations and warnings.
- [ ] T026 [US1] Run ordered team validators alongside existing concurrent cluster validation on the final object in `staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/validating/dispatcher.go`. Preserve independent denials and continued checks after Ignore. Run T015–T018 against both servers.

## Phase 4: User Story 2 - Apply defaults under platform controls (P1)

**Independent test** A sidecar sees platform defaults, all validators see the final Pod and platform rejection wins. GitOps can add business labels without changing protected labels.

### Tests

- [ ] T027 [P] [US2] Cover first-pass order, cross-group IfNeeded rounds, resource defaults, final policy, Pod Security and cluster denials in `test/integration/apiserver/admissionwebhook/mutation_test.go`.
- [ ] T028 [P] [US2] Test JSONPatch response rules, parent replacement, removal, privileged Namespace create/update, Ignore and unrelated cluster operations in `staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/mutating/namespaced_test.go`.

### Implementation

- [ ] T029 [P] [US2] Validate patch type and apply to a copy in `staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/mutating/namespaced.go`. Reject ownership or Pod Security label differences before committing any patch regardless of failure policy.
- [ ] T030 [P] [US2] Track configuration UID, entry, round and ordinal separately from shared IfNeeded eligibility in `staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/mutating/reinvocationcontext.go` per data-model.md Membership and selection.
- [ ] T031 [US2] Append eligible team mutations after platform policy and cluster hooks in `staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/mutating/dispatcher.go`, refresh selection on reinvocation, preserve platform errors and pass final state to validators. Verify T027–T028.

## Phase 5: User Story 4 - Diagnose and recover from outages (P1)

**Independent test** After two timeouts inspect the event, status, metrics and audit. Pause for 15 minutes and retry immediately on the other server. Independent denials persist and calls resume on expiry or removal.

### Tests

- [ ] T032 [P] [US4] Cover pause authorization across create, apply, replace, patch and removal, invalid deadlines, recovery exemptions, ambiguity and stale versions in `test/integration/apiserver/admissionwebhook/recovery_test.go` and `staging/src/k8s.io/kubectl/pkg/cmd/admission/pause_test.go`.
- [ ] T033 [P] [US4] Assert diagnostic, metric and audit contracts including collisions, long names, repeated rounds, unsafe bodies, timeout sequences, conflict retries, stale observations and success resets in `test/integration/apiserver/admissionwebhook/diagnostics_test.go`.

### Implementation

- [ ] T034 [P] [US4] Grant admin the pause verb in `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go` and authorize resolved annotation changes with deadline validation in `pkg/registry/admissionregistration/namespaced/strategy.go` per data-model.md Configuration.ObjectMeta.annotations[admission.k8s.io/paused-until] and contracts/interfaces.md.
- [ ] T035 [P] [US4] Register admission pause in `staging/src/k8s.io/kubectl/pkg/cmd/cmd.go` and implement duration validation, dual-kind resolution, qualified names and resourceVersion-conditional patch in `staging/src/k8s.io/kubectl/pkg/cmd/admission/pause.go`.
- [ ] T036 [P] [US4] Centralize approved public denial and bounded HTTP text, safe fallback and distinct connection, TLS and timeout causes in `staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/generic/diagnostics.go` following FR-012.
- [ ] T037 [US4] Enforce wall-clock pause across coverage in `pkg/kubeapiserver/admission/selection.go` and exempt only authorized pause-only changes, configuration deletion and internal observation traffic from team dispatch in `staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/generic/webhook.go`. Preserve platform checks.
- [ ] T038 [US4] Reconcile coverage and bounded serialized observations in `pkg/kubeapiserver/admission/status.go` per data-model.md Configuration.status.coveredNamespaces, Configuration.status.lastCallTime, Configuration.status.lastError, Configuration.status.entryFailures and Configuration.ObjectMeta.resourceVersion. Retry conflicts in commit order, drop stale revisions, avoid unchanged writes, reset counters, report queue failures and emit contract events starting at failure two.
- [ ] T039 [US4] Implement exact metric families and labels, collision-aware pause gauge, expiry timers and series cleanup in `staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/generic/metrics_namespaced.go`. Start and stop workers with `pkg/kubeapiserver/admission/config.go`.
- [ ] T040 [US4] Record sanitized per-call outcomes, metrics and observations from both dispatchers via `staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/generic/observations.go`, preserving requester and unique audit keys across rounds without patch contents. Run T032–T033.

## Phase 6: User Story 3 - Use a hosted policy service (P2)

**Independent test** Both local and shared credentials reach an approved regional endpoint after redirect. Unauthorized recipients get zero bytes and captured diagnostics contain no tokens.

### Tests

- [ ] T041 [P] [US3] Test exact credential and Secret-data grants, rotation, missing keys, cross-namespace Services, expired credentials and token/patch leakage across all sinks in `test/integration/apiserver/admissionwebhook/delivery_test.go`.
- [ ] T042 [P] [US3] Test relative redirects, changed recipients and addresses, insecure schemes, fourth hop, TLS failures, POST replay, shared deadline and explicit denials under both policies in `staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/generic/transport_test.go`.

### Implementation

- [ ] T043 [P] [US3] Resolve local and platform-policy bearer values live with restricted identity in `pkg/kubeapiserver/admission/credentials.go`. Enforce credential-owner approval and exact recipient grants per data-model.md Entry.clientConfig.authSecretRef.namespace, Entry.clientConfig.authSecretRef.name and Entry.clientConfig.authSecretRef.key without tenant Secret access.
- [ ] T044 [P] [US3] Implement manual HTTPS Location resolution and three-hop POST replay within one deadline in `staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/generic/transport.go`. Recheck recipient, resolved network, data, credentials and TLS each hop before sending, discarding previous authorization headers.
- [ ] T045 [US3] Connect live grants and bearer resolution to both stages in `pkg/kubeapiserver/admission/grants.go` and `staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/generic/review.go`. Map failures through safe diagnostics and failure policy. Verify rotation within five minutes and rerun T041–T042.

## Phase 7: Polish & cross-cutting concerns

- [ ] T046 Assemble all fixture cases under TestNamespacedAdmissionWebhooks in `test/integration/apiserver/admissionwebhook/namespaced_test.go`. Run package, race, integration and paired benchmark checks from `specs/001-namespaced-admission-webhooks/quickstart.md`. Verify nonempty selection, zero isolation violations and added unmatched p99 below 1 ms.
- [ ] T047 Rehearse consistent replica rollout, old-server draining and gate rollback in a disposable cluster using `specs/001-namespaced-admission-webhooks/quickstart.md`. Verify retained state, first-request coverage, log-free diagnosis and ticket-free team recovery within 15 minutes.
- [ ] T048 Record field measurement procedure in `specs/001-namespaced-admission-webhooks/quickstart.md` separating platform incidents and comparing two quarters before and after rollout against SC-001 and SC-003. Leave longitudinal results pending actual observation.

## Dependencies & execution order

Setup → foundation → US1 → US2 → US4 → US3 → final verification. This is delivery order. US4 can begin after US1 with single-round fixtures, but repeated mutation audit verification needs US2. US3 transport work needs US1 and its leak checks need US4. T003–T005 can start together. Run each story's tests first, confirm the expected failures, then repeat after integration. Register fixture subtests as each story lands and verify the complete selection in T046.

## Parallel examples by story

- US1 runs T015–T018 together, then T019 and T020 alongside membership work.
- US2 pairs T027 with T028, then T029 with T030.
- US4 pairs T032 with T033, then splits T034–T036 across registry, CLI and diagnostics.
- US3 pairs T041 with T042, then T043 with T044 against the shared transport interface.

## Implementation strategy

Use US1 after setup and foundation as the validation MVP in a disposable environment. Demonstrate isolation and measure latency before adding mutation. Add recovery before hosted credentials. Keep the gate off for deployment until all stories pass, both plugins are active and platform prerequisites are verified.
