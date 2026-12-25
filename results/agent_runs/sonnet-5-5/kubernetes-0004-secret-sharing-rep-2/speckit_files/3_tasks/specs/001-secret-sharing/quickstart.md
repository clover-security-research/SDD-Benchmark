# Quickstart: validating Cross-Namespace Secret Sharing

Validation guide only; contracts in [contracts/](./contracts/), types in [data-model.md](./data-model.md). Commands assume the repo root.

## Prerequisites

- A local cluster with `CrossNamespaceSecretSharing=true` on apiserver and controller manager (`hack/local-up-cluster.sh` with `FEATURE_GATES=CrossNamespaceSecretSharing=true`), or the integration test harness.
- Namespaces `payments`, `checkout` and `other`.

## 1. Automated checks

```bash
make update && make verify                        # generated code, boilerplate, API conventions
make test WHAT=./pkg/apis/sharing/... GOFLAGS=-v
make test WHAT=./pkg/registry/sharing/...
make test WHAT=./plugin/pkg/admission/secretsharing
make test WHAT=./pkg/controller/secretsharing/...
make test-integration WHAT=./test/integration/secretsharing
```

## 2. Core loop (US1, US6)

```bash
kubectl -n payments create secret generic signing --from-literal=key=v1
kubectl -n payments create secretexport signing --secret=signing --namespaces=checkout
kubectl -n checkout create secretimport signing --from=payments/signing --target=payments-signing-key
kubectl -n checkout get secret payments-signing-key -o jsonpath='{.data.key}' | base64 -d   # v1
kubectl -n payments patch secret signing -p '{"stringData":{"key":"v2"}}'
# within 60s the checkout copy reads v2
kubectl -n other create secretimport x --from=payments/signing --target=x   # rejected: not an authorized consumer
```

De-list: patch the export to drop `checkout`, rotate to `v3`; the checkout copy must stay `v2`, the import shows `NotAConsumer`, and export status shows `listed: false`.

## 3. Health without values (US2)

As a user bound to `view` in `checkout`: `kubectl -n checkout describe secretimport signing` shows `Synced`, time, source version; `kubectl -n checkout get secret payments-signing-key` is `Forbidden`.

## 4. Push and adoption (US3)

Label `checkout` with `sharing.k8s.io/accept-push=true`; as cluster-admin create a `Push` export; as an `edit`-only user the same request is rejected. Pre-create a Secret of the target name with annotation `sharing.k8s.io/adopt=true` and confirm it is updated in place (watch shows no delete event). An unmarked same-named Secret stays unchanged with a `Conflict` condition on the export.

## 5. ConfigMap (US4)

`kubectl create secretimport ... --as=ConfigMap` produces a ConfigMap; a non-UTF-8 value fails with a `NotText` reason naming the key.

## 6. Peer cluster (US5)

Two local clusters; register each as a peer in the other's `--secret-sharing-config`, and configure the serving cluster to map the issuer to `system:sharing-peer:<id>`. Verify: sync and rotation within 2 min; an unlisted namespace gets 403; an unregistered `server` URL produces no outbound request (check with a listener on that address); a redirect to another host is refused.

## Expected outcomes

Each scenario maps to the acceptance scenarios in [spec.md](./spec.md); the SC-006 abuse cases run as named integration tests and must produce zero successes.
