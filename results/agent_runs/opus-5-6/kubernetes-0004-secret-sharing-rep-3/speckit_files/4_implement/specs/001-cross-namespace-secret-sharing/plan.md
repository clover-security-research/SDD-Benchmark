# Implementation Plan: Cross-Namespace Secret Sharing

**Branch**: `001-cross-namespace-secret-sharing` | **Date**: 2026-12-26 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-cross-namespace-secret-sharing/spec.md`

## Summary

Owners publish a Secret with a `SecretExport`; consuming namespaces take a synced copy with a `SecretImport`, or accept
pushed copies. The work is a new built-in alpha API group, `sharing.k8s.io/v1alpha1`, and a `secret-sharing-controller` in
kube-controller-manager, both behind the `CrossNamespaceSecretSharing` gate. Peer clusters are reached through a
`secretexports/shareddata` subresource.

Four decisions carry most of the security properties ([research.md](./research.md)):

1. **Permission checks live in the storage layer**, where they cannot be disabled and see the object after webhooks (R2).
2. **Every write is preceded by live reads in a fixed order**, source Secret first and export last. A value rotated after a
   consumer was removed can then never reach it, whatever the cache lag (R5).
3. **Push needs a cluster-scoped `push` verb**, so a wildcard Role in one namespace does not confer it (R2).
4. **A peer is one ServiceAccount, not an issuer.** The operator's authentication rule and the endpoint both check it (R12).

## Technical Context

**Language/Version**: Go 1.27 (`go.mod`)

**Primary Dependencies**: Existing in-tree libraries only: `k8s.io/apiserver` generic registry, `client-go` informers and
workqueues, `component-base` feature gates and metrics, `net/http` for peers. No new modules.

**Storage**: etcd through the generic registry, for `secretexports` and `secretimports`. `SharedDataRequest` is not stored.

**Testing**: Go unit tests, `test/declarative_validation`, `test/integration` (real kube-apiserver, controller and etcd),
`test/e2e/auth`, `test/cmd` for kubectl

**Target Platform**: Kubernetes control plane on Linux; kubectl on all supported platforms

**Project Type**: Built-in API, controller and CLI in the existing monorepo

**Performance Goals**: Rotation p99 60 s locally and 2 min for remote consumers; 5,000 consumers of one export within 2 min

**Constraints**: Alpha, off by default. Export object under etcd's 1.5 MB limit with 5,000 consumers. No Secret values
outside Secret/ConfigMap data and the shared-data response. No waiting on peers in local sync.

**Scale/Scope**: 5,000 consuming namespaces per export; two persisted kinds, one virtual kind, one controller, one operator
configuration file, two `kubectl create` commands and two describers

No unresolved clarifications remain.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template and defines no principles. The repository's `AGENTS.md` is
used as the gate instead.

| Gate (AGENTS.md) | Before research | After design |
|---|---|---|
| Generated files only through `make update` | Pass | Pass. Listed separately below |
| No hand edits to go.mod or go.work | Pass | Pass. No new dependencies |
| Staging is the source of truth; never import `k8s.io/kubernetes` from it | Pass | Pass. Only API types, clients and kubectl are in staging |
| License header on every `.go` file | Pass | Pass |
| Focused and reviewable | At risk: large feature | Pass with the slicing below |
| Relevant tests, no coverage padding | Pass | Pass. Tests follow requirements |
| Actionable error messages | Pass | Pass. Messages are part of the contract |
| Package names: lowercase, single word, match directory | Pass | Pass |

No violations, so there is no Complexity Tracking section.

## Project Structure

### Documentation (this feature)

```text
specs/001-cross-namespace-secret-sharing/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── api.md                       # types, rejections, shared-data endpoint, roles
│   ├── configuration.md             # flags, config file, peer authentication, audit
│   └── cli-and-observability.md     # kubectl, events, metrics
├── docs/guide.md                    # created during implementation: draft for kubernetes/website
└── tasks.md                         # created by /speckit-tasks
```

### Source Code (repository root)

New files:

```text
staging/src/k8s.io/api/sharing/v1alpha1/            # doc.go, register.go, types.go
staging/src/k8s.io/kubectl/pkg/cmd/create/          # create_secretexport.go, create_secretimport.go, tests

pkg/apis/sharing/                                   # internal types; install/, v1alpha1/, validation/
pkg/registry/sharing/
├── rest/                                           # RESTStorageProvider
├── secretexport/                                   # strategy.go, storage/, storage/policybased/
│   └── storage/shareddata.go                       # endpoint and coalescing status recorder
└── secretimport/                                   # strategy.go, storage/, storage/policybased/

pkg/secretsharing/                                  # shared by apiserver and controller
├── policy/                                         # pure authorization function
├── payload/                                        # key selection, renaming, type and ConfigMap encoding
└── apis/config/                                    # SecretSharingConfiguration; v1alpha1/, validation/, load

pkg/controller/secretsharing/
├── controller.go                                   # informers, indexes, queues, workers
├── snapshot.go                                     # batched, ordered live reads (R5)
├── import.go  push.go  remote.go
├── copies.go                                       # create, update, adopt, release, conflicts
├── status.go                                       # conditions, coalesced export status, events
├── peer/                                           # HTTP client, token source, failure categories
├── metrics/
└── config/                                         # KCM component configuration; v1alpha1/

cmd/kube-controller-manager/app/sharing.go
cmd/kube-controller-manager/app/options/secretsharingcontroller.go

test/declarative_validation/sharing/{secretexport,secretimport}/
test/integration/secretsharing/                     # with testdata/peer-authentication.yaml
test/e2e/auth/secret_sharing.go
```

Existing files to edit:

| File | Change |
|---|---|
| `pkg/features/kube_features.go` | Gate, version entry, empty dependency entry |
| `pkg/controlplane/instance.go`, `import_known_versions.go` | Storage provider, alpha group disabled by default, policy in `Extra` |
| `cmd/kube-apiserver/app/options/{options,validation}.go`, `app/server.go` | `--secret-sharing-config-file` |
| `cmd/kube-apiserver/app/aggregator.go` | Group priority 15600 |
| `pkg/kubeapiserver/default_storage_factory_builder.go` | Storage versions |
| `cmd/kube-controller-manager/names/controller_names.go`, `app/controller_descriptor.go`, `app/import_known_versions.go`, `app/options/options.go`, `app/controllermanager_test.go` | Register the controller and its options |
| `pkg/controller/apis/config/{types.go,v1alpha1/defaults.go}`, `staging/src/k8s.io/kube-controller-manager/config/v1alpha1/types.go` | Component configuration |
| `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/{policy,controller_policy}.go` and feature-gate testdata | Roles from [contracts/api.md](./contracts/api.md) |
| `pkg/printers/internalversion/{printers,import_known_versions}.go` | `kubectl get` columns |
| `staging/src/k8s.io/kubectl/pkg/cmd/create/create.go`, `pkg/describe/describe.go` | Commands and describers |
| `hack/lib/init.sh`, `pkg/api/testing/install.go`, `pkg/kubectl/cmd/convert/import_known_versions.go`, `staging/src/k8s.io/api/roundtrip_test.go` | Group registration |
| `test/integration/etcd/data.go`, `test/cmd/create.sh` | Fixtures |
| `cluster/gce/gci/configure-helper.sh` | Audit rule for `secretexports/shareddata` |

Generated by `make update`, never by hand: deepcopy, conversion, defaults, validations, protobuf, client-go clients,
informers, listers and apply configurations, `api/openapi-spec`, `api/discovery`, API testdata, feature lists.

**Structure Decision**: Mirror the `lifecycle.k8s.io` group. The one addition is `pkg/secretsharing`, because the apiserver
and controller must reach the same authorization decision and duplicated logic there would be a security bug.

## Design

### API server

- The storage wrappers run the permission checks, set `status.exportUID`, and refuse received copies and token Secrets.
  Field and cross-field rules use declarative tags where they exist, handwritten validation otherwise.
- `kube-apiserver` uses the loopback client for live Secret and Namespace reads, as `resourcerest` does for namespaces.
- The endpoint checks the peer identity first, then follows R5's read order, then queues a consumer status update.

### Controller

- Queues: local copies (imports and push targets), one queue per peer, export status, import status. A slow peer or a busy
  status queue cannot hold up local copies.
- Indexes: exports by source Secret, imports by export and by target, copies by manager UID. Handlers enqueue on changes to
  Secrets, ConfigMaps, exports, imports and namespace labels or phase; a 10-minute resync backs this up.
- Informer caches decide only whether a write *might* be needed. Copies that already match cost no live reads.
- One bad target affects only its own queue item. Retries back off per item.
- `Adopted` is recorded after the update succeeds, once per object UID.

### Requirement coverage

| Requirements | Where | Main proof |
|---|---|---|
| FR-001 to 005, 007 | Export validation, storage wrapper, `policy` | Unit, integration |
| FR-006, 036 to 039 | `status.go`, endpoint recorder, metrics | Integration; sentinel scan (below) |
| FR-008 to 012, 015 | Import storage wrapper | Integration as `edit` users |
| FR-013, 014 | `snapshot.go`, endpoint | Unit with controlled interleavings; integration with lagging informers |
| FR-016 to 019, 043 | `push.go`, `push` verb | Integration |
| FR-020 to 025 | `copies.go`, `payload` | Unit, integration |
| FR-026 to 028 | `policy`, `payload`, endpoint | Unit, integration |
| FR-029 to 035 | Config file, `peer`, endpoint | Integration with two API servers and hostile test servers |
| FR-040 | Endpoint annotations, GCE audit policy | Integration on audit output |
| FR-041, 042 | Bootstrap roles, gate | Role fixtures; gate off/on integration test |
| FR-044, 045 | kubectl, `docs/guide.md` | Unit, `test/cmd` |

### Tests that must exist

These cover failures that would leak data or break workloads, and would be easy to miss:

- Remove a consumer, rotate, and hold back the controller's export watch: the new value is never written.
- A snapshot request arriving during a round waits for the next one.
- Missing and unlisted exports produce identical responses, locally and at the endpoint.
- Permission checks also apply to create-through-apply, and to an export converted from pull to push.
- A Role with `*` on everything in one namespace cannot push.
- `status.exportUID` supplied by the user is discarded; a recreated export yields `ExportMissing`.
- A received copy cannot be exported, including after its annotations are stripped.
- Push with an empty selector and adoption never touches the source Secret.
- Another ServiceAccount from the peer is refused, both with and without the `sub` rule. Cross-peer replay is refused.
- Redirect to an unapproved host, or to another path on an approved host: the test server sees no `Authorization` header.
- Sentinel scan: use a known value as Secret data, peer response body and webhook denial text; it must not appear in
  status, events, metrics, logs or audit output.
- Restart with the gate off: copies survive garbage collection. Turn it on again: a consumer removed meanwhile gets nothing.
- Benchmark: 5,000 consumers, timing and export object size.

## Delivery

Each slice builds, passes its own tests and can be reviewed alone. The gate stays off throughout.

1. API types, validation, storage, roles, gate, generated code
2. `policy`, `payload`, and the storage permission checks
3. Controller for local imports: snapshot, copies, adoption, release, status, events, metrics (US1, US2, US4, US5)
4. Push (US3)
5. ConfigMap output (US6)
6. Configuration file peers, endpoint, peer client (US7)
7. kubectl, e2e, benchmark, guide

Slices 1 to 3 are the minimum useful feature. Excluded namespaces and permitted label keys need the configuration file, so
its non-peer fields and flags land in slice 2.

## Risks and Follow-ups

- **Release version (blocks merge)**: the tree is at 1.38 and the spec targets 1.39. Develop at 1.38, then rebase and move
  the gate and API markers to 1.39 (R18).
- **External approvals (block merge)**: an accepted KEP, API review and a SIG Auth security review. The PRD owners have not
  yet confirmed the spec's departures from the PRD.
- **Assumptions to review**: marked **(assumed)** in research R6, R7, R14, R16 and R17. The most visible to users is that an
  import's target name and kind are immutable.
- **Label control**: selectors are only as trustworthy as the operator's control over the designated label keys (R9).
- **Beta candidates**: configuration hot reload, ServiceAccount-scoped consumers.
- **Not measurable in this repository**: SC-008, SC-009 and SC-010 depend on pilots and third-party projects.
- **Pull request**: disclose AI use, and remind the author that they are responsible for the change (`CONTRIBUTING.md`).
