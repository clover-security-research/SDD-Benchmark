# Validation after implementation

Use a disposable HA test cluster, matching built kubectl, admin context, etcd and a controlled HTTPS OIDC fixture. Configure each server with --feature-gates=WorkloadIdentityFederation=true, --runtime-config=authentication.k8s.io/v1alpha1=true and the [policy file](contracts/interfaces.md) adapted to fixture origin and addresses. Enable Metadata audit. Set ISSUER to the fixture URL. Have the fixture issue short-lived default-audience tokens for the example main subject and a different branch into private files MAIN_FILE and OTHER_FILE. Set SERVER and CA to the test endpoint and CA file. Use a clean client context with no inherited admin credentials.

```sh
make test WHAT='./pkg/apis/authentication/... ./pkg/registry/authentication/... ./pkg/kubeapiserver/authenticator/... ./staging/src/k8s.io/kubectl/pkg/cmd/create ./staging/src/k8s.io/kubectl/pkg/describe'
make test-integration WHAT=./test/integration/auth
kubectl create namespace claims-api
kubectl -n claims-api create serviceaccount deployer
kubectl -n claims-api create role deploy --verb=create,get --resource=deployments.apps
kubectl -n claims-api create rolebinding deploy --role=deploy --serviceaccount=claims-api:deployer
kubectl -n claims-api create wif main --issuer="$ISSUER" --service-account=deployer --subject=repo:vantor/claims-api:ref:refs/heads/main
kubectl -n claims-api wait wif/main --for=condition=IssuerReady --timeout=90s
kubectl -n claims-api wait wif/main --for=condition=ServiceAccountFound --timeout=90s
client_config=$(mktemp)
trap 'rm -f "$client_config"' EXIT
cat > "$client_config" <<CONFIG
apiVersion: v1
kind: Config
clusters:
- name: runtime
  cluster: {server: "$SERVER", certificate-authority: "$CA"}
users:
- name: job
  user: {tokenFile: "$MAIN_FILE"}
- name: other
  user: {tokenFile: "$OTHER_FILE"}
contexts:
- name: test
  context: {cluster: runtime, user: job, namespace: claims-api}
current-context: test
CONFIG
job() { kubectl --kubeconfig="$client_config" "$@"; }
job auth whoami -o json
job create deployment smoke --image=registry.k8s.io/pause:3.10
job auth can-i get secrets
job --user=other auth whoami
kubectl -n claims-api describe wif main
kubectl -n claims-api delete wif main
sleep 60
job auth whoami
```

Expect deployer UID and federation attribution, successful deployment, no secret access, failed other-branch authentication and failed final authentication. Allow up to 60 seconds for main to appear in describe before deleting. Repeat against every server with sustained traffic and record last success relative to removal.

## Required integration and pilot runs

Use the integration command above to run planned fixture cases with controlled time, multiple servers and real storage.

- Race 51 creates across replicas. Expect 50 stored, useful rejection, edit and deletion at capacity and one replacement. Exercise invalid patches, status isolation, role matrix, gate-off restart and downgrade.
- Create two central trusts for separate product namespaces with identical account names and distinct subjects. Apply [approval](contracts/interfaces.md) only in one. Check local RoleBinding scope, denial elsewhere and revocation within 60 seconds on approval or account deletion, stalled watch and UID replacement.
- Issue a build token with kubectl create token builder --audience=kubernetes.io/workload-identity on the build cluster. Repeat whoami against two unrestricted default trusts and one custom-only trust. Expect two local identities and one denial until reissued with custom audience. Repeat unchanged workflow on 140 defaults.
- Compare member and nonmember tokens for the same subject against a mapped group binding. Check forbidden outputs, invalid signatures with identical claims, time boundaries, key rotation, local bound-token deletion, precedence, tie ordering and explicit review audiences. Require zero unintended grants and unchanged operator identities.
- Return HTML 502 with an approved label and private text. Check safe describe output and independent account condition, restore discovery and verify recovery. Exercise denied redirects, private CA, routing, refresh throttling and unrelated issuer availability. Send 21 distinct successes plus repeats and failures. Check newest 20, metrics and sampled audit parity with both review APIs.
- Compare equivalent local and federated requests at 1,000/s/server for 15 minutes each with fresh credentials per step and identical resources. Require p99 increase ≤2 ms. Record whether ≥9/10 admins deploy unaided and ≥9/10 developers identify issuer versus missing-account failures within five minutes without privileged logs.

Delete the disposable namespace with kubectl delete namespace claims-api and remove fixture files after testing.

## Validation record (2026-12-25)

- Package run passed (555 tests). The authentication integration suite passed (2,714 reported, 14 skipped). Additional storage, CEL, options, control-plane and bootstrap policy tests passed. The host lacked openssl, so the OpenAPI update used a temporary Go-generated signing key and the remaining update scripts ran separately.
- Two replicas enforced the shared 50-object limit under 51 concurrent creates. Both denied the previously accepted token within 7.23 ms of starting deletion in the final focused run, with 20 further denials per replica. The longest observed interval across focused runs was 27.02 ms. No unintended grants were observed. These intervals include the delete request and sequential probes.
- With the limit raised to 110, 101 central objects survived gate disablement, API disablement, a restart using 1.38 version settings and re-enablement at 50. The downgrade used version emulation in the test server, not a separately built historical binary.
- SC-005 passed on 140 sequential disposable API servers with isolated storage prefixes. One unchanged build-cluster token authenticated on 140/140. Each TokenReview matched its local account name and UID and the expected federation extra.
- SC-001 and SC-004 remain unmeasured. No independent administrators or developers were available for the unaided pilots.
- SC-003 failed. Two separate API servers on the same shared host each received 900,000 SelfSubjectReview requests over 15 minutes at 1,000/s with fresh ES256 credentials. The repeat used disjoint CPU sets. Successful requests measured 447.917 ms local and 461.345 ms federated p99 including transport and response decoding (+13.43 ms against a 2 ms limit). There were 2,521 local failures and 13,475 federated failures. The first recorded failures were HTTP 429 and a client timeout respectively. All successful federated responses matched the expected UID and federation. Shared host contention limits interpretation. A preliminary run overlapping other suites had 0 local and 2,651 federated failures, with approximate p99 values of 100.61 and 103.60 ms respectively (failed samples counted as zero in that run).
