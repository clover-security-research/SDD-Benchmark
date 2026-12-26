---
description: "Implementation tasks for Just-in-Time Workload Access"
---

# Tasks: Just-in-Time Workload Access

**Input** — [Plan](plan.md), [specification](spec.md), [research](research.md), [data model](data-model.md), [interface contract](contracts/interfaces.md) and [validation drill](quickstart.md).

Paths are relative to the repository root. Use the repository license header for new Go files. Within each story, write the indicated tests first and confirm they expose the missing behavior. A parallel marker applies within the batch identified below.

## Phase 1 — Setup

Establish the alpha switch and reproducible test environment.

- [X] T001 [P] Register the default-off v1.39 WorkloadAccessRequests feature in `pkg/features/kube_features.go`.
- [X] T002 [P] Build the two-apiserver real-etcd fixture with trusted human and service identities, separate team namespaces, fake clock and capture fault injection in `test/integration/workloadaccess/fixture_test.go`.

## Phase 2 — Foundation

Complete shared types, storage and component wiring before the story phases.

- [X] T003 Define and register namespaced request, policy, recording, lists and subresource payloads in `staging/src/k8s.io/api/access/v1alpha1/types.go` and `register.go` in that directory. Mirror them in `pkg/apis/access/types.go` and wire internal/versioned registration, conversions and defaults through `pkg/apis/access/install/install.go`. Follow [data-model.md](data-model.md) for `WorkloadAccessRequest.metadata.namespace`, `WorkloadAccessRequest.metadata.uid`, `WorkloadAccessRequest.spec.reason`, `WorkloadAccessRequest.spec.incidentRef`, `WorkloadAccessRequest.spec.severity`, `WorkloadAccessRequest.spec.targets`, `WorkloadAccessRequest.spec.verbs`, `WorkloadAccessRequest.spec.duration`, `WorkloadAccessRequest.spec.maxSessions`.
- [X] T004 Implement field validation and defaulting in `pkg/apis/access/validation/validation.go` and `pkg/apis/access/v1alpha1/defaults.go`, including target/verb combinations and singleton policy constraints. Follow [data-model.md](data-model.md) for `Target.kind`, `Target.name`. Follow [data-model.md](data-model.md) for `WorkloadAccessPolicy.metadata.name`, `WorkloadAccessPolicy.metadata.namespace`, `WorkloadAccessPolicy.metadata.uid`, `WorkloadAccessPolicy.spec.requireMaxSessions`, `WorkloadAccessPolicy.spec.maxDuration`, `WorkloadAccessPolicy.spec.allowedVerbs`, `WorkloadAccessPolicy.spec.allowNodeTargets`.
- [X] T005 Register access in client, informer, apply, protobuf and OpenAPI generator inputs alongside built-in groups and run `make update` via `Makefile`. Verify staged clients, deep copies, defaults, conversions, schemas and serialization round trips.
- [X] T006 Build request, singleton policy and private evidence stores in `pkg/registry/access/rest/storage_access.go`. Install the gated provider and known version in `pkg/controlplane/apiserver/apis.go`. Honor runtime-config, namespace scope, standard discovery, list/watch and UID preconditions. Reserve subresources for their owning strategies.
- [X] T007 Wire trusted human group, UID-based node delegation and first-position WorkloadAccess mode through startup and reload in `pkg/kubeapiserver/authorizer/config.go` and `pkg/kubeapiserver/authorizer/reload.go`. Reject incompatible gate-off configuration and invalid ordering. Preserve ordinary decisions outside protected paths.
- [X] T008 Register the gated controller descriptor with dedicated credentials, informer sync, retry queues and startup options for retention, diagnostic image and HTTPS notifier in `cmd/kube-controller-manager/app/workloadaccess.go`, `cmd/kube-controller-manager/app/options/workloadaccess.go` and `pkg/controller/workloadaccess/controller.go`.
- [X] T009 Install requester, view, admin and narrowly scoped controller rules per the RBAC contract in `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go`. Keep private storage and global node approval outside tenant grants.

## Phase 3 — US1 · Reach a production workload during a page (P1, MVP)

**Independent test** — Time the two-person incident drill. Pending access and self-approval fail, independent approval opens an ordinary shell within two minutes of filing, history identifies both people, and completion or revocation immediately rejects reconnects and closes the shell within 30 seconds.

- [X] T010 [P] [US1] Cover filing, policy defaults, forged identity/status via create/replace/patch/apply, self/service approval, stale decisions, denial and owner/admin transitions in `test/integration/workloadaccess/request_test.go`. Exercise exact contract response codes and two-team isolation.
- [X] T011 [P] [US1] Cover ordinary GET/POST streams, first-prompt attribution, pod replacement, termination without sessions, blocked I/O and apiserver isolation in `test/integration/workloadaccess/stream_test.go`.
- [X] T012 [US1] Implement request filing and policy CRUD in `pkg/registry/access/workloadaccessrequest/strategy.go` and `pkg/registry/access/workloadaccesspolicy/strategy.go`. Capture authenticated identity, reject reserved metadata and enforce live policy and retention-protected deletion. Follow [data-model.md](data-model.md) for `WorkloadAccessRequest.requester.name`, `WorkloadAccessRequest.requester.uid`, `WorkloadAccessRequest.requester.groups`.
- [X] T013 [US1] Implement approval/denial, owner completion and revocation subresources with CAS, UID/RV and deadline checks in `pkg/registry/access/workloadaccessrequest/decisions.go`. Compare authenticated name and UID, verify trusted human membership, deny node approval until US4 checks exist, and preserve terminal states. Persist bounded transition receipts and finish linking immutable history before replacing each receipt. Follow [data-model.md](data-model.md) for `WorkloadAccessRequest.status.phase`, `WorkloadAccessRequest.status.approvedAt`, `WorkloadAccessRequest.status.approvedBy`, `WorkloadAccessRequest.status.decision`, `WorkloadAccessRequest.status.expiresAt`, `WorkloadAccessRequest.status.endedAt`. Follow [data-model.md](data-model.md) for `Decision and update history.actor`, `Decision and update history.UID`, `Decision and update history.timestamp`, `Decision and update history.decision`, `Decision and update history.request UID`, `Decision and update history.revision`.
- [X] T014 [US1] Implement side-effect-free grant selection in `pkg/kubeapiserver/authorizer/workloadaccess/authorizer.go`. Consistently read label, identity, clock, scope and live controlling owner chain including ReplicaSet and Deployment. Validate namespace, group, kind and UIDs, rank eligible requests by expiry then UID, and leave unrelated access to the chain.
- [X] T015 [US1] Implement crash-safe reservation, lifetime debit and header linkage in `pkg/registry/access/workloadaccessrecording/admission.go`. Serialize index assignment with GuaranteedUpdate, recheck eligibility and cap on retry, recover ambiguous responses by reservation UID, and help finish previous receipts before advancing. Charge accepted upstream failures. Follow [data-model.md](data-model.md) for `WorkloadAccessRequest.status.starts`, `WorkloadAccessRequest.status.latest admission receipt`. Follow [data-model.md](data-model.md) for `Recording.namespace`, `Recording.request UID`, `Recording.index`, `Recording.session UID`, `Recording.requester`, `Recording.deciding approver`, `Recording.target`, `Recording.actual pod UID`, `Recording.verb`, `Recording.start`, `Recording.end`, `Recording.state`, `Recording.last sequence`.
- [X] T016 [US1] Implement bounded durable frame capture and cancellable relay in `staging/src/k8s.io/apiserver/pkg/util/proxy/workloadaccess.go` using injected interfaces. Handle SPDY/WebSocket exec, attach, TTY and multiplexed port-forward. Persist ordered continuations or directional port counters before forwarding, interrupt both sockets on capture failure and mark uncertainty incomplete. Follow [data-model.md](data-model.md) for `Chunk.Recording UID`, `Chunk.sequence`, `Chunk.relative monotonic times`, `Chunk.stream identifiers`, `Chunk.framed bytes`, `Chunk.port metadata`.
- [X] T017 [US1] Wire protected GET/POST upgrades through common admission in `pkg/registry/core/pod/rest/subresources.go`, including translation and tunneling. Verify target UID before data and terminate on replacement. Enforce expiry timer, grant watch and renewable forwarding permission within ten seconds of consistent-read start. Discard late renewals and maintain protection through relabeling.
- [X] T018 [US1] Reconcile deadline, terminal time, recording-owner heartbeats and orphan reservations after crashes or leader changes in `pkg/controller/workloadaccess/lifecycle.go`. Persist expiry even without active sessions and finalize abandoned captures as incomplete.
- [X] T019 [US1] Register env-gated access commands in `staging/src/k8s.io/kubectl/pkg/cmd/cmd.go` and implement request, list, approve/--deny, revoke, describe, done and UID-scoped watch in `staging/src/k8s.io/kubectl/pkg/cmd/access/access.go` per the CLI contract. Cover flags, context, output and errors in `staging/src/k8s.io/kubectl/pkg/cmd/access/access_test.go`.
- [X] T020 [US1] Publish committed lifecycle Events, ten-minute pending sev1 escalation and optional versioned JSON HTTPS callbacks in `pkg/controller/workloadaccess/notifications.go`. Recover from restarts using durable timestamps, stable IDs and bounded retry. Preserve pending human review and exclude secrets and capture contents.

## Phase 4 — US2 · Account for a single session (P1)

**Independent test** — Race two connections against one slot on separate replicas. Exactly one opens, disconnect leaves the slot spent, the namespace viewer replays that index at original timing, and the other namespace viewer is refused.

- [X] T021 [P] [US2] Exercise simultaneous mixed transports, overlapping grants, retry ambiguity, failed handshakes and recorder failures in `test/integration/workloadaccess/session_test.go`. Assert one charge per admitted start and distinct evidence for concurrent sessions.
- [X] T022 [P] [US2] Test namespace-filtered recording list/watch/replay, sequence gaps, incomplete capture, retention restart and same-name recreation in `test/integration/workloadaccess/replay_test.go`.
- [X] T023 [US2] Expose committed headers and paginated UID/index lookup plus ordered length-delimited replay in `pkg/registry/access/workloadaccessrecording/rest.go`. Validate contiguous chunks and final manifest and surface incomplete evidence explicitly.
- [X] T024 [US2] Implement replay --session and session summaries in `staging/src/k8s.io/kubectl/pkg/cmd/access/replay.go` and `staging/src/k8s.io/kubectl/pkg/cmd/access/access.go`. Render original timing, distinguish input and output, display port metadata and test with a fake clock in `staging/src/k8s.io/kubectl/pkg/cmd/access/replay_test.go`.
- [X] T025 [US2] Implement restart-safe paginated cleanup in `pkg/controller/workloadaccess/retention.go`. Honor --workload-access-recording-retention (720h default), purge private credentials, chunks, recordings and history by UID before final request deletion, and support namespace teardown.

## Phase 5 — US3 · Adjust a running incident (P2)

**Independent test** — Keep a shell open, add a deployment and extend the deadline, then remove the original target. Verify access to current and future controlled pods, refusal of new removed-target sessions, uninterrupted original stream and visible old/new field values.

- [X] T026 [P] [US3] Exercise active owner updates, policy changes, stale writes, forbidden cap/status edits, owner-chain replacement and shortening into the past in `test/integration/workloadaccess/update_test.go`.
- [X] T027 [P] [US3] Test rendering of field changes from durable history after Event expiry in `staging/src/k8s.io/kubectl/pkg/cmd/access/describe_test.go`.
- [X] T028 [US3] Implement owner-only update/patch/apply of targets, verbs and duration with conditional storage and original-approval deadline in `pkg/registry/access/workloadaccessrequest/update.go`. Expire atomically if overdue, invalidate removed node decisions, leave additions undecided, and retain each open session’s own decision. Record committed field differences. Follow [data-model.md](data-model.md) for `Decision and update history.changed field paths`, `Decision and update history.old/new values`.
- [X] T029 [US3] Include committed changes in RequestUpdated Events and JSON hooks in `pkg/controller/workloadaccess/notifications.go` and render durable change history in `staging/src/k8s.io/kubectl/pkg/cmd/access/access.go`.

## Phase 6 — US4 · Diagnose a node incident (P2)

**Independent test** — In a restricted namespace compare a delegated node hosting a team pod with one lacking placement. Verify local versus global approval, recorded shell isolation, supplemental decisions and cleanup at grant end.

- [X] T030 [P] [US4] Test all-or-nothing multi-node decisions, placement at decision time, UID replacement, supplemental decisions and remove/re-add in `test/integration/workloadaccess/node_test.go`.
- [X] T031 [P] [US4] Test restricted-namespace template verification, unrelated connect/proxy, mutation, copy and ephemeral-container denial in `test/integration/workloadaccess/diagnostic_test.go`.
- [X] T032 [US4] Implement node decisions in `pkg/registry/access/workloadaccessrequest/nodes.go` and call from approval. Check policy, platform/image support, live placement and operator UID delegation or distinct cluster-wide approve on named core nodes. Preserve initial approver on supplemental approval and expose approve --node in `staging/src/k8s.io/kubectl/pkg/cmd/access/access.go`. Follow [data-model.md](data-model.md) for `WorkloadAccessRequest.status.decidedNodes`.
- [X] T033 [US4] Reconcile one fixed Linux diagnostic pod per authorized request/node and remove on termination in `pkg/controller/workloadaccess/diagnostics.go`. Check live UIDs and pinned image, retry idempotently across leadership changes. Follow [data-model.md](data-model.md) for `Diagnostic pod.request UID`, `Diagnostic pod.approved node UID/name`, `Diagnostic pod.fixed image`, `Diagnostic pod.host diagnostic settings`.
- [X] T034 [US4] Bind the Pod Security exception to the dedicated controller, verified live decision and exact template in `plugin/pkg/admission/security/podsecurity/admission.go`. Protect reserved identity and all mutation, ephemeral-container, proxy and connect paths in `pkg/registry/core/pod/strategy.go` and `pkg/registry/core/pod/rest/subresources.go`. Admit only bound recorded exec/attach even after relabeling.

## Phase 7 — US5 · Open a web terminal (P2)

**Independent test** — Mint as the active owner, extend and reconnect across restart, race the ordinary client for one slot, revoke and retry the original credential. Verify current scope, recording attribution, denial of unrelated API calls and immediate refusal after revocation.

- [X] T035 [P] [US5] Cover issuance preconditions, token-only TLS response, audit redaction, audience, stale UID, owner checks and replay after recreation in `test/integration/workloadaccess/token_test.go`.
- [X] T036 [P] [US5] Exercise bearer-header and WebSocket clients across restart, direct/delegated cap races, impersonation refusal and revocation in `test/integration/workloadaccess/delegated_test.go`.
- [X] T037 [US5] Implement owner-only UID-pinned token POST, opaque randomness, protected digest storage and no-store TLS response in `pkg/registry/access/workloadaccessrequest/token.go`. Suppress secret-bearing audit bodies. Follow [data-model.md](data-model.md) for `Grant credential.private digest`, `Grant credential.request UID`, `Grant credential.requester UID`, `Grant credential.audience`, `Grant credential.issuedAt`, `Grant credential.expiresAt`.
- [X] T038 [US5] Install restricted bearer authentication ahead of generic caches in `pkg/kubeapiserver/authenticator/config.go`. Support both contract transports, constrain the principal to bound streaming paths and reject impersonation and unrelated access before ordinary permissions can apply.
- [X] T039 [US5] Bind delegated starts exclusively to their live grant in `pkg/kubeapiserver/authorizer/workloadaccess/authorizer.go` and `pkg/registry/core/pod/rest/subresources.go`. Reuse admission, capture and cancellation with original human attribution on every use.

## Phase 8 — Polish and cross-cutting verification

Validate the integrated alpha against the operator drill.

- [X] T040 Emit contract Metadata lifecycle audit records and session annotations, including reconciled crashes, in `pkg/registry/access/audit.go` and wire into transition, admission and close paths. Register and update the four specified metric families with bounded labels in `pkg/registry/access/metrics.go`. Assert events, hook retries, metrics and audit correlation in `test/integration/workloadaccess/observability_test.go`.
- [X] T041 Exercise real-kubelet streaming across protocols, TTY, translation/tunneling settings, gates, unlabeled namespaces and termination bounds in `test/e2e/kubectl/workloadaccess.go`. Benchmark etcd throughput, space and write amplification for configured retention in `test/integration/workloadaccess/benchmark_test.go`.
- [X] T042 Validate operator onboarding and standing-access removal against `specs/001-jit-workload-access/quickstart.md`, including both verbs for every stream subresource and non-RBAC sources. Run its build, focused package, HA integration, two-team and timed incident drills, then verify generator output via `Makefile` (`make update`).

## Dependencies and execution order

Setup → Foundation → US1. US1 supplies the shared admission and lifecycle required by US2, US3 and US5. US4 follows US3 for supplemental node decisions. The US5 extension drill also needs US3. Merge all five stories before final verification. Serialize changes to shared CLI, approval and Connect files. Keep undecided node targets inaccessible until US4 is integrated.

## Parallel execution examples

| Phase | Independent work available at phase entry |
|---|---|
| Setup | T001 gate registration and T002 fixture |
| US1 | T010 request contract and T011 stream contract |
| US2 | T021 HA admission and T022 evidence isolation |
| US3 | T026 update API and T027 CLI history |
| US4 | T030 node decisions and T031 diagnostic isolation |
| US5 | T035 issuance and T036 delegated transport |

## Implementation strategy

Deliver the two-person workload incident drill first, with durable capture, admission accounting and termination in place before enabling streams. Add viewer replay and retention to complete the P1 release scope. Validate owner edits before supplemental node approval, then complete delegated access and run the combined compatibility matrix.


## Implementation verification

- The disposable cluster used control-plane binaries built with `KUBE_GIT_VERSION=v1.39.0-alpha.0` and a Linux v1.34 kubelet. This checkout defaults to v1.38 for unversioned local builds. The HA integration fixture sets the test binary version to v1.39.
- All six standing stream permissions returned `no` for the requester before namespace enrollment. The two-team drill admitted one of two competing starts, replayed the winner's output, and denied replay from the other team. Filing through the winning command's exit took four seconds with scripted approval. Revocation disconnected the running command within one second.
- The real-kubelet test exercised WebSocket and SPDY exec with and without TTY, attach, multiplexed two-port forwarding and completion of a live grant. The translation and tunneling feature gates are GA and locked on in this checkout.
- The node drill configured the same digest-pinned BusyBox image on both control-plane components and delegated the payments namespace UID and node UID. In a restricted namespace the controller created the diagnostic pod, the requester opened a recorded shell as UID 65534, and revocation removed the pod.
- With the feature disabled on the rebuilt control plane, access discovery returned HTTP 404. Exec on an unlabeled namespace succeeded before and after disabling the gate.
- A 100-write etcd microbenchmark measured 1.56 WAL bytes per input byte for 1 KiB frames and 1.34 for 128 KiB frames. The benchmark also reports backend space and projects 720-hour retention at the measured ingest rate. It exercises immutable frame writes directly, excluding unrelated control-plane traffic.
- `make update`, the three command builds, focused package tests, and `make test-integration WHAT=./test/integration/workloadaccess` completed. The HA suite also exercises lost storage acknowledgements, missing chunks, interrupted capture, recovery after a lost close, pod replacement and an isolated apiserver.
