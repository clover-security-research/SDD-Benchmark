# Quickstart — Validate Just-in-Time Workload Access

Run these drills after implementing the Alpha. Use a disposable cluster, two real human identities with distinct stable UIDs, a third namespace viewer, and a cluster operator. Include engineer and lead in the trusted human reviewer group so the self-approval test exercises the independent-identity check. The examples use kubeconfig contexts `engineer`, `lead`, `viewer` and `operator`. Use a second API-server endpoint backed by the same etcd for the concurrency and disconnection checks.

## Prepare the cluster and clients

Build the control plane and client from this checkout. Enable `WorkloadAccessRequests=true` on every kube-apiserver and kube-controller-manager, serve `access.k8s.io/v1alpha1`, and configure the WorkloadAccess authorizer before existing authorizers on every API server. For a local cluster, the corresponding launch settings are `FEATURE_GATES`, `RUNTIME_CONFIG` and `AUTHORIZATION_CONFIG` in `hack/local-up-cluster.sh`. Configure Metadata audit logging. For the node drill, provision the protected diagnostics namespace, approved image and a disposable dedicated node. Use Bash for the following commands.

```bash
make WHAT="cmd/kube-apiserver cmd/kube-controller-manager cmd/kubectl"
export PATH="$PWD/_output/bin:$PATH" KUBECTL_ACCESS=1
k() { local actor=$1; shift; kubectl --context="$actor" -n jit-drill "$@"; }
k operator create namespace jit-drill
k operator run probe --image=busybox:1.36 --command -- sleep 3600
k operator wait pod/probe --for=condition=Ready --timeout=2m
engineer=$(k engineer auth whoami -o jsonpath='{.status.userInfo.username}')
lead=$(k lead auth whoami -o jsonpath='{.status.userInfo.username}')
viewer=$(k viewer auth whoami -o jsonpath='{.status.userInfo.username}')
k operator create rolebinding file-requests --clusterrole=workload-access-requester --user="$engineer"
k operator create role inspect-pod --resource=pods --verb=get
k operator create rolebinding inspect-pod --role=inspect-pod --user="$engineer"
k operator create rolebinding review-history --clusterrole=view --user="$viewer" --user="$lead"
k operator create role decide --resource=workloadaccessrequests.access.k8s.io/approval --verb=create,approve
k operator create rolebinding decide --role=decide --user="$lead" --user="$engineer"
```

The pod read lets ordinary kubectl resolve a target before connecting. Configure revocation permission separately for the administrator used in that drill.

### Migrate before labeling

Inspect namespace RoleBindings, ClusterRoleBindings, group membership and aggregated roles, including `edit` and `admin`. Trace wildcard verbs and resources as well as named pod subresources. Replace standing streaming grants with scoped bindings and retain the separate permissions each job requires. Review ABAC, webhook, proxy and other authorization paths with their owners. Check direct kubelet access independently. Shared ClusterRole changes affect other namespaces. Prefer replacing namespace bindings when that suffices.

```bash
k operator get roles,rolebindings -o yaml
kubectl --context=operator get clusterroles,clusterrolebindings -o yaml
for actor in engineer lead viewer; do
  for sub in exec attach portforward; do
    for verb in get create; do
      k "$actor" auth can-i "$verb" pods/probe --subresource="$sub"
    done
  done
done
```

Every probe above should say `no` before onboarding. Repeat for representative users and service accounts with their actual credentials. Exercise direct streaming as well as access reviews against each authorization configuration. Resolve residual grants before applying the namespace label.

```bash
k operator label namespace jit-drill access.k8s.io/mode=jit
k operator api-resources --api-group=access.k8s.io
```

## Time a request and review its evidence

Start a timer when the engineer files. Have the lead available in a separate terminal. Pending exec and self-approval must return Forbidden. The lead should inspect the target, reason and duration before deciding.

```bash
k engineer access request incident --target Pod/probe --verb exec --duration 30m --max-sessions 1 --reason "diagnose failed payment"
k engineer exec probe -- true
k engineer access approve incident
k lead access describe incident
k lead access approve incident
k engineer exec -it probe -- sh
```

Stop the timer at the first prompt. Type `echo jit-drill`, wait two seconds, type `exit`. Expect under two minutes with no role changes during the drill. Run the following after the shell exits.

```bash
k engineer exec probe -- true
k viewer access describe incident
k viewer access replay incident --session 1
k engineer access done incident
```

The second exec is refused. Replay must identify both people and the selected session, preserve channel ordering and the two-second gap. The viewer can still retrieve the evidence after Done. Inspect the Metadata audit records for session start/end and the request and approver annotations. Repeat with a fresh request and `k lead access deny NAME`. Describe must show the denial and exec must remain closed.

## Race, amend and revoke

Create and approve a fresh one-slot request using the incident commands. Point `engineer-b` at the second API server using the same engineer identity. Run both clients together.

```bash
k engineer exec probe -- sh -c 'echo opened; sleep 3' & first=$!
k engineer-b exec probe -- sh -c 'echo opened; sleep 3' & second=$!
wait "$first"; a=$?
wait "$second"; b=$?
printf 'exit statuses %s %s\n' "$a" "$b"
```

Exactly one client prints `opened` and exits zero. Verify one recording via describe. End this request before the next drill so it cannot satisfy a subsequent connection.

Create a second running pod named `worker` using the probe setup. Submit a fresh uncapped request named `change` for `Pod/probe`. Have the lead approve explicit bounds including `Pod/probe`, `Pod/worker`, exec and a deadline two hours ahead using the approval flags in the interface contract. Keep one shell open on each API server; in a third terminal run:

```bash
rv=$(k engineer get workloadaccessrequest change -o jsonpath='{.metadata.resourceVersion}')
k engineer patch workloadaccessrequest change --type=json -p='[{"op":"test","path":"/metadata/resourceVersion","value":"'"$rv"'"},{"op":"add","path":"/spec/targets/-","value":{"kind":"Pod","name":"worker"}},{"op":"replace","path":"/spec/duration","value":"90m"}]'
k engineer exec worker -- true
k lead access describe change
k engineer access done change
k engineer exec worker -- true
```

The addition works immediately and the original shells survive the edit. Describe and RequestUpdated show the old and new fields. From Done onwards the last exec fails and both original shells close within 30 seconds. Repeat with a third target outside the bounds. Access to that target starts only after approval of the exact new revision. Repeat termination using administrator revoke and a short grant left to expire.

## Exercise a delegated client

Set `WS_ORIGIN` to the API server's public `wss://host:port` and `CA_FILE` to its trusted PEM CA. The example uses Python with the `websocket-client` module installed. File and approve an uncapped request named `console` for `Pod/probe`, exec. Give the service only the bearer, endpoint, CA, namespace, pod and container names. The client connects directly to the stream endpoint.

```bash
umask 077
tokenfile=$(mktemp)
k engineer access credential console > "$tokenfile"
python3 - "$tokenfile" "$WS_ORIGIN" "$CA_FILE" <<'PY'
import pathlib, sys, websocket
token = pathlib.Path(sys.argv[1]).read_text().strip()
url = sys.argv[2] + "/api/v1/namespaces/jit-drill/pods/probe/exec?container=probe&command=echo&command=delegated&stdout=true&stderr=true"
ws = websocket.create_connection(url, subprotocols=["v5.channel.k8s.io"],
    header={"Authorization": "Bearer " + token}, sslopt={"ca_certs": sys.argv[3]}, timeout=15)
output = bytearray()
while True:
    frame = ws.recv()
    if not frame:
        break
    if frame[:1] == b"\x01":
        output.extend(frame[1:])
ws.close()
assert output.strip() == b"delegated", output
PY
```

Replay the session as the viewer. Verify the engineer and independent approver are recorded. Repeat with the same token after an approved extension, then after removing the target, ending the grant and restarting an API server. Only connections within the live grant may succeed. A general resource read with the token must be refused. Delete the file with `rm -f "$tokenfile"` when finished.

## Node, retention and failure validation

- In the disposable node fixture, create a Node exec request for the node running a team pod. Labeling a pod like a team workload must confer no authority. With operator delegation (Node annotation `access.k8s.io/debug-namespace-uid` set to the namespace UID), approve as lead and run `k engineer access connect NAME --node NODE -- sh`. Check pinning and recording. Repeat without delegation and without a placed team pod. In each case team approval alone must leave zero debug pods. Exercise a distinct human bound to `workload-access-host-approver`, then end the grant and verify pod removal and that ordinary restricted pod admission still applies.
- In the integration fixture, force storage conflicts, lost watches, upstream setup failure and an evidence write failure. Validate uncharged unopened connections, accounting after disconnect, incomplete recordings and fail-closed interaction. Include mixed direct/delegated clients, overlapping grants, stale approvals, same-name recreation, restricted policy and fake-clock retention and sev1 escalation.
- For port forwarding, send known byte counts to a fixture echo port, close the connection and replay that session. Check port, times and directional payload counts. Verify all evidence survives ordinary edits/deletion attempts until configured retention, then disappears with the request. Inspect metrics and an operator-configured notification sink. A sev1 escalation after ten minutes pending must leave the decision pending.

From the checkout root run the planned real-etcd, multi-server suite after implementation:

```bash
make test-integration WHAT=./test/integration/workloadaccess
```

Also run the same standard streaming checks in an unlabeled namespace and with the feature disabled. Existing streaming authorization and protocol behavior should match the pre-feature baseline.
