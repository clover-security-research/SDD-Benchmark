# Quickstart: Cross-Namespace Secret Sharing

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **API**: [contracts/sharing-api.md](./contracts/sharing-api.md)

A validation guide. It shows how to run the feature end to end and what each step should prove. Implementation details belong in tasks.md.

## Prerequisites

- A checkout of this repository, on the feature branch, with Go installed at the version in `go.mod`.
- Docker or a local container runtime for the integration tests.
- No new external services. Peer clusters are needed only for the phase F scenario.

## 1. Generate and verify

```bash
make update                                   # regenerate deepcopy, conversion, defaults, OpenAPI, protobuf
make verify                                   # boilerplate, gofmt, API rules, generated-file checks
```

Expected: no diffs after `make update` on a clean tree. `make verify` passes. `zz_generated.*` and `generated.pb.go` were not hand-edited.

## 2. Unit tests

```bash
make test WHAT=./pkg/apis/sharing/...           # validation, consumer predicate
make test WHAT=./plugin/pkg/admission/sharing   # create-time rejections, bootstrap window
make test WHAT=./pkg/controller/sharing/...     # render, state machine, adoption, release
```

Expected: each acceptance rule in spec.md has a named test case. Key cases:

- Empty selector matches all outside the excluded set; nil selector matches none (research §4).
- Namespace removed from the list keeps its copy with `listed: false` (US2-4).
- Adoption of an unmanaged Secret emits `Adopted`; a managed foreign object returns `Conflict` (US8).
- Non-text value in a ConfigMap import names the key and writes nothing (FR-030).

## 3. Integration tests (single cluster, pull)

```bash
make test-integration WHAT=./test/integration/sharing
```

The suite starts kube-apiserver and kube-controller-manager with `SecretSharingAPI=true`. Its scenarios map to the independent tests in the spec:

| Scenario | Spec reference | Pass condition |
|---|---|---|
| Owner publishes; consumer imports | US1-1 | Local Secret exists with same keys and values |
| Rotation | US1-2, US4-1, SC-001 | All consumer copies show the new value within 60 s |
| Unlisted namespace import | US1-3, SC-003 | Creation rejected; message names export and reason |
| Key filter and rename | US1-4, US1-5 | Only listed keys present; renamed key present, original absent |
| Selector grant | US2-1, US2-2, US2-3 | Matching namespace accepted; excluded namespace rejected |
| Removal from list | US2-4, SC-004 | Copy stays, values keep updating, status shows `listed: false` |
| Consumer edits export | US2-5, SC-005 | Edit refused (RBAC) |
| Push to labelled namespaces | US3-1, US3-2 | Copy appears in labelled namespaces only, and within 60 s after label added |
| Push adoption | US3-3, US8-1 | Pre-existing `regcred` taken over, never absent |
| ConfigMap representation | US5-1, US5-2 | ConfigMap holds keys as text; invalid text rejected, no partial write |
| Bootstrap window | US9-1 to US9-4 | Allowed under 15 min with opt-in; rejected after; opt-out honored |
| Export deleted | US4-2 | Import reports `ExportMissing`, keeps values |
| Replicator switch | US8-1, SC-008 | No period with Secret absent; no Pod restart |

## 4. Permissions check

```bash
kubectl --as=<view-only-user> -n checkout get secretimports
kubectl --as=<view-only-user> -n checkout describe secretimport signing-key
kubectl --as=<view-only-user> -n checkout get secret payments-signing-key   # expect Forbidden only if the user has no Secret read rights
```

Expected: `describe` shows `Synced=True`, `lastSyncTime`, source resource version, and no values (SC-006, FR-036). The last command must not reveal values. Whether it succeeds depends on the user's Secret rights, not on this feature.

## 5. Feature gate off

Turn the gate off and restart the controller. Expected: no new reconciliation. Existing copies are still present as ordinary Secrets and ConfigMaps (FR-040).

## 6. Phase F: remote read (after tasks F complete)

Requires two clusters with the operator-configured peer trust. Not runnable until that trust design is accepted (see [contracts/remote-read.md](./contracts/remote-read.md), Open items).

1. In cluster A, create a `SecretExport` listing peer `cluster-b` and namespace `edge`.
2. In cluster B, create a `SecretImport` in `edge` with `spec.source.cluster: cluster-a`.
3. Change the source in A. Expected: B's copy updates within 2 minutes (US7-1, SC-002).
4. Remove `edge` from the peer grant in A. Expected: B reports `RemoteUnavailable` with the message "access denied for that namespace" and keeps its last values (US7-2, US7-5).
5. Break the peer address in B's operator config. Expected: `RemoteUnavailable` naming the connection or TLS error; values kept (US7-5).

## Operator notes

- **Enable the gate.** Set `--feature-gates=SecretSharingAPI=true` on kube-apiserver and kube-controller-manager. `SecretSharingRemote=true` additionally enables `spec.source` on imports and is only useful once Phase F ships.
- **Excluded namespaces.** Set the same list in both places. The apiserver reads `excludedNamespaces` from the `SecretSharingImport` admission config file (`--admission-control-config-file`). The controller reads `--secret-sharing-excluded-namespaces`. Defaults are `kube-system`, `kube-public` and `kube-node-lease`.
- **Bootstrap window opt-out.** The 15-minute bootstrap import is on by default (`spec.bootstrapWindow` defaults to `Enabled`). Set `spec.bootstrapWindow: Disabled` on an export to refuse bootstrap imports for it. The window length is fixed.
- **Peer configuration.** Not available yet. It is part of Phase F and waits for the trust design.

## Troubleshooting

- Import rejected at create: read the message. It names the export and the reason (`NotAConsumer` or `not found`).
- Import `Synced=False`, reason `KeyMissing`: the source Secret lacks a key listed in the export or mapping. Fix the source or the export's `keys`.
- Import `Conflict`: the target name is managed by another export or import in that namespace. Pick another `targetName`, or remove the other owner.
- Excluded set differs between apiserver and controller: the admission config file and `--secret-sharing-excluded-namespaces` must list the same namespaces (see plan.md, Risks).
