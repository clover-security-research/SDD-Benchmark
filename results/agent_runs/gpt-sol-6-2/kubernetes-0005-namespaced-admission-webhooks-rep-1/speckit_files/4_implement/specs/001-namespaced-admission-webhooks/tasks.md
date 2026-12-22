---
description: "Implementation tasks for Namespaced Admission Webhooks"
---

# Tasks for Namespaced Admission Webhooks

Use [spec.md](spec.md), [plan.md](plan.md), [data-model.md](data-model.md), [research.md](research.md), [the interface contract](contracts/interfaces.md), and [quickstart.md](quickstart.md). Paths in task descriptions are repository-relative except links to the feature design documents. Data-model references use the entity names and field labels in the model table.

## Phase 1 — Setup

- [X] T001 Set up local etcd with `hack/install-etcd.sh` and establish the enabled and disabled API server fixture with readiness checks and local TLS endpoints in `test/integration/apiserver/admissionwebhook/namespaced_test.go` using [quickstart.md](quickstart.md).

## Phase 2 — Shared API, policy and storage

- [X] T002 [P] Register the default-off alpha feature using this checkout's feature-version conventions in `pkg/features/kube_features.go`.
- [X] T003 [P] Define both versioned kinds and lists, internal counterparts, conversions, scheme registration and defaulting in `staging/src/k8s.io/api/admissionregistration/v1alpha1/types.go`, `staging/src/k8s.io/api/admissionregistration/v1alpha1/register.go`, `pkg/apis/admissionregistration/types.go`, `pkg/apis/admissionregistration/register.go` and `pkg/apis/admissionregistration/v1alpha1/defaults.go`. Implement the fields and defaults for [data-model.md](data-model.md) `Webhook entry.scope`, `Webhook entry.timeout`, `Webhook entry.failure policy`, `Webhook entry.optional bearer Secret reference`, and `Configuration status.coveredNamespaceCount`, `Configuration status.lastCallTime` and `Configuration status.lastError`.
- [X] T004 [P] Define and validate the versioned AdmissionConfiguration payload and atomically publish reloads in `staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/policy.go` and `staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/config/v1alpha1/types.go`. Implement [data-model.md](data-model.md) `Operator policy.Membership label key and authorized writers`, `Operator policy.exclusions`, `Operator policy.permitted Namespace metadata keys and protected workload fields`, `Operator policy.destination allow rules`, `Operator policy.credential grants` and `Operator policy.combined quota limit`. Match a namespace or trusted team to canonical HTTPS URL or Service destinations and exact destination-bound Secret coordinates.
- [X] T005 [P] Add namespace admin writes, view reads including status, and separate status/event publisher permissions in `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go` and `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/controller_policy.go`. Cover the default edit boundary in `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy_test.go`.
- [X] T006 Implement native configuration validation and write-time destination and grant admission against current policy in `pkg/apis/admissionregistration/validation/validation.go` and `plugin/pkg/admission/namespacedwebhookconfig/admission.go` after T003–T004. Implement [data-model.md](data-model.md) `Validating or mutating configuration.ordered webhook entries`, `Webhook entry.Standard client config`, `Webhook entry.rules`, `Webhook entry.object selector`, `Webhook entry.match conditions`, `Webhook entry.failure policy`, `Webhook entry.timeout`, `Webhook entry.side effects`, `Webhook entry.review versions`, `Webhook entry.scope`, `Webhook entry.optional bearer Secret reference` and `Webhook entry.reinvocation policy`. Reject the standard namespace selector.
- [X] T007 Add namespace-scoped REST resources, status isolation, discovery aliases and gate/runtime-config serving in `pkg/registry/admissionregistration/namespacedwebhookconfiguration/storage.go`, `pkg/registry/admissionregistration/namespacedwebhookconfiguration/strategy.go` and `pkg/registry/admissionregistration/rest/storage_apiserver.go` after T002 and T006. Enforce [data-model.md](data-model.md) `Validating or mutating configuration.Namespace/name/UID`, `Validating or mutating configuration.resource version`, `Validating or mutating configuration.metadata` and `Validating or mutating configuration.status` through native storage and authorization. Preserve stored objects and the codec across gate changes.
- [X] T008 Implement a shared ResourceQuota charge across both kinds in `pkg/quota/v1/evaluator/core/registry.go` and `pkg/quota/v1/evaluator/core/namespaced_webhooks.go`, provision and reconcile platform-owned quota for eligible existing and new namespaces in `pkg/controller/resourcequota/namespaced_webhooks.go`, and wire the controller in `cmd/kube-controller-manager/app/core.go`. Enforce [data-model.md](data-model.md) `Operator policy.combined quota limit` and `Validating or mutating configuration.Namespace/name/UID` at creation in `plugin/pkg/admission/namespacedwebhookconfig/admission.go` and register the write guard in `pkg/kubeapiserver/options/plugins.go`. Require enforcement readiness before creates, count paused configurations, protect managed quota against tenant changes, and reconcile deletions and lowered limits.
- [X] T009 Regenerate API artifacts, clients, informers and listers via `make update` from `Makefile` and use the generated configuration watches in `pkg/controlplane/apiserver/admission/namespaced_webhooks.go`. Wire policy, readiness and membership lookup injection, with a gate/runtime-config check for dispatch. Implement trusted reads and exclusions for [data-model.md](data-model.md) `Namespace membership.Namespace identity`, `Namespace membership.trusted team label` and `Namespace membership.exclusion flag` in `staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/membership.go`.

## Phase 3 — US1 Enforce a team's admission rules (P1)

**Goal** — Namespace admins can register local validators and mutators.

**Independent test** — Submit matching developer and controller requests inside and outside coverage. Verify platform mutation precedes team mutation, final validation sees the resulting object, denials identify the webhook, and outside requests produce zero calls.

- [X] T010 [P] [US1] Add API and alias contract cases for both kinds, status isolation, admin/edit/view access, excluded owners and concurrent combined quota across two API servers in `test/integration/apiserver/admissionwebhook/namespaced_api_test.go`.
- [X] T011 [P] [US1] Add local enforcement and v1 review contract cases for matching, selectors/CEL, original requester and request fields, dry-run, reinvocation, deterministic order, explicit denial and zero outside calls in `test/integration/apiserver/admissionwebhook/namespaced_local_test.go`.
- [X] T012 [US1] Implement ready snapshots and namespace indexing with a cheap uncovered path in `staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/source.go`. Skip excluded namespaces, configuration writes and unsupported cluster-scoped requests.
- [X] T013 [US1] Implement the initial authorized single-hop HTTPS and Service transport, canonical destination and effective egress checks, CA/system trust and total call deadline in `staging/src/k8s.io/apiserver/pkg/util/webhook/namespaced_client.go`. Use normal TLS and Service resolution with no ambient authentication or platform loopback shortcut. Reject redirects and credential-bearing calls prior to transmission until T022 provides their authorization path.
- [X] T014 [US1] Reuse standard webhook matching, conversion, v1 request/response and JSON Patch handling in `staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/dispatch.go`. Enforce workload protection after every patch, preserve requester and side-effect semantics, distinguish explicit denials from Fail/Ignore call failures, and return bounded diagnostics. Implement [data-model.md](data-model.md) `Dispatch outcome.Configuration namespace/name`, `Dispatch outcome.entry name`, `Dispatch outcome.duration`, `Dispatch outcome.allow/deny`, `Dispatch outcome.mutation indicator`, `Dispatch outcome.failure category` and `Dispatch outcome.optional HTTP status`.
- [X] T015 [US1] Register and order team dispatch in `pkg/kubeapiserver/options/plugins.go` and `pkg/controlplane/apiserver/admission/namespaced_webhooks.go` after T012–T014. Run team mutation after initial platform mutation with separate reinvocation state. Preserve final built-in and platform validation, and run team validation after platform validation and before quota. Order serial dispatch by name, owner namespace and entry position.

## Phase 4 — US2 Cover a team's namespaces from one configuration (P1)

**Goal** — A single configuration covers trusted team membership and can stamp approved Namespace metadata.

**Independent test** — Provision a matching Namespace and immediately submit its first workload. Verify CREATE and workload coverage, old-membership routing on UPDATE, and enforcement of membership and metadata protections.

- [X] T016 [P] [US2] Add trusted CREATE, first workload, authorized and unauthorized reassignment, 40-namespace coverage, empty membership, exclusion and protected patch cases in `test/integration/apiserver/admissionwebhook/namespaced_team_test.go`.
- [X] T017 [P] [US2] Add trusted team indexing and Namespace target coverage to `staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/source.go` after T015. Use [data-model.md](data-model.md) `Namespace membership.trusted team label` and `Namespace membership.exclusion flag` for owner and target eligibility and use fresh membership when informer state cannot establish freshness.
- [X] T018 [P] [US2] Implement original-requester membership authorization, old-versus-proposed membership selection, final membership recheck, and the post-conversion Namespace patch allowlist with hard protections in `staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/membership.go`. Apply [data-model.md](data-model.md) `Namespace membership.trusted team label`, `Operator policy.Membership label key and authorized writers` and `Operator policy.permitted Namespace metadata keys and protected workload fields`.
- [X] T019 [US2] Wire T017–T018 into `staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/dispatch.go` and `pkg/controlplane/apiserver/admission/namespaced_webhooks.go`. Run membership checks before team dispatch and on the final object, and retain platform authority over direct edits and resulting Namespace objects.

## Phase 5 — US3 Use a hosted policy service (P2)

**Goal** — Approved hosted destinations receive reviews and explicitly delegated credentials.

**Independent test** — Verify authenticated v1 delivery, reject a configuration lacking its destination-bound grant, and verify an unapproved redirect target receives zero reviews and credentials.

- [X] T020 [P] [US3] Add hosted transport contract cases for cross-namespace Service references, TLS, method-preserving redirects and limits, unauthorized hops, missing or revoked grants, rotation, malformed reviews and diagnostic redaction in `test/integration/apiserver/admissionwebhook/namespaced_hosted_test.go`.
- [X] T021 [P] [US3] Implement the internal Secret reader, bounded refresh cache and change invalidation in `staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/credentials.go`. Resolve [data-model.md](data-model.md) `Webhook entry.optional bearer Secret reference` under independently checked `Operator policy.credential grants`, using a refresh bound of five minutes.
- [X] T022 [US3] Wire T021 into `pkg/controlplane/apiserver/admission/namespaced_webhooks.go` and extend `staging/src/k8s.io/apiserver/pkg/util/webhook/namespaced_client.go` to authorize the current policy on connection and each of up to three method-preserving HTTPS redirects. Apply [data-model.md](data-model.md) `Operator policy.destination allow rules` and `Operator policy.credential grants` before forwarding the POST, and carry one deadline through all hops.

## Phase 6 — US4 Diagnose and recover from an outage (P2)

**Goal** — Authorized on-call staff can identify and temporarily pause an unhealthy configuration.

**Independent test** — Time out a fail-closed configuration, inspect the identified error, and pause it as admin. Verify another platform denial still applies, edit-only access is denied, and the configuration resumes after expiry.

- [X] T023 [P] [US4] Add timeout, recovery write, pause expiry, platform denial, audit attribution and safe status integration cases in `test/integration/apiserver/admissionwebhook/namespaced_recovery_test.go`.
- [X] T024 [P] [US4] Add pause and describe CLI contract cases for explicit namespace, duration, kind collision, short aliases, stale updates and safe output in `staging/src/k8s.io/kubectl/pkg/cmd/admission/pause_test.go` and `staging/src/k8s.io/kubectl/pkg/describe/namespaced_webhooks_test.go`.
- [X] T025 [P] [US4] Validate changed pause values and preserve unchanged expired values in `pkg/apis/admissionregistration/validation/validation.go` and `pkg/registry/admissionregistration/namespacedwebhookconfiguration/strategy.go`. Implement dispatch suppression and request-time expiry in `staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/source.go` for [data-model.md](data-model.md) `Pause.metadata.annotations["admission.k8s.io/paused-until"]` and `Validating or mutating configuration.pause annotation`.
- [X] T026 [P] [US4] Implement asynchronous coalesced status reconciliation and rate-limited failure/timeout events in `pkg/controller/admissionregistration/namespacedwebhookstatus/controller.go`. Count distinct eligible coverage even during pause and implement [data-model.md](data-model.md) `Configuration status.coveredNamespaceCount`, `Configuration status.lastCallTime`, `Configuration status.lastError` including category, timestamp, HTTP status and safe message, and `Dispatch outcome.failure category`. Merge by timestamp with resource-version retries and UID checks.
- [X] T027 [P] [US4] Implement the namespace-qualified conditional patch and resource disambiguation in `staging/src/k8s.io/kubectl/pkg/cmd/admission/pause.go`, register it in `staging/src/k8s.io/kubectl/pkg/cmd/cmd.go`, and register safe settings/status descriptions in `staging/src/k8s.io/kubectl/pkg/describe/describe.go`. Verify manifest creation through the existing generic create path in `staging/src/k8s.io/kubectl/pkg/cmd/create/create.go`.
- [X] T028 [US4] Wire dispatch observations, pause gauges, metric series cleanup, status publishing and per-invocation audit annotations in `staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/dispatch.go`, `staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/metrics.go` and `pkg/controlplane/apiserver/admission/namespaced_webhooks.go` after T025–T026. Implement [data-model.md](data-model.md) `Dispatch outcome.phase`, `Dispatch outcome.invocation sequence`, `Dispatch outcome.duration`, `Dispatch outcome.allow/deny` and `Dispatch outcome.mutation indicator` with required metric dimensions and safe audit attribution preserving the original requester.

## Phase 7 — Verification across stories

- [X] T029 [P] Verify default-off serving, disable/re-enable against existing storage and API runtime-config behavior in `test/integration/apiserver/admissionwebhook/namespaced_gate_test.go`.
- [X] T030 [P] Implement and run the representative enabled/disabled uncovered-namespace latency comparison in `test/integration/apiserver/admissionwebhook/namespaced_latency_test.go`, recording the warmed-up p99 delta against the 1 ms target.
- [X] T031 Run the unit and integration commands and contract checks in `specs/001-namespaced-admission-webhooks/quickstart.md` after T029–T030. Confirm generated artifacts are current via `Makefile` and retain the proposed v1.39/v1.41 milestones and design-partner outcome measures in `specs/001-namespaced-admission-webhooks/spec.md`.

## Dependencies and execution order

`Setup → Shared API, policy and storage → US1 → US2 → US3 → US4 → Verification`

US2 extends US1 dispatch. US3 extends its transport and uses trusted team membership for grant subjects. US4 reports distinct coverage across scopes and observes dispatch outcomes. Each story has a separate acceptance fixture and can be verified without exercising later stories. Within each story, write the contract cases first, check that the missing behavior causes them to fail, then run them again after implementation.

## Parallel execution examples

- Foundation — T002, T003, T004 and T005 touch separate files.
- US1 — T010 and T011 cover API and dispatch contracts in separate files.
- US2 — After T016, T017 and T018 can proceed in separate files before T019.
- US3 — After T020 establishes the hosted contract, build the T021 credential cache while preparing the T022 transport changes in separate files. Wire the reader into transport only after T021.
- US4 — T023 and T024 cover server and CLI contracts separately. T025, T026 and T027 can proceed in parallel afterward.

## Implementation strategy

Complete setup, foundation and US1 for the MVP, then demonstrate local enforcement with the US1 fixture. Add team coverage, hosted credential support and recovery in order, validating each increment before moving on. Run the gate lifecycle and latency checks after all four stories are complete.
