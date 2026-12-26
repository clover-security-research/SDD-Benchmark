# Validate the alpha implementation

Run against binaries built from the implemented feature. Use a disposable cluster with etcd, a working kubelet, a shell-capable image and four kubeconfig contexts: operator, dana, lee and other-viewer. Configure the identity provider to return stable UIDs and put Lee in the operator-configured human approver group. Use separate credentials for the two people. Set the context names below to match the fixture.

## Build and prepare

```bash
make WHAT='cmd/kube-apiserver cmd/kube-controller-manager cmd/kubectl'
make test WHAT='./pkg/registry/access/... ./pkg/controller/workloadaccess/... ./staging/src/k8s.io/kubectl/pkg/cmd/access/...'
make test-integration WHAT=./test/integration/workloadaccess
export KUBECTL_ACCESS=1
```

Enable WorkloadAccessRequests on every apiserver and controller-manager, serve access.k8s.io/v1alpha1, and put WorkloadAccess first in authorization configuration. For a local cluster the corresponding startup switches are:

```bash
FEATURE_GATES=WorkloadAccessRequests=true RUNTIME_CONFIG=access.k8s.io/v1alpha1=true \
  AUTHORIZATION_MODE=WorkloadAccess,Node,RBAC hack/local-up-cluster.sh
```

Use the built kubectl on PATH. On a source checkout whose default release predates v1.39, build the control-plane binaries for the alpha with `KUBE_GIT_VERSION=v1.39.0-alpha.0 make WHAT='cmd/kube-apiserver cmd/kube-controller-manager cmd/kubectl'`.

Set `--workload-access-human-group=humans` on every apiserver, substituting the group supplied by the identity provider. For node diagnostics, set `--workload-access-node-delegation=<namespace-uid>/<node-uid>` on every apiserver and `--workload-access-diagnostic-image=<repository>@sha256:<digest>` on both the apiservers and controller managers. Read both UIDs from the live objects. The Linux image must support running as UID 65534 with a read-only root filesystem. Configure optional HTTPS callbacks on the controller manager with `--workload-access-notifier-url` and `--workload-access-notifier-token-file`. See the [operator contract](contracts/interfaces.md). Verify discovery with `kubectl --context operator api-resources --api-group=access.k8s.io`. In a separate gate-off run, discovery must omit the group and ordinary streaming in an unlabeled namespace must retain its baseline result.

```bash
op() { kubectl --context operator "$@"; }
dana() { kubectl --context dana -n payments "$@"; }
lee() { kubectl --context lee -n payments "$@"; }
op create namespace payments
op -n payments run api --image=busybox:1.36 --restart=Never -- sleep 3600
op -n payments wait --for=condition=Ready pod/api --timeout=2m
op -n payments create rolebinding dana-read --clusterrole=view --user=dana
op -n payments create rolebinding dana-request --clusterrole=workload-access-requester --user=dana
op -n payments create rolebinding lee-admin --clusterrole=admin --user=lee
```

Replace usernames with their authenticated values. Remove responder RoleBindings/ClusterRoleBindings that grant streaming, including inherited edit/admin and wildcard permissions. Review other authorizers and access to kubelet, nodes/proxy and impersonation with the platform operator. Verify from Dana's actual context before labeling:

```bash
for action in get create; do
  for sub in exec attach portforward; do
    dana auth can-i "$action" pods --subresource="$sub"
  done
done
op label namespace payments access.k8s.io/mode=jit
```

All six checks should print no. Resolve any yes before onboarding.

## Record a single session

```bash
dana access request inc-4821 --reason='Investigate stalled payments' --incident-ref=INC-4821 \
  --target Pod/api --verb exec --duration=30m --max-sessions=1
dana exec api -- id
dana access approve inc-4821
lee access approve inc-4821
dana exec api -- sh -c 'echo first; sleep 4' > /tmp/jit-first.out & first=$!
dana exec api -- sh -c 'echo second; sleep 4' > /tmp/jit-second.out & second=$!
wait "$first"; first_rc=$?
wait "$second"; second_rc=$?
echo "$first_rc $second_rc"
lee access describe inc-4821
lee access replay inc-4821 --session 1
kubectl --context other-viewer -n payments access replay inc-4821 --session 1
```

Run in a shell without errexit for expected failures. Pending exec and self-approval must fail. Exactly one concurrent exit code should be zero; only its output should replay. Check that Dana, Lee, target and index appear in history. The other namespace viewer must be refused. Measure filing to first prompt with a staffed approver (under two minutes).

## Change scope, terminate and reconnect

```bash
op -n payments create deployment worker --image=busybox:1.36 -- sleep 3600
op -n payments rollout status deployment/worker
dana access request inc-edit --target Pod/api --verb exec --duration=15m --reason='Follow the worker'
lee access approve inc-edit
dana exec api -- sleep 300 & original=$!
dana patch workloadaccessrequest inc-edit --type=merge \
  -p '{"spec":{"targets":[{"kind":"Deployment","name":"worker"}],"duration":"45m"}}'
dana exec api -- id
dana exec deployment/worker -- id
lee access describe inc-edit
date -u
lee access revoke inc-edit
wait "$original"
date -u
dana exec deployment/worker -- id
```

New access to api fails, worker succeeds and the original sleep remains connected until revocation. Check both changed fields in describe. Reconnection must fail immediately and the original connection must end within 30 seconds. Repeat using `dana access done inc-edit` on a freshly named grant and by shortening its duration past expiry.

## Validate delegated, node and failure paths

Use the integration fixture for two API servers, trusted identities, controlled clock and a fault-injectable recording backend. Run the focused scenarios after implementation:

```bash
make test-integration WHAT=./test/integration/workloadaccess GOFLAGS='-run Test(Delegated|NodeDecision|SessionRace|CaptureFailure|Retention|Escalation)'
```

| Fixture action | Required observation |
|---|---|
| POST to the active owner's token subresource, open a terminal with that credential, extend, restart an apiserver, revoke and retry. Attempt unrelated API reads and reuse after same-name recreation. | Stream follows current scope across restart; unrelated reads, stale UID and terminal use fail. Cap races between bearer and direct clients across replicas admit exactly one start. |
| Delegate one node UID to payments, place a payments pod there, approve as Lee in a restricted namespace, exec the diagnostic pod, then add a second node without placement. | Only the decided host is reachable. Second node needs a separate global decision. Untargeted team cannot approve; revocation deletes host pod. |
| Exercise TTY, non-TTY, attach, and multiplexed port-forward with SPDY and WebSocket. Interrupt recording writes before and during forwarding; isolate the relay from grant storage. | Correct channel order, timings and per-port counters; no unrecorded forwarding. Fail new starts, mark interrupted capture incomplete and close isolated streams within 30 seconds. |
| Advance the clock past ten pending sev1 minutes, approval, expiry and 720h retention; restart controller between milestones. | Escalation Event and JSON hook with stable ID, human decision still required, terminal time recorded without sessions, then request and all evidence purged. Audit annotations and four metric families match the drill. |
