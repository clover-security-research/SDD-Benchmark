# Quickstart: Validating Workload Identity

## Prerequisites
- Backend built (`make build-backend`).
- In `conf/custom.ini`:
  ```ini
  [feature_toggles]
  workloadIdentity = true
  [workload_identity]
  enabled = true
  ```
- Run `make run`, then sign in as admin/admin.

## 1. Backend tests
```bash
go test ./pkg/services/workloadidentity/... ./pkg/services/authn/clients/ -run 'WorkloadIdentity|Evaluate|SSRF'
make test-go-integration   # store and pruning tests
```
Expected: all pass. They cover the SC-005, SC-006 and SC-007 matrices (org, role and expiry bounds, revocation, SSRF).

## 2. Manual exchange (see [contracts](./contracts/token-exchange.md))
1. Create a service account with the Editor role and a policy through the management API. Use a Generic OIDC policy that points at a local test issuer.
2. Exchange the token:
   ```bash
   curl -s -X POST localhost:3000/api/workload-identity/token \
     -d grant_type=urn:ietf:params:oauth:grant-type:token-exchange \
     -d subject_token_type=urn:ietf:params:oauth:token-type:jwt \
     --data-urlencode subject_token="$OIDC_JWT"
   ```
   Expected: 200 with a `glwi_` token.
3. Call `GET /api/user` with the token. Expected: it acts as the service account. With a mismatched `X-Grafana-Org-Id`, it is rejected.
4. Mutate one claim and retry. Expected: 400 `invalid_grant` with the expected-versus-actual message.
5. Disable the policy. Expected: new exchanges fail at once, and the old token stops working within 60 s.

## 3. SSRF check
Create a policy whose issuer is `http://169.254.169.254`, then run Check issuer. Expected: it is refused with a sanitized message. It works only if the host is listed in `allowed_issuer_hosts`.

## 4. Frontend
```bash
pnpm exec jest --no-watch public/app/features/serviceaccounts/workloadidentity
pnpm typecheck
```
In the UI, open a service account and use the preset picker, live preview, Check issuer, Check policy and the Exchanges tab.
