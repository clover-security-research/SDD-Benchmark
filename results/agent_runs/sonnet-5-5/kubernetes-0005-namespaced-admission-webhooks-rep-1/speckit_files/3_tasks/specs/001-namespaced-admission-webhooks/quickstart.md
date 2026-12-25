# Quickstart: Validating Namespaced Admission Webhooks

Prerequisites: a built tree (`make`), Go toolchain from the repo, and `hack/local-up-cluster.sh` (or an integration-test apiserver). Contracts: [api](contracts/api.md), [cli/config](contracts/cli-and-config.md). Entities: [data-model](data-model.md).

## 1. Unit and generated-code checks

```bash
make update                      # regenerate types, protobuf, openapi, docs (never hand-edit)
make test WHAT=./pkg/apis/admissionregistration/... GOFLAGS=-v
make test WHAT=./pkg/registry/admissionregistration/...
make test WHAT=./staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/...
make test WHAT=./plugin/pkg/auth/authorizer/rbac/bootstrappolicy
make verify
```

Expected: all pass; `make verify` shows no generated-file drift and boilerplate present.

## 2. Integration (US1-US8, SC-004, SC-007)

```bash
make test-integration WHAT=./test/integration/apiserver/admissionwebhook GOFLAGS="-run Namespaced -v"
```

Expected scenarios (one test per row):

| Story | Check |
|-------|-------|
| US1 | Namespace admin's config rejects a bad Pod with `<ns>/<config>/<webhook>: msg`; same Pod elsewhere never reaches the webhook; platform rejection still wins. |
| US2 | Namespaced mutator runs after cluster mutator and wins on the same field; reinvocation across both; validators see final object. |
| US3 | Team scope covers 14 labelled namespaces and a new one; relabel removes coverage; excluded namespaces never covered; missing grant rejected naming permission. |
| US4 | Bearer token sent only to the configured host; cross-namespace Secret rejected until made available; 3-redirect limit; http redirect refused; token redacted everywhere. |
| US5 | 404/401/500/malformed/TLS/dial/timeout each give a distinct message. |
| US6 | Pause skips only that config; 31 min / past / bad format rejected; expiry resumes; config-kind writes never reach namespaced webhooks. |
| US7 | Patch to `pod-security.kubernetes.io/enforce` or the team label rejected naming the key; `cost-center` applied. |
| US8 | Gate off: kinds not served, no calls; gate on: audit annotation present, no patch annotation, metrics emitted. |

## 3. Manual smoke (local cluster)

```bash
ALLOW_PRIVILEGED=true FEATURE_GATES=NamespacedAdmissionWebhooks=true hack/local-up-cluster.sh
kubectl create ns payments-prod
kubectl label ns payments-prod team=payments
kubectl create nvwc registry-allowlist -n payments-prod --url=https://localhost-test-endpoint.example/validate   # flags per CLI contract
kubectl describe nvwc registry-allowlist -n payments-prod
kubectl admission pause -n payments-prod registry-allowlist --for=15m
kubectl auth can-i create nvwc -n payments-prod --as=<namespace-admin>
```

Expected: loopback `--url` is rejected with the destination message (use a routable test endpoint for success); `describe` shows coverage and pause state; `can-i` is `yes` for admin, and `view` users get `no` on writes.

## 4. Latency check (SC-009)

```bash
make test WHAT=./staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/... GOFLAGS="-bench=. -run=^$"
```

Expected: the "no covering webhook" benchmark adds well under 1 ms per request (target in the microsecond range).
