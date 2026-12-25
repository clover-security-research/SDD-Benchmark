# Tasks: Namespaced Admission Webhooks

**Input** [Plan](plan.md), [specification](spec.md), [model](data-model.md), [research](research.md), [interfaces](contracts/interfaces.md) and [validation guide](quickstart.md).

## Format and paths

Paths start at the repository root. [P] marks independent work within the indicated batch. Use repository Go boilerplate, existing modules and staging dependency boundaries. Use the proposed provisioning contract as the working design. Keep incomplete increments in disposable environments.

## Phase 1: Setup

- [ ] T001 Confirm Go 1.27, make and etcd availability for the commands in `specs/001-namespaced-admission-webhooks/quickstart.md` and baseline the existing admissionwebhook integration package.
- [ ] T002 Build the shared two-server etcd harness, controllable clock, synthetic identities and recording TLS fixtures in `test/integration/apiserver/admissionwebhook/fixtures_namespaced_test.go` for the planned subtests.

## Phase 2: Foundational prerequisites

Both resources share schema, storage, management and trust boundaries. Complete these before dispatch.

- [ ] T003 [P] Cover both kinds, list conversion, defaults, invalid fields including lenient namespaceSelector decoding and v1 compatibility in `pkg/apis/admissionregistration/v1alpha1/namespaced_test.go`.
- [ ] T004 [P] Cover mixed-kind races, generated names, lowered caps, dry-run, finalizers, collection deletion and watch consistency in `pkg/registry/admissionregistration/rest/namespaced_test.go`.
- [ ] T005 [P] Test flag validation, gate precedence over runtime-config and split backend rejection in `cmd/kube-apiserver/app/options/namespaced_test.go`.
- [ ] T006 Define internal and external objects, lists, client generation markers and scheme registrations in `pkg/apis/admissionregistration/{types,register}.go` and `staging/src/k8s.io/api/admissionregistration/v1alpha1/{types,register}.go` per data-model.md `NamespacedValidatingWebhookConfiguration.TypeMeta`, `NamespacedValidatingWebhookConfiguration.ObjectMeta`, `NamespacedValidatingWebhookConfiguration.webhooks`, `NamespacedValidatingWebhookConfiguration.status`, `NamespacedMutatingWebhookConfiguration.TypeMeta`, `NamespacedMutatingWebhookConfiguration.ObjectMeta`, `NamespacedMutatingWebhookConfiguration.webhooks`, `NamespacedMutatingWebhookConfiguration.status`.
- [ ] T007 Adapt shared v1 conversion and defaulting in `pkg/apis/admissionregistration/v1alpha1/{conversion,defaults}.go` and validate in `pkg/apis/admissionregistration/validation/namespaced.go` per data-model.md `Entry.name`, `Entry.scope`, `Entry.clientConfig`, `Entry.rules`, `Entry.objectSelector`, `Entry.matchConditions`, `Entry.matchPolicy`, `Entry.failurePolicy`, `Entry.timeoutSeconds`, `Entry.sideEffects`, `Entry.admissionReviewVersions`, `Entry.reinvocationPolicy`, `Entry.namespaceSelector`, `Client.url`, `Client.service`, `Client.service.namespace`, `Client.service.name`, `Client.service.port`, `Client.service.path`, `Client.caBundle`, `Client.authSecretRef`, `Client.authSecretRef.namespace`, `Client.authSecretRef.name`, `Client.authSecretRef.key`.
- [ ] T008 Register versioned and internal plugin settings and validate both plugins' grant files in `staging/src/k8s.io/apiserver/pkg/apis/apiserver/{types,register}.go`, `staging/src/k8s.io/apiserver/pkg/apis/apiserver/v1alpha1/{types,register}.go` and `staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/config.go` per data-model.md `Publication.home identity`, `Publication.team`, `Publication.destination`, `Publication.Secret namespace/name/key` and contracts/interfaces.md including UID, CIDRs and public messages.
- [ ] T009 Run make update for API machinery, protobuf, OpenAPI and client outputs including `staging/src/k8s.io/client-go/informers/externalversions/admissionregistration/v1alpha1`. Review generated diffs without manual edits.
- [ ] T010 Wire the default-off gate and all three contract flags through `pkg/features/kube_features.go`, `cmd/kube-apiserver/app/options/options.go` and `pkg/controlplane/apiserver/config.go`. Require shared storage when enabled and conditionally enable both alpha resources.
- [ ] T011 Add optional atomic object and ledger operations in `staging/src/k8s.io/apiserver/pkg/storage/interfaces.go`, propagate through `staging/src/k8s.io/apiserver/pkg/storage/cacher/delegator.go` and implement revision compares, transformed writes and fresh conflict retries in `staging/src/k8s.io/apiserver/pkg/storage/etcd3/store.go` per data-model.md `Quota ledger.namespace key` and `Quota ledger.kind/name pairs`.
- [ ] T012 Implement namespaced strategies, generation handling, internal-only status changes and combined quota lifecycle including Forbidden and dry-run in `pkg/registry/admissionregistration/namespacedwebhookconfiguration/{strategy,storage}.go`. Install gated v1alpha1 stores and aliases in `pkg/registry/admissionregistration/rest/storage_apiserver.go`.
- [ ] T013 Implement aggregate view and admin rules in `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go` and verify edit, status and existing bindings in `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy_test.go`.

**Checkpoint** Run T003–T005 and RBAC tests before enabling calls.

## Phase 3: User Story 1 - Enforce team rules once (P1, MVP)

**Goal** Delegate local and verified Team validation to an approved Service.

### Tests
- [ ] T014 [P] [US1] Implement GateAndQuota and Coverage from quickstart.md in `test/integration/apiserver/admissionwebhook/namespaced_test.go`, including discovery, all-namespace watch, CRUD, status protection, unchanged UIDs after restart and caller diversity. Check coverage by recorded calls until US3.
- [ ] T015 [P] [US1] Test stale indexes, transfers, excluded homes and targets, duplicate candidates, equivalent rules and CEL in `staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/selection_test.go`.
- [ ] T016 [P] [US1] Test full v1 reviews including Secret objects, dry-run, TLS, unauthorized addresses, malformed responses and policy decisions in `staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/service_test.go`.
- [ ] T017 [P] [US1] Test both create aliases, array input, dry-run and output in `staging/src/k8s.io/kubectl/pkg/cmd/create/create_namespacedwebhook_test.go`.
### Implementation
- [ ] T018 [US1] Protect provisioning with verify authorization before Namespace CREATE dispatch and after mutation, block transfers with resident configurations and suppress transfer calls in `staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/ownership.go` per data-model.md `Membership.Namespace UID`, `Membership.name`, `Membership.configured label`, `Membership.protected verified team value`.
- [ ] T019 [US1] Build shared gated informers, readiness sync, rule and ownership indexes, consistent fallback reads and proposed Namespace handling in `staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/selection.go`. Apply exclusions first, skip other cluster requests and Namespace subresources, recheck UID/generation, rebuild on changes, match v1 selectors and conditions, deduplicate and sort per plan.
- [ ] T020 [US1] Implement grant-bound Service resolution across namespaces, DNS TLS verification, checked address pinning through egress and isolated deadline-bound HTTP in `staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/transport.go`. Disable ambient credentials, proxy, cookies and redirects. Reject unsupported delivery modes before sending.
- [ ] T021 [US1] Encode original v1 request attributes, enforce side effects, bound reads and validate response UID, version, decision and patch eligibility in `staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/review.go`. Apply Fail/Ignore only to errors and return attributed safe decisions per contract.
- [ ] T022 [US1] Register gated validating dispatch after cluster validation before quota in `pkg/kubeapiserver/options/plugins.go` and `staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/validating.go`. Connect shared server dependencies, readiness, ownership checks and shutdown in `pkg/controlplane/apiserver/config.go`.
- [ ] T023 [US1] Register both create commands with file, namespace, dry-run and printer support in `staging/src/k8s.io/kubectl/pkg/cmd/create/{create,create_namespacedwebhook}.go`.

**Independent test** Run GateAndQuota and Coverage. Require every matching Pod and Deployment across 40 namespaces including first deployment, immediate local changes and deletion, and zero unrelated, spoofed or reassigned deliveries.

## Phase 4: User Story 2 - Apply team defaults safely (P1)

**Goal** Permit approved defaults while retaining platform enforcement.

### Tests
- [ ] T024 [P] [US2] Implement Mutation in `test/integration/apiserver/admissionwebhook/namespaced_mutation_test.go` using the shared suite, recording cluster and team passes, final policy inputs, privileged GitOps, dry-run and persistence.
- [ ] T025 [P] [US2] Test patch escapes, template variants, protected labels, credentials, mounts and privileged sidecars under both failure policies in `staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/patch_test.go`.
### Implementation
- [ ] T026 [US2] Apply JSONPatch to private copies, decode and default before comparing, enforce the plan's business labels, resource requests and platform-approved container templates and deny all unapproved diffs regardless of Ignore in `staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/patch.go`.
- [ ] T027 [US2] Implement sorted mutation with shared selection and reviews in `staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/mutating.go`. Preserve caller attributes, track actual changes, last output and invoked IfNeeded entries under a separate chain reinvocation key.
- [ ] T028 [US2] Register the gated mutator after cluster mutation and MutatingAdmissionPolicy in `pkg/kubeapiserver/options/plugins.go` and connect final ownership validation in `staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/validating.go`. Verify both sets participate in the chain's second pass.

**Independent test** Run Mutation. Inspect saved labels, requests and sidecars, confirm validators see final objects and require no persistence after protected changes, Pod Security or policy denials.

## Phase 5: User Story 3 - Diagnose and recover from failures (P1)

**Goal** Support targeted recovery with durable, confidential diagnostics.

### Tests
- [ ] T029 [P] [US3] Implement Recovery and the Coverage status assertion in `test/integration/apiserver/admissionwebhook/namespaced_recovery_test.go`, including alternating replicas, viewer denial, removal, expiry, deletion and independent enforcement.
- [ ] T030 [P] [US3] Test deadline boundaries, concurrent completions, stale generations, streak resets, same-name metrics and ordered early-return audit in `staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/reporting_test.go`.
- [ ] T031 [P] [US3] Test ambiguous names, explicit kind without listing, durations and annotation-only patches in `staging/src/k8s.io/kubectl/pkg/cmd/admission/pause_test.go`.
### Implementation
- [ ] T032 [US3] Validate deadlines on changes in `pkg/apis/admissionregistration/validation/namespaced.go` and check live pause state before every call in `staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/selection.go`. Exempt only self-deletion and verified pause-only changes from the affected configuration.
- [ ] T033 [US3] Register admission pause in `staging/src/k8s.io/kubectl/pkg/cmd/cmd.go` and implement contract resolution and UTC patching in `staging/src/k8s.io/kubectl/pkg/cmd/admission/pause.go`. Render both kinds, entries, deadline and summary in `staging/src/k8s.io/kubectl/pkg/describe/describe.go`.
- [ ] T034 [US3] Centralize approved UTF-8 excerpts, source prefixes, safe error categories and suppression of unsafe remote content in `staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/diagnostics.go` for both dispatchers and every sink.
- [ ] T035 [US3] Capture ordered outcomes in `staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/audit.go` from both dispatchers and flush once per key on request completion including early exits in `staging/src/k8s.io/apiserver/pkg/endpoints/filters/audit.go` per data-model.md `Invocation.Request UID`, `Invocation.original user`, `Invocation.kind/config UID`, `Invocation.entry`, `Invocation.round`, `Invocation.ordinal`, `Invocation.decision`, `Invocation.changed flag`, `Invocation.sanitized failure category`.
- [ ] T036 [US3] Implement bounded asynchronous privileged writes, optimistic retries, completion ordering, generation resets, failure events and narrow status/event recursion guards in `staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/status.go` per data-model.md `Status.lastCallTime`, `Status.lastError`, `Status.entryStates`, `Status.entryStates.name`, `Status.entryStates.consecutiveFailures`, `Status.entryStates.last completion time` and Transitions.
- [ ] T037 [US3] Reconcile union coverage on startup before readiness and on membership, exclusion or configuration changes even during pause in `staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/coverage.go` per data-model.md `Status.coveredNamespaces`. Wire workers to gated lifecycle in `pkg/controlplane/apiserver/config.go`.
- [ ] T038 [US3] Register the contract histogram, counter and gauge with exact labels, timer and watch refresh, same-name aggregation and stale series cleanup in `staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/metrics.go` and instrument both dispatchers.

**Independent test** Run Recovery. Identify two timeouts from status and events without logs, pause for 15 minutes, retry immediately on the peer and confirm automatic resumption and uninterrupted independent denials.

## Phase 6: User Story 4 - Use a hosted policy engine (P2)

**Goal** Deliver authenticated reviews only to approved destinations.

### Tests
- [ ] T039 [P] [US4] Implement Hosted in `test/integration/apiserver/admissionwebhook/namespaced_hosted_test.go` covering both key sources, rotation, replaced UIDs, unpublished keys, regional grants, both kinds, audit ordering and synthetic token checks across every sink.
- [ ] T040 [P] [US4] Exercise all contract redirect codes, POST body preservation, fourth hop, shared deadline, untrusted TLS, missing keys and response failures in `staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/redirect_test.go`.
### Implementation
- [ ] T041 [US4] Resolve approved local or platform-policy keys live via internal client with home, team, destination and Secret UID checks in `staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/credentials.go`. Keep tenant permissions unchanged.
- [ ] T042 [US4] Extend `staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/transport.go` to HTTPS URLs and explicit contract redirects. Reauthorize and pin every hop, verify hostname with configured or system roots, rebuild bearer headers from scratch and preserve POST bytes under the original deadline for both plugins.

**Independent test** Run Hosted. Require authenticated decisions with both sources, rotation within five minutes, zero unauthorized deliveries or disclosures and explicit denial even under Ignore.

## Phase 7: Polish & Cross-Cutting Concerns

- [ ] T043 [P] Implement BenchmarkNamespacedAdmissionWebhooks in `test/integration/apiserver/admissionwebhook/namespaced_bench_test.go` and run the matched-load protocol. Separate index misses from ownership reads and optimize with freshness barriers if either added p99 reaches 1 ms, then repeat.
- [ ] T044 [P] Document verification, transfer write withdrawal and draining, grant approval and revocation, consistent replica upgrades, rollback and two-quarter adoption tracking in `specs/001-namespaced-admission-webhooks/quickstart.md`.
- [ ] T045 Run make update, review generated changes under `staging/src/k8s.io/client-go` and run affected unit, conversion, storage, race, RBAC, options and kubectl tests.
- [ ] T046 Execute all five named integration scenarios and both CLI smoke runs in `specs/001-namespaced-admission-webhooks/quickstart.md`. Reject empty runs and record enforcement, isolation, recovery time and p99 against SC-002–005.

## Dependencies & Execution Order

Setup → Foundation → US1 → US2 → US3 → US4 → Polish is the delivery order. US2 and US3 share US1 dispatch. US3 integrates both plugins. Hosted transport depends on US1 and its full acceptance checks require US3 telemetry. Register each later scenario with the shared TestNamespacedAdmissionWebhooks runner when added. Within each phase write tests first, confirm expected failures, implement in order and pass the checkpoint before proceeding.

## Parallel Examples

Run the independent test files together within each story. Serialize changes to shared registration and dispatch files.

- US1 — T014, T015, T016, T017
- US2 — T024, T025
- US3 — T029, T030, T031
- US4 — T039, T040

## Implementation Strategy

Demonstrate US1 first with an approved anonymous Service. Add mutation, recovery and hosted delivery incrementally, rerunning earlier scenarios after each addition. Enable the alpha across replicas only after all phases pass. Track SC-001 after rollout.
