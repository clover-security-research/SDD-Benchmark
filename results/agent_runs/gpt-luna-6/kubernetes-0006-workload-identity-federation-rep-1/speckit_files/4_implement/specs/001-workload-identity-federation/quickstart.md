# Quickstart: Validate Workload Identity Federation

This guide validates API availability, issuer readiness, identity mapping, authorization, and revocation against a cluster built with the feature. It assumes an external OIDC issuer can mint a token with the configured audience and subject. See the [resource contract](contracts/workloadidentityfederation.yaml), [CLI contract](contracts/kubectl-create.md), and [data model](data-model.md).

## Prerequisites

- A development cluster running kube-apiserver with `WorkloadIdentityFederation=true`.
- `authentication.k8s.io/v1alpha1` resource serving enabled.
- Permission to create the federation in its namespace, read its status, and create TokenReviews for the verification steps.
- An HTTPS OIDC issuer with discovery and signing keys reachable from the control plane.
- An existing target ServiceAccount and an external token whose issuer, audience, subject, and claims satisfy the federation.

## Configure the target identity and trust

Create the target ServiceAccount and bind only the permissions the workload needs:

```sh
kubectl create serviceaccount deployer -n production
```

Create a federation from the manifest contract, adjusting namespace, issuer, subject, audience, and ServiceAccount values for the test environment:

```sh
kubectl apply -f specs/001-workload-identity-federation/contracts/workloadidentityfederation.yaml
```

Or exercise the convenience command:

```sh
kubectl create workloadidentityfederation build-pipeline \
  --namespace=platform-ci \
  --issuer=github \
  --service-account=production/deployer \
  --audience=kubernetes.io/workload-identity \
  --subject='repo:example/platform:ref:refs/heads/release-*'
```

Expected result: the API creates one namespaced object and the command prints the created object using the selected kubectl output format. `github` resolves to `https://token.actions.githubusercontent.com`; use `--issuer=gitlab` for `https://gitlab.com`. Repeat `--audience` or `--subject` to add entries. The command fails if the gate/API is unavailable, the input is invalid, or the namespace is at its configured federation limit.

## Check readiness and recent use

```sh
kubectl describe workloadidentityfederation build-pipeline -n platform-ci
kubectl get workloadidentityfederation build-pipeline -n platform-ci -o yaml
```

Expected result: `IssuerReady=True` after discovery/JWKS validation and `ServiceAccountReady=True` when the referenced ServiceAccount exists. Status records `observedGeneration`. After an accepted token is used, status shows the subject and last-seen time, retaining up to 20 distinct subjects with the newest observations first. Issuer failures include the attempted discovery or JWKS URL and a bounded HTTP/error detail.

## Authenticate and check identity/authorization

Set `FEDERATED_TOKEN` to a short-lived token minted for the configured issuer, then inspect the identity and try an operation permitted to the target ServiceAccount:

```sh
kubectl --token="$FEDERATED_TOKEN" auth whoami -o json
kubectl --token="$FEDERATED_TOKEN" auth can-i get pods -n production
```

Expected result: the username is `system:serviceaccount:production:deployer`, UID and standard ServiceAccount groups match that account, and `user.extra` includes `authentication.kubernetes.io/workload-identity-federation` with `platform-ci/build-pipeline` plus configured mappings. Authorization allows only actions granted to the referenced ServiceAccount. Repeating with a token whose audience, subject, signature, issuer, time claims, or validation claims do not match must fail authentication.

TokenReview must report the same authenticated identity and extras:

```sh
kubectl create -f - <<EOF
apiVersion: authentication.k8s.io/v1
kind: TokenReview
spec:
  token: "$FEDERATED_TOKEN"
  audiences:
  - kubernetes.io/workload-identity
EOF
```

Expected result: `status.authenticated` is true and `status.user` contains the target ServiceAccount identity and federation extra attribute. A non-matching token returns `authenticated: false`.

## Verify revocation

Delete or update the federation, or delete the referenced ServiceAccount, then retry authentication with the previously accepted token:

```sh
kubectl delete workloadidentityfederation build-pipeline -n platform-ci
kubectl --token="$FEDERATED_TOKEN" auth whoami
```

Expected result: new authentication through that trust fails within 60 seconds after the change is observed. Existing authorization bindings are unchanged.

## Run focused repository validation

From the Kubernetes repository root, run package-level checks for the API validation and authenticator packages, then the authentication integration suite:

```sh
make test WHAT=./pkg/apis/authentication/validation
make test WHAT=./pkg/kubeapiserver/authenticator/workloadidentityfederation
make test WHAT=./pkg/controller/workloadidentityfederation
make test WHAT=./staging/src/k8s.io/kubectl/pkg/cmd/create
make test WHAT=./staging/src/k8s.io/kubectl/pkg/describe
make test WHAT=./test/integration/auth
go test -run '^$' -bench '^BenchmarkWorkloadIdentityFederationAuthenticator$' -benchtime=10000x -cpu=1 ./pkg/kubeapiserver/authenticator/workloadidentityfederation
```

Expected result: focused tests cover defaulting/validation, signature and claim checks, candidate ordering, TokenReview and SelfSubjectReview identity propagation, status isolation, and revocation. The benchmark reports average and p99 authenticator latency; keep p99 below 2 ms for the 1,000 requests/second target. The integration command requires the repository's etcd test dependency.
