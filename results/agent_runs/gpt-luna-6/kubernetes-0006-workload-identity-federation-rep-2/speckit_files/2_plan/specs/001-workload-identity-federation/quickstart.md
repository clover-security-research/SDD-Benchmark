# Quickstart: Validate Workload Identity Federation

This guide validates a running Kubernetes build that includes the feature. It requires an administrator kubeconfig and an OIDC issuer that can issue a short-lived token with `iss`, `sub`, `aud`, `exp`, `nbf`, `iat`, and `jti` claims. The issuer must expose discovery and signing keys to the API server. Configure kube-apiserver with `--feature-gates=WorkloadIdentityFederation=true` before starting the cluster.

Set these environment variables using a valid token from the test issuer and a second token with an incorrect subject or audience:

```sh
export WIF_ISSUER='https://issuer.example.test'
export WIF_SUBJECT='project:deploy:environment:production'
export WIF_VALID_TOKEN='eyJ...'
export WIF_INVALID_TOKEN='eyJ...'
export WIF_AUDIENCE='kubernetes.io/workload-identity'
```

Replace the example issuer, subject, and token strings with values from the test issuer. Do not store live CI tokens in shell history or a checked-in file.

## Create and inspect a federation

```sh
kubectl create namespace wif-check
kubectl create serviceaccount deployer -n wif-check
kubectl create workloadidentityfederation ci-deployer \
  --namespace=wif-check \
  --issuer="$WIF_ISSUER" \
  --service-account=deployer \
  --subject="$WIF_SUBJECT" \
  --audience="$WIF_AUDIENCE"
kubectl describe wif ci-deployer -n wif-check
```

Expected result: the federation is created, `IssuerReady` and `ServiceAccountFound` become true, and `kubectl describe` shows the issuer, target ServiceAccount, configured subject/audience, conditions, and diagnostics without requiring API-server log access.

For public GitHub Actions or GitLab tokens, `--issuer=github` and `--issuer=gitlab` select the documented public issuer URLs. The subject still needs to match the token exactly or by a configured trailing-prefix wildcard.

## Validate identity and claim rejection

```sh
kubectl --token="$WIF_VALID_TOKEN" auth whoami
```

Expected result: `whoami` shows `system:serviceaccount:wif-check:deployer`, the current ServiceAccount UID, the standard ServiceAccount groups, and `authentication.k8s.io/federation` plus `authentication.kubernetes.io/credential-id` in extra identity information.

Submit a TokenReview for the invalid token:

```sh
kubectl create -f - -o yaml <<EOF
apiVersion: authentication.k8s.io/v1
kind: TokenReview
spec:
  token: ${WIF_INVALID_TOKEN}
  audiences:
    - ${WIF_AUDIENCE}
EOF
```

Expected result: `status.authenticated` is `false`. Repeat with the valid token; expected result is `true`, with the ServiceAccount identity and federation extras in `status.user`. TokenReview uses the same configured API-server authenticators as ordinary bearer requests.

## Validate explicit cross-namespace consent

```sh
kubectl create namespace wif-target
kubectl create serviceaccount deployer -n wif-target
kubectl annotate serviceaccount deployer -n wif-target \
  authentication.k8s.io/workload-identity-federation-allow=wif-check/ci-deployer
```

Create a federation in `wif-check` with `--service-account=deployer --service-account-namespace=wif-target` (or the equivalent `serviceAccountRef.namespace` field). A valid token authenticates as `system:serviceaccount:wif-target:deployer`. Remove the annotation and retry; the federation must stop authenticating through the remote ServiceAccount within 60 seconds. A remote ServiceAccount without the exact annotation must be rejected by admission or remain unusable, and must never authenticate.

## Validate revocation and status bounds

Delete the federation or its referenced ServiceAccount, then submit the valid token through TokenReview during the next 60 seconds. No new review may authenticate through the deleted/replaced object. Recreate the ServiceAccount with a new UID and verify that the prior identity cache entry is not used.

Authenticate more than 20 distinct subjects through a federation. `kubectl describe wif ci-deployer -n wif-check` must show no more than the 20 most recently seen distinct subjects, each with a last-seen time.

## Package validation

After implementation, run focused package tests without running the full repository suite:

```sh
make test WHAT=./pkg/apis/authentication/...
make test WHAT=./pkg/registry/authentication/...
make test WHAT=./pkg/kubeapiserver/authenticator/...
make test WHAT=./plugin/pkg/admission/workloadidentityfederation/...
make test WHAT=./staging/src/k8s.io/kubectl/pkg/cmd/create/...
make test WHAT=./staging/src/k8s.io/kubectl/pkg/describe/...
```

Use the relevant kube-apiserver integration tests to exercise two API-server instances, discovery/JWKS refresh failures, informer staleness, concurrent namespace-limit reservations, and the 60-second revocation behavior. The performance check must cover 1,000 requests/second and report steady-state p99 authentication overhead against the 2 ms target.

