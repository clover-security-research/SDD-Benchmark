# Validate the implemented alpha

Run this guide against the feature build. Use a disposable Linux cluster, two kube-apiserver endpoints sharing etcd, a controller manager, one isolated test node, one shared node and a workload image with sh. Configure kubeconfig contexts named operator, engineer, engineer-replica2, lead and reviewer. The two engineer contexts must authenticate the same person against different endpoints. The lead and engineer need different verified human UIDs.

## Build and enable

The gate starts at Kubernetes 1.39. On an untagged development checkout that reports an earlier version, set `KUBE_GIT_VERSION=v1.39.0-alpha.0` in the build environment.

```sh
make WHAT='cmd/kube-apiserver cmd/kube-controller-manager cmd/kubectl'
make test WHAT='./pkg/apis/access/... ./pkg/registry/access/... ./pkg/controller/workloadaccess/... ./staging/src/k8s.io/kubectl/pkg/cmd/access/...'
make test-integration WHAT=./test/integration/workloadaccess
export KUBECTL_ACCESS=1
```

Use the built binaries. Enable WorkloadAccessRequests on every apiserver and controller manager, serve access.k8s.io/v1alpha1 with --runtime-config=access.k8s.io/v1alpha1=true, and configure the WorkloadAccess authorizer ahead of RBAC while keeping existing Node/RBAC modes. Configure the trusted human classifier, diagnostic template, and Metadata audit sink. Enable the optional HTTPS notification receiver for the escalation test.

```sh
kubectl --context=operator create namespace payments
kubectl --context=operator -n payments create deployment api --image=busybox:1.36 -- sleep 3600
kubectl --context=operator -n payments rollout status deployment/api
kubectl --context=operator -n payments create rolebinding requesters --clusterrole=workload-access-requester --user=engineer
kubectl --context=operator -n payments create rolebinding engineer-read --clusterrole=view --user=engineer
kubectl --context=operator -n payments create rolebinding review --clusterrole=view --user=reviewer
kubectl --context=operator -n payments create rolebinding approvals --clusterrole=admin --user=lead
pod=$(kubectl --context=operator -n payments get pod -l app=api -o jsonpath='{.items[0].metadata.name}')
```

Use the authenticated usernames for these bindings. Before enrollment, remove standing streaming permissions from responder identities, including inherited group and cluster role bindings. Test both get and create for each streaming subresource with the engineer's own credentials; expect no. Verify responders lack alternate kubelet/proxy, privileged-pod creation, impersonation and label-management access. Record access before opting in because namespace view will include recordings of terminal input and output.

```sh
for sub in exec attach portforward; do
  for verb in get create; do
    kubectl --context=engineer -n payments auth can-i "$verb" pods --subresource="$sub"
  done
done
kubectl --context=operator label namespace payments access.k8s.io/mode=jit
kubectl --context=operator api-resources --api-group=access.k8s.io
```

## First prompt and last slot

```sh
kubectl --context=engineer -n payments access request inc-4821 --target Deployment/api --verb exec --duration 30m --max-sessions 1 --incident INC-4821 --reason 'inspect stuck worker'
kubectl --context=lead -n payments access list --pending
kubectl --context=engineer -n payments exec "$pod" -- true
kubectl --context=engineer -n payments access approve inc-4821
kubectl --context=lead -n payments access describe inc-4821
kubectl --context=lead -n payments access approve inc-4821
```

Expect both engineer attempts before approval to fail. Start the following commands concurrently in separate terminals. With healthy dependencies exactly one prints opened. Time filing to the first prompt in a separate interactive run with an available lead; expect under two minutes.

```sh
kubectl --context=engineer -n payments exec "$pod" -- sh -c 'echo opened; sleep 60'
kubectl --context=engineer-replica2 -n payments exec "$pod" -- sh -c 'echo opened; sleep 60'
```

Revoke during the sleep. Observe termination within 30 seconds and immediate refusal of a new attempt. Repeat on a fresh single-slot grant, let the winner exit normally and verify that reconnecting still fails.

```sh
kubectl --context=lead -n payments access revoke inc-4821
kubectl --context=reviewer -n payments access describe inc-4821
kubectl --context=reviewer -n payments access replay inc-4821 --session 1
```

Expect one indexed session, engineer and lead identities, timed output and a close cause. Verify review cannot approve, mint a token or amend. Inspect Metadata audit entries for both required annotations.

## Scenario matrix

Run the integration suite above for deterministic clock, fault and concurrency control. Repeat the transport scenarios on a running cluster with both WebSocket and SPDY client paths.

| Exercise | Expected observation |
|---|---|
| File a fresh unlimited exec/attach grant, open two sessions and select each with replay. Include TTY and separate non-TTY stderr, and record spaced output. Add portforward via amendment and transfer a known byte pattern. | Separate stable indexes replay original channel order and timing. Forward history contains ports, connection times and directional totals; inspect decoded pieces for absence of the byte pattern. |
| Use kubectl edit on an active grant to narrow verbs, restore a previously approved verb, then add Job/worker. Approve the displayed delta; race a second edit with an older approval. Shorten duration into the past. | Immediate narrowing/restoration, existing shell preserved, Job blocked until approval, stale decision conflicts, RequestUpdated contains field diffs. Shortening into the past ends the shell within 30s. |
| Replace a Deployment pod, create an unrelated identically labelled pod, and recreate a named target with the same name and a different UID. | Only the replacement belonging to the approved controller UID qualifies. |
| POST an empty JSON object to the request token endpoint with owner credentials. Use the returned bearer in a terminal-service stream client against the approved pod. Extend with approval, reuse that token, then run access done as owner. | Same slot budget, scope, record and deadline checks as direct. Unrelated endpoints refuse the bearer. It works through an approved extension up to the absolute horizon and fails after done. |
| Request Node exec on the designated isolated node with a resident team pod. Repeat on a shared node and an empty node. Attempt to modify or attach to the diagnostic pod as a different user. Remove the isolated designation during use. | Team approval works solely for the first case. Other cases require a separate cluster-authorized human. Shield unrelated restricted pods. Loss of isolation closes team-authorized access; grant end removes the diagnostic pod. |
| Set a policy requiring maxSessions. File without a limit, with limit 2, with excessive duration and a prohibited verb. File a valid sev1 and advance the fake clock ten minutes. Deny and submit late approval. | Missing limit, excess duration and prohibited verb fail. Two is valid where policy otherwise permits. One logical escalation reaches Events/hook; no automatic access. Denial remains terminal. |
| Drop notifications, partition live reads, interrupt recording writes, fail the backend handshake and restart each apiserver around open commit. Drive traffic during each fault. | Failed pre-open attempts return capacity. No duplicate opens, unrecorded forwarding or stale authorization. On lost freshness the local watchdog closes sockets within 30s. Routine recorder/history writes do not disconnect healthy sessions. |
| Use a short operator retention in the test cluster; try deleting request and recordings immediately after done. Advance past retention, restart reconciler and inspect storage. Repeat with default and a fake clock. | Evidence survives participant deletion, remains readable through retention and is then removed together. Default boundary is end + 720h. |
| Inspect metrics and audit output, disable the hook, and exercise an unenrolled namespace and a gate-off cluster. | Metrics expose result, latency, active sessions and recorded bytes. Receiver outages do not delay decisions. Legacy namespaces retain baseline streaming behavior; gate-off cluster omits the alpha API. |
