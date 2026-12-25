# Quickstart: Validate Workload Identity end to end

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Contract**: [contracts/workload-identity-api.yaml](./contracts/workload-identity-api.yaml) | **Data model**: [data-model.md](./data-model.md)

This guide proves the feature works in a running instance. It is a validation script, not an implementation guide. Implementation tasks live in `tasks.md`.

## Prerequisites

- A checkout of this repository on the feature branch with the backend and frontend changes applied.
- Go and Node versions as pinned in `go.mod` and `.nvmrc`.
- `openssl` and `curl` on the PATH.
- An org admin account (`admin`/`admin` on a local dev instance) and a service account the admin can manage.
- A local test issuer. The guide uses a pasted key set (the Kubernetes path, FR-013), so no network issuer is needed.

## 1. Generate code and start the instance

```bash
make gen-feature-toggles                 # after the workloadIdentity flag is registered
make gen-go                              # only if service init (Wire) changed
make run                                 # backend on http://localhost:3000
pnpm start                               # frontend dev server, in a second terminal
```

Enable the feature for the local instance, either in `conf/custom.ini` or with environment overrides:

```bash
export GF_FEATURE_TOGGLES_ENABLE=workloadIdentity
export GF_AUTH_WORKLOAD_IDENTITY_ENABLED=true
```

**Expected**: Grafana starts. `GET /api/frontend/settings` lists `workloadIdentity` as enabled. Without the flag, the routes in section 3 return 404.

## 2. Create a service account and a test key pair

```bash
BASE=http://localhost:3000
AUTH=admin:admin

SA_UID=$(curl -s -u $AUTH -H 'Content-Type: application/json' \
  -d '{"name":"ci-deployer","role":"Editor"}' $BASE/api/serviceaccounts | jq -r .uid)

openssl ecparam -name prime256v1 -genkey -noout -out /tmp/wi-test-key.pem
openssl ec -in /tmp/wi-test-key.pem -pubout -out /tmp/wi-test-pub.pem
```

Build a JWKS from the public key (an EC `P-256` JWK with `kid` and `alg: ES256`). Keep the `kid`, because the policy and the test token must match it.

**Expected**: `SA_UID` is set. The key files exist. The JWKS is ready to paste.

## 3. Create a trust policy (US2, FR-001 to FR-008)

```bash
curl -s -u $AUTH -H 'Content-Type: application/json' \
  -d '{
    "name": "ci-main",
    "issuer": "https://wi-test.example.invalid",
    "issuerType": "kubernetes",
    "audience": "http://localhost:3000",
    "conditions": [{"claim": "sub", "operator": "equals", "value": "system:serviceaccount:ci:deployer"}],
    "roleMapping": "",
    "maxLifetimeSeconds": 3600,
    "pastedKeySet": { "keys": [ /* the JWK from step 2 */ ] },
    "enabled": true
  }' $BASE/api/serviceaccounts/$SA_UID/trust-policies
```

**Expected**: HTTP 201 with a `uid` and `enabled: true`. Creating a 21st policy on the same service account returns 422 with a message stating the limit (FR-001).

Negative checks:
- A role mapping that returns an unknown role (for example `"Owner"`) is refused with 422 and the message names the problem (FR-008, US3.4).
- A non-`https` issuer is refused.

## 4. Check the policy without issuing a token (US2.5, FR-030)

Sign a test identity token with the key from step 2. The payload must include `iss`, `aud` (the policy audience), `sub`, `iat`, `nbf`, `exp`, and the `kid` header. Then:

```bash
curl -s -u $AUTH -H 'Content-Type: application/json' \
  -d "{\"policyUid\": \"$POLICY_UID\", \"token\": \"$ID_TOKEN\"}" \
  $BASE/api/serviceaccounts/$SA_UID/trust-policies/check
```

**Expected**: `passed: true`, each condition listed with its expected and actual values, and `resultingRole: Editor` (the service account role, because the mapping is empty). No `glwi_` token appears in the response, and no row is added to the service account's token list.

## 5. Exchange the identity token (US1, FR-009 to FR-016)

```bash
curl -s -H 'Content-Type: application/json' \
  -d "{\"token\": \"$ID_TOKEN\", \"serviceAccount\": \"$SA_UID\"}" \
  $BASE/api/workload-identity/token
```

**Expected**: HTTP 200 with `access_token` beginning `glwi_`, `token_type: Bearer`, `expires_in <= 3600`, `service_account`, and `role: Editor`.

Negative checks (each expected to be refused with `invalid_grant`, HTTP 400):

| Case | Expected reason | Spec |
| --- | --- | --- |
| `sub` changed so the condition fails, with `serviceAccount` named | Names the policy, the service account, `sub` expected and actual | FR-016, US4.1 |
| Same token without `serviceAccount` | Names the failed check type only and says to name a service account for full details. No policy name or expected value. | FR-017, US4.4 |
| Expired token (`exp` in the past beyond 60 s skew) | Says expired. No policy details. | FR-018, US4.2 |
| Bad signature (signed with another key) | Says the signature could not be verified. No policy details. | FR-018, US4.3 |
| `alg: none` or `HS256` header | Refused before key lookup | FR-011 |
| Audience not matching the policy | Refused even if all conditions match | FR-004, edge case |
| Malformed token string | "token could not be read". The attempt is in the server log. It is not in history because no service account is attributable. | Edge case, research R10 |

Rate limit (FR-019): send 601 valid exchanges for one issuer and subject within a minute. The 601st returns HTTP 429 with `Retry-After`. Note that the limit is per process (research R9).

## 6. Use the access token (US1.4, FR-020 to FR-023)

```bash
curl -s -H "Authorization: Bearer $ACCESS_TOKEN" $BASE/api/user
```

**Expected**: The response identifies the service account, not a user. The role matches the token's role.

Org isolation (FR-021, SC-007): send the same token with `X-Grafana-Org-Id` set to a different org. **Expected**: refused.

Attribution (FR-023): check the request log entry. It must include `repository`, `ref`, `run_id`, `project`, `pipeline`, `workload_sub` and `workload_iss` when those claims were in the identity token. Tokens and claim values not on the attribution list must not appear.

## 7. Exchange history (US5, FR-026 to FR-028)

```bash
curl -s -u $AUTH "$BASE/api/serviceaccounts/$SA_UID/workload-exchanges?limit=10"
```

**Expected**: Newest first. Each row has time, policy name, outcome and reason. No row includes `presentedToken`.

Fetch one detail as admin and as a read-only user. **Expected**: the admin sees `presentedToken`; the read-only user sees claims and outcome only (FR-027, US5.4).

Retention (FR-028): push 501 exchanges for one service account and confirm the count stabilizes at 500 (within 10 minutes; the implementation trims on write, so it is immediate).

## 8. Disable and delete (FR-024, SC-006)

```bash
curl -s -u $AUTH -X PATCH -H 'Content-Type: application/json' \
  -d '{"enabled": false}' $BASE/api/serviceaccounts/$SA_UID/trust-policies/$POLICY_UID
```

**Expected**: The next exchange using this policy is refused. The access token issued in step 5 still works until it expires (spec Assumptions). Re-enable and the exchange succeeds with no other change.

## 9. Org switch (US6.3, FR-033)

```bash
curl -s -u $AUTH -X PUT -H 'Content-Type: application/json' -d '{"enabled": false}' $BASE/api/org/workload-identity
```

**Expected**: Exchanges for the org's service accounts are refused with a reason saying the feature is off for the organization. Set `enabled: true` again and the same exchange succeeds with no policy change (US6.4).

## 10. Check issuer (US2.3, US2.4, FR-029)

```bash
curl -s -u $AUTH -H 'Content-Type: application/json' \
  -d '{"issuer": "https://unreachable.example.invalid", "issuerType": "oidc"}' \
  $BASE/api/serviceaccounts/$SA_UID/trust-policies/check-issuer
```

**Expected**: `reachable: false` with a connection error. For a reachable issuer that returns HTTP 404 on discovery, the status and a truncated body are shown.

## 11. Metrics and logs (FR-036, FR-037)

```bash
curl -s $BASE/metrics | grep grafana_workload_identity_
```

**Expected**: `exchanges_total`, `exchange_duration_seconds`, `issuer_fetch_failures_total` and `tokens_issued_total` are present, with bounded labels (`issuer_type`, `outcome`, `role`). The issuer URL and subject must not appear as labels.

## 12. Frontend (separate PR, per AGENTS.md)

Open the service account page as a user with Admin on the service account but without org admin rights. Confirm the "Trust policies" and "Exchanges" tabs appear. Create a GitHub Actions policy using the preset and confirm the issuer, suggested conditions and audience are filled in.

**Expected**: The policy saves. Check issuer and Check policy return results and issue no token. A user with read-only access sees the tabs but no create, edit, delete or check controls (US2.6).

## Automated checks

```bash
go test -run TestWorkloadIdentity ./pkg/services/workloadidentity/...
go test -run TestWorkloadIdentityVerifier ./pkg/services/authn/clients/
make test-go-integration                 # TestIntegration* store tests across the DB matrix
pnpm exec jest --no-watch public/app/features/serviceaccounts/workloadIdentity
pnpm e2e:playwright e2e/ --grep "workload identity"
```

**Expected**: All pass. Timing-sensitive tests (key cache TTL, the 30-second refresh floor, rate-limit windows) use `testing/synctest`, not sleeps.

## Cleanup

```bash
curl -s -u $AUTH -X DELETE $BASE/api/serviceaccounts/$SA_UID
rm -f /tmp/wi-test-key.pem /tmp/wi-test-pub.pem
```

**Expected**: Deleting the service account removes its trust policies and exchange history (data model, state transitions).
