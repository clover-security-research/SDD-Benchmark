# Quickstart: Validating Namespaced Admission Webhooks

How to show that the feature works. Details are in the [contracts](contracts/) and the [data model](data-model.md).

## Prerequisites

- The repository's Go toolchain, and etcd (`hack/install-etcd.sh`, then add `third_party/etcd` to `PATH`)
- For the manual scenarios: a cluster built from a tree whose `DefaultKubeBinaryVersion` is at least 1.39 ([research R20](research.md#r20-release-version)). The automated tests do not need this.

## Automated checks

```bash
make update
make verify

make test WHAT=./plugin/pkg/admission/namespacedwebhook/...
make test WHAT=./plugin/pkg/admission/security/podsecurity
make test WHAT=./pkg/apis/admissionregistration/...
make test WHAT=./pkg/registry/admissionregistration/...
make test WHAT=./plugin/pkg/auth/authorizer/rbac/bootstrappolicy
make test WHAT=k8s.io/pod-security-admission/admission
make test WHAT=k8s.io/apiserver/pkg/admission/plugin/webhook/...
make test WHAT=k8s.io/kubectl/pkg/cmd/admission

make test-integration WHAT=./test/integration/apiserver/namespacedwebhook
make test-integration WHAT=./test/integration/apiserver/admissionwebhook   # no regression
make test-integration WHAT=./test/integration/etcd
```

Expected: all pass. For SC-006, run the uncovered-namespace benchmark and check that it stays far below 1 ms per request:

```bash
go test ./plugin/pkg/admission/namespacedwebhook -run '^$' -bench Uncovered -benchmem
```

## Manual setup

```bash
FEATURE_GATES=NamespacedAdmissionWebhooks=true \
RUNTIME_CONFIG=admissionregistration.k8s.io/v1alpha1=true \
hack/local-up-cluster.sh
```

Use an [operator configuration](contracts/operator-configuration.md) that permits `cost-center` and `data-classification`. Then:

1. Create namespaces `payments-prod` and `payments-dev`, labelled `team=payments`, and `other`, without the label.
2. Bind user `alice` to `admin`, and `bob` to `edit`, in `payments-prod`.
3. Deploy a webhook in `payments-prod` that denies Pods without an `owner` label. `agnhost webhook` or any small TLS server will do, with a certificate for `policy.payments-prod.svc`.

`kubectl auth can-i create nvwc -n payments-prod --as=alice` returns `yes`; with `--as=bob`, `no`.

## Scenarios

### 1. Enforce a rule in one namespace (Story 1)

As `alice`, apply the first example in the [API contract](contracts/admissionregistration-api.md#examples).

| Action | Expected |
|---|---|
| Create a Pod without `owner` in `payments-prod`, as `alice` and as cluster administrator | Both refused. Message starts with `payments-prod/pod-rules/pods.policy.payments.example:` |
| The same Pod in `other` | Created, webhook not called |
| Edit the config as `bob` | Refused; `kubectl get nvwc` works |

### 2. Guardrails hold (Story 2)

| Attempt as `alice` | Expected |
|---|---|
| Mutating webhook makes a Pod violate a cluster policy | Pod refused by the cluster policy |
| Webhook on `namespaces` lowers `pod-security.kubernetes.io/enforce` | Update succeeds with the platform's value and a warning |
| The same webhook denies or hangs | Update succeeds with a warning |
| Webhook adds a privileged container to the Pod of a requester exempt from Pod Security | Pod refused |
| `service` set to `default/kubernetes`, or `url` set to `https://169.254.169.254/` | Config refused |
| `url` with a public name that resolves to `127.0.0.1` | Calls fail with `RefusedDestination`; nothing is connected |
| Rule for `rolebindings` | Config refused |

### 3. Cover a team (Story 3)

| Action | Expected |
|---|---|
| `scope: Team` before registration | Refused, with a message naming `AdmissionWebhookTeam` |
| Register `payments-prod` as administrator, then retry | Accepted; covered namespaces: 2 |
| Create `payments-new` with the label and a non-compliant Pod immediately after | Pod refused |
| Remove the label from `payments-dev` | The webhook receives that update |
| Delete the registration | `Effective: False`, reason `TeamHomeNotRegistered`; no calls to other namespaces |

### 4. Use a published token (Story 4)

Use the second example in the [API contract](contracts/admissionregistration-api.md#examples), with a reachable test endpoint.

| Action | Expected |
|---|---|
| Matching request | Endpoint receives `Authorization: Bearer ...`; `alice` still cannot read the Secret |
| Change `url` to a host that is not listed | Config refused |
| Reference an unpublished Secret, then one that does not exist | Same message for both |
| Endpoint returns 307 to an unlisted host | New host is called without the token |
| Remove the namespace from the Secret's annotation | Calls fail with `CredentialUnavailable` within 5 minutes |

### 5. Apply defaults (Story 5)

Add a platform mutator marked `IfNeeded` and a team mutator that adds a sidecar.

| Check | Expected |
|---|---|
| Object received by the team webhook | Contains the platform's change |
| Calls received by the platform mutator | Two; the team webhook receives one |
| Audit event | Has a `call.namespaced-webhook...` entry with the config and changed paths, and no values |

### 6. Recover from an outage (Story 6)

Make the backend hang.

```bash
kubectl admission pause -n payments-prod pod-rules --for=2m --as=alice
```

Before: Pods are refused with `Timeout`. During the pause: Pods are created. After two minutes: refused again. `--for=45m` is refused.

### 7. Diagnose failures (Story 7)

Cause a wrong path, a rejected token, an untrusted certificate, no endpoints and invalid JSON in turn. Expected categories: `HTTPStatus (404)`, `HTTPStatus (401)`, `TLS`, `Connection` and `MalformedResponse`.

Then have the endpoint return the token and request object in a 500 response. Neither may appear in the error, `kubectl describe`, events, metrics, audit log or API server log.

### 8. Turn it off

Restart without the gate. Pods are created without webhook calls, and the kinds are not served. Turn it on again: the stored config is back and enforced.
