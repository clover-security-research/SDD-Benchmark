# Quickstart: validating Namespaced Admission Webhooks

This is a run guide for showing the feature works end to end. The shapes it relies on are in [contracts/](./contracts/) and [data-model.md](./data-model.md).

## Prerequisites

- A Linux dev box that can build Kubernetes (`make`, the Go toolchain from `.go-version`, etcd from `hack/install-etcd.sh`).
- Generated code is current: `make update` has been run after the API types were added.

## 1. Automated checks

```bash
# Unit: API validation/defaults/strategy, coverage, transport guard, dispatcher, kubectl
make test WHAT="./pkg/apis/admissionregistration/... ./pkg/registry/admissionregistration/..."
make test WHAT=./staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/...
make test WHAT=./staging/src/k8s.io/apiserver/pkg/util/webhook/...
make test WHAT=./plugin/pkg/auth/authorizer/rbac/bootstrappolicy/...
make test WHAT=./staging/src/k8s.io/kubectl/pkg/cmd/admission/...

# Cluster-level dispatcher behaviour must be unchanged: these existing tests must pass unmodified
make test WHAT="./staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/mutating ./staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/validating"

# Integration: one test per user story + adversarial SC-008 suite + etcd storage paths
make test-integration WHAT=./test/integration/apiserver/admissionwebhook KUBE_TEST_ARGS="-run Namespaced"
make test-integration WHAT=./test/integration/etcd

# Latency budget (SC-007): compare against the gate-off baseline
go test ./staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/... -run XXX -bench Dispatch -benchmem

make verify   # codegen, gofmt, boilerplate, feature-gate list, API rules, golden RBAC
```

Expected: everything passes. The benchmark shows the "no configs" and "no matching configs, 1000 namespaces" cases well under 1 ms per op.

## 2. Local cluster

```bash
FEATURE_GATES=NamespacedAdmissionWebhooks=true \
RUNTIME_CONFIG=admissionregistration.k8s.io/v1alpha1=true \
hack/local-up-cluster.sh
# optional: add --namespaced-admission-webhook-config via APISERVER_EXTRA_ARGS (see contracts/operator-and-rbac.md)
```

Test webhook: `agnhost webhook` (the image the existing e2e webhook tests already use). It rejects Pods labelled `webhook-e2e-test=webhook-disallow` and supports `/always-deny`, `/mutating-pods` and similar paths. Deploy it into `team-a-policy` with a serving cert, the same way `test/e2e/apimachinery/webhook.go` does.

Setup:

```bash
kubectl create ns team-a-1 && kubectl label ns team-a-1 team=a
kubectl create ns team-a-2 && kubectl label ns team-a-2 team=a
kubectl create ns team-b-1 && kubectl label ns team-b-1 team=b
kubectl create ns team-a-policy && kubectl label ns team-a-policy team=a
kubectl create sa alice -n team-a-1
kubectl create rolebinding alice-admin -n team-a-1 --clusterrole=admin --serviceaccount=team-a-1:alice
kubectl create rolebinding alice-admin -n team-a-2 --clusterrole=admin --serviceaccount=team-a-1:alice
alias ka='kubectl --as=system:serviceaccount:team-a-1:alice'
```

## 3. Scenarios

| # | Story | Steps | Expected |
|---|---|---|---|
| 1 | US1 | `ka create nvwc deny-bad -n team-a-1 --service=team-a-policy/agnhost:443/always-deny --rule='/v1/pods:CREATE'`; create a Pod in `team-a-1`, then in `team-b-1` | Config is created without cluster permissions. Pod in `team-a-1` is rejected with `team-a-1/deny-bad/<webhook>: ...`. Pod in `team-b-1` is created. |
| 2 | US1 AS4 | Bind `edit` to user `bob` in `team-a-1`; `kubectl --as=bob delete nvwc deny-bad -n team-a-1`; `kubectl --as=bob get nvwc -n team-a-1 -o yaml` | Delete is forbidden. Get shows the object including `status`. |
| 3 | US1 AS5 / G2 | Add a cluster-level VAP denying Pods labelled `x=y`; a namespaced webhook that allows everything; create a Pod `x=y` in `team-a-1` | Rejected by the VAP. |
| 4 | US2 | Recreate the config with `--scope=Team`; create Pods in `team-a-2` and `team-b-1`; `kubectl create ns team-a-3 && kubectl label ns team-a-3 team=a` (as cluster-admin); create a Pod in `team-a-3` immediately | Rejected in `team-a-2` and `team-a-3`, allowed in `team-b-1`. `ka admission coverage -n team-a-2` lists the config from `team-a-1`. `status.coveredNamespaces` is 4. |
| 5 | US2 AS5 | `ka create nvwc t -n <unlabelled ns> --scope=Team ...` | Rejected: `scope Team requires namespace ... to have the "team" label`. |
| 6 | FR-018 | `ka label ns team-a-1 team=b --overwrite` | Forbidden: needs `assign` on `namespaceteams "a"` and `"b"`. |
| 7 | US3 | Cluster-level MWC adds `platform=yes`; an NMWC (agnhost `/mutating-pods`) adds a label only if `platform=yes` is present; a cluster-level VWC records what it sees | The Pod has both labels, and the cluster-level VWC saw both. |
| 8 | US4 | Secret `tok` in `team-a-1`; config with `--url=https://<test https server>/ --credential=tok:token` | The test server logs `Authorization: Bearer <value>`. `kubectl get nvwc -o yaml`, events and the audit log contain no token. |
| 9 | US4 AS2/AS4 | Reference `team-b-1/tok`; reference an un-annotated Secret in a shared-credential namespace | Both rejected, with the messages in [contracts/api-types.md](./contracts/api-types.md). |
| 10 | FR-005 | `--url=https://127.0.0.1:6443/`; `--url=https://169.254.169.254/`; a URL whose DNS name resolves to 127.0.0.1; a server that redirects to `https://127.0.0.1` | IP-literal URLs are rejected when the config is created. For the DNS and redirect cases, the Pod create fails with `destination ... is not allowed`, and no bytes reach the target. |
| 11 | US5 | Point at endpoints returning 401 `token expired`, 404, and a closed port | Errors match the [webhook-call contract](./contracts/webhook-call.md). `status.lastError` has the same text. After 3 failures there's a `WebhookCallFailed` event. |
| 12 | US6 | Hanging webhook with `Fail`; `ka admission pause -n team-a-1 nvwc/deny-bad --for=15m`; create a Pod | Succeeds immediately. A cluster-level webhook is still called. The audit event has `...deny-bad.paused`. `--for=45m` is rejected with the allowed range. |
| 13 | US6 AS5 | A namespaced webhook that matches everything and always fails; edit and pause the config | The edit succeeds, because the namespaced kinds are exempt. |
| 14 | US7 | NMWC on `namespaces` adds `cost-center`; patch the namespace as cluster-admin. Then switch the webhook to set `pod-security.kubernetes.io/enforce=privileged` | First: label added. Second: request fails with `patch modifies protected key "pod-security.kubernetes.io/enforce"`, and the labels are unchanged. |
| 15 | US8 | Audit policy at `Request` for pods; trigger mutation | The audit event has `namespaced-webhook.admission.k8s.io/team-a-1.<cfg>.<wh>` and `patch.namespaced-webhook.admission.k8s.io/round_0_index_0`. At `Metadata` level only the first is present. |
| 16 | Gate off | Restart without the gate | NVWC/NMWC aren't served. Pods are created without any namespaced call. Re-enabling shows the stored configs. |
