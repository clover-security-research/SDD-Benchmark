# Quickstart: validating Cross-Namespace Secret Sharing

**Feature**: `001-secret-sharing` | **Contract**: [api-sharing-v1alpha1.md](contracts/api-sharing-v1alpha1.md) | **Peer contract**: [peer-share-endpoint.md](contracts/peer-share-endpoint.md)

This guide runs the feature end to end and maps each step to the spec. Implementation details
belong in `tasks.md`.

## Prerequisites

- A checkout of this repository with the feature implemented.
- Go toolchain matching the root `go.mod`.
- A local cluster built from this tree (`make` targets in the root `Makefile`), with the gate on:
  `--feature-gates=SecretSharing=true` on kube-apiserver and kube-controller-manager.
- Three namespaces for the single-cluster scenarios: `payments` (owner), `checkout` (consumer),
  `refunds` (not a consumer).

## 1. Generated artifacts are current

```text
make update
make verify
```

Expected: no diff after `make update`. `zz_generated.*`, `generated.pb.go`, OpenAPI and discovery
files were produced by the generators, not edited.

## 2. Unit and integration tests

```text
make test WHAT=./pkg/controller/sharing GOFLAGS=-v
make test WHAT=./pkg/apis/sharing/validation
make test WHAT=./plugin/pkg/admission/sharing/importgate
make test-integration WHAT=./test/integration/sharing
```

Expected: all pass. These cover the refusal message, adoption without a gap, the sync contract, and
the status and event shapes.

## 3. Owner shares, consumer imports (User Story 1, FR-001 to FR-003, FR-008, FR-014)

```text
kubectl -n payments create secret generic payments-signing-key --from-file=tls.crt --from-file=tls.key
kubectl -n payments apply -f <export with consumers.namespaces: [checkout]>
kubectl -n checkout apply -f <import naming payments/payments-signing-key>
kubectl -n checkout get secret payments-signing-key -o jsonpath='{.data}'
```

Expected: the local Secret exists with the same keys and values as the source.

## 4. Key filter and rename (User Story 1, scenarios 2 and 3)

Set `keys: [tls.crt]` on the export and confirm only `tls.crt` appears after a sync. Add a
`keyMapping` from `tls.key` to `private.key` on the import and confirm `private.key` carries the
source `tls.key` value.

## 5. Rotation reaches every consumer (User Story 2, SC-001)

```text
kubectl -n payments create secret generic payments-signing-key ... (update the value)
```

Expected: every local copy shows the new value within 60 seconds. Repeat several quick updates and
confirm the last value wins.

## 6. Refusals (User Story 3, SC-004)

```text
kubectl -n refunds apply -f <import naming payments/payments-signing-key>   # not listed
kubectl -n refunds apply -f <import naming payments/no-such-export>         # export missing
kubectl -n checkout edit secretexport payments-signing-key                  # checkout is not the owner
```

Expected: the first two return the same `Forbidden` message naming the export (FR-010). The third
is refused by RBAC, since `checkout` has no edit rights in `payments` (FR-004).

## 7. View-only inspection (User Story 6, SC-006)

As a user with view rights in `checkout` only:

```text
kubectl -n checkout get secretimport signing-key -o yaml
kubectl -n checkout describe secretimport signing-key
kubectl -n checkout get secret payments-signing-key   # still readable as an ordinary Secret
```

Expected: the import shows `Synced=True`, `lastSyncTime`, `sourceVersion`. No value appears in
status or events. The shared Secret is readable only as far as ordinary Secret RBAC allows.

## 8. Push and adoption (User Story 4, SC-007, FR-017 to FR-019)

1. Create an unmanaged Secret with the push target name in `checkout`.
2. Create a `Push` export with `keys` unset and `consumers.namespaceSelector` matching namespaces labelled
   `sharing.k8s.io/accept-push: "true"`. Label `checkout`.
3. Watch the Secret while the push runs (`kubectl get secret -w`).

Expected: an `Adopted` event; the Secret's data is replaced and the `managed-by` annotation is set;
the name never disappears from the namespace.

## 9. Removing a consumer keeps its copy (User Story 7, SC-005)

Remove `checkout` from the export's consumers. Expected: the local copy remains, keeps receiving
updates, and the export status row shows `listed: false` with its last sync time. Deleting the
import then removes the copy.

## 10. Bootstrap window (User Story 9)

Create a namespace labelled `sharing.k8s.io/bootstrap-from: payments` and create an import
immediately. Expected: admitted and synced. Repeat with a namespace older than 15 minutes:
expected refusal.

## 11. Remote import (User Story 8, SC-002)

Requires two clusters connected through the peer files. Expected: the local copy holds the peer's
shared keys. Removing the peer's listing produces `Synced=False`, `RemoteUnavailable`, with the HTTP
status, and the local copy keeps its last data.

## 12. Gate off (FR-042, FR-043)

Restart the components with `SecretSharing=false`. Expected: no sync happens, existing copies
remain as ordinary objects, and the sharing resources are not served.

## Done when

- Steps 1 to 12 pass, or any failure is recorded with the output.
- The `make verify` run is clean.
- SIG Auth review items from [research.md](research.md) (Open items) are logged for the KEP.
