# Quickstart: Validating Workload Identity

**Feature**: `001-workload-identity` | **Date**: 2026-12-24

How to prove the feature works end to end once it is implemented. Interface details are in [contracts/](./contracts/); entities in [data-model.md](./data-model.md). This is a run-and-verify guide, not an implementation guide.

## Prerequisites

- Go and Node.js at the versions pinned in `go.mod` and `.nvmrc`; GCC for the SQLite build.
- `curl` and `jq`.
- A way to mint test identity tokens. The implementation adds a test issuer under `pkg/services/serviceaccounts/workloadidentity/witest/` (an in-process OIDC issuer used by the Go tests) with a small command wrapper for manual runs. The commands below assume it prints a key set with `jwks` and signs a token with `token --claims '<json>'`; adjust to the wrapper's actual flags.

## Setup

1. Enable the feature in `conf/custom.ini`:

   ```ini
   [feature_toggles]
   workloadIdentity = true

   [workload_identity]
   enabled = true
   ```

2. Start the backend: `make run` (http://localhost:3000, `admin`/`admin`).

3. Create a service account with role Admin and note its `id` and `uid`:

   ```bash
   curl -s -u admin:admin -H 'Content-Type: application/json' \
     -d '{"name":"ci-dashboards","role":"Admin"}' \
     http://localhost:3000/api/serviceaccounts | tee /tmp/sa.json
   SA_ID=$(jq -r .id /tmp/sa.json); SA_UID=$(jq -r .uid /tmp/sa.json)
   ```

## Scenario 1 — Keyless exchange and API call (US1, no outbound network)

Uses a Kubernetes policy with a pasted key set, so no issuer needs to be reachable.

1. Create the policy (`JWKS` holds the test issuer's public key set):

   ```bash
   curl -s -u admin:admin -H 'Content-Type: application/json' \
     -d "$(jq -n --argjson jwks "$JWKS" '{
           name:"operator", issuerKind:"kubernetes",
           issuer:"https://kubernetes.default.svc.cluster.local",
           audience:"http://localhost:3000/",
           conditions:[{claim:"sub",operator:"equals",value:"system:serviceaccount:grafana:grafana-operator"}],
           jwks:$jwks }')" \
     http://localhost:3000/api/serviceaccounts/$SA_ID/trust-policies
   ```

   **Expect** `201` with the policy and a `warnings` array.

2. Mint a matching token (`iss`, `aud`, `sub` as above, `exp` a few minutes ahead) into `$ID_TOKEN` and exchange it:

   ```bash
   curl -s -X POST http://localhost:3000/api/workload-identity/token \
     --data-urlencode 'grant_type=urn:ietf:params:oauth:grant-type:token-exchange' \
     --data-urlencode 'subject_token_type=urn:ietf:params:oauth:token-type:id_token' \
     --data-urlencode "subject_token=$ID_TOKEN" | tee /tmp/wt.json
   WT=$(jq -r .access_token /tmp/wt.json)
   ```

   **Expect** `200`, `access_token` starting with `glwi_`, `token_type: Bearer`, `expires_in: 3600`, `service_account` equal to `$SA_UID`, `role: Admin`, and a `Cache-Control: no-store` header.

3. Call the API with it:

   ```bash
   curl -s -H "Authorization: Bearer $WT" http://localhost:3000/api/org
   curl -s -o /dev/null -w '%{http_code}\n' -H "Authorization: Bearer $WT" -H 'X-Grafana-Org-Id: 999' http://localhost:3000/api/org
   curl -s -u admin:admin http://localhost:3000/api/serviceaccounts/$SA_ID/tokens
   ```

   **Expect** the org of the service account; `401` for the other org; an empty token list (the workload token is not listed).

4. Mint a token with a different `sub` and exchange it. **Expect** `400` `invalid_grant`, level-2 description (no policy, service account or org named). Repeat with `service_account=$SA_UID`. **Expect** the level-3 block naming the policy and the failed `sub` check.

5. Exchange a token signed by a different key, an expired token, and one without `exp`. **Expect** `400` `invalid_grant` with only the fixed level-1 sentence each time.

## Scenario 2 — Role mapping and the role ceiling (US4)

1. Update the policy with `"roleMapping": "ref == 'refs/heads/main' && 'Admin' || 'Viewer'"`.
2. Exchange a token with `ref: refs/heads/main` → **expect** `role: Admin`. Exchange one with another `ref` → **expect** `role: Viewer`.
3. With the Viewer token, attempt a write on a legacy route and on an `/apis` route (for example create a folder each way). **Expect** `403` on both.
4. Patch the service account's role to Viewer. Within a few seconds the Admin token from step 2 must also get `403` on writes.
5. Set a mapping that returns nothing for the token (`"roleMapping": "missing_claim"`). **Expect** the exchange to fail with `role mapping produced no role`.

## Scenario 3 — Withdrawing trust (US7)

With a freshly issued token `$WT` for each step:

| Action | New exchange | Existing `$WT` |
|---|---|---|
| `PUT` policy with `enabled:false` | fails at once | `401` within 60 s |
| Re-enable the policy | succeeds, new token works | old `$WT` still `401` |
| Disable the service account (`PATCH … {"isDisabled":true}`), then re-enable | fails while disabled | old `$WT` still `401` after re-enable |
| `POST …/exchanges/{entry}/revoke` on the success entry | unaffected | `401` within 60 s |
| `PUT /api/org/workload-identity {"enabled":false}` | fails at once | `401` within 60 s |
| Delete the policy / the service account | fails at once | `401` within 60 s |

## Scenario 4 — Self-service and isolation (US2)

1. Create an Editor user; grant them **Admin** on `ci-dashboards` only. Create a second service account `other`.
2. As that user: create, update, disable and delete a policy on `ci-dashboards` → **expect** success.
3. As that user: list or create policies on `other`; address `other`'s policy UID under `ci-dashboards`' path; call `PUT /api/org/workload-identity` → **expect** `403`, `404`, `403`.
4. As a user with only **Edit** on `ci-dashboards`: list policies and history → `200`; create, check or revoke → `403`.
5. Create a 21st policy → `400` naming the limit. Create a GitHub Actions policy with no conditions, and one with `repository glob */dashboards` → `400` with the pinning explanation.

## Scenario 5 — Issuer safeguards (US5)

1. `POST …/trust-policies/check-issuer` with `{"issuer":"https://token.actions.githubusercontent.com"}` (needs internet) → **expect** `ok: true`, `jwksUri`, key list.
2. With `{"issuer":"https://169.254.169.254"}`, `https://127.0.0.1:8443`, `https://10.0.0.1` → **expect** `ok: false`, `failure: destination_not_permitted`, and no connection attempt (confirm with a listener or packet capture on loopback).
3. Create a policy for one of those issuers → `400`, destination not permitted.
4. Start the test issuer on loopback over TLS, add its `host:port` to `allowed_private_issuers`, restart. Check issuer → `ok: true`. Exchange a token from it → `200`. Rotate the test issuer's key and exchange a token signed with the new key → `200` without any admin action (within the 30 s refresh rule).
5. Exchange a token whose `iss` is an address with no policy → level-1 failure and no outbound request.

## Scenario 6 — History and checks (US6)

1. After Scenario 1, `GET /api/serviceaccounts/$SA_ID/exchanges` → **expect** the success and the named failure, each with claims, reason and reference; the success shows token ID, role and expiry. Search the response and the server log for `$ID_TOKEN` and `$WT` → **expect** no occurrence.
2. `POST …/trust-policies/{uid}/check` with `{"entry":"<failure entry uid>"}` and with `{"token":"…"}` → **expect** per-check results and `wouldIssue`; the history has no new entry afterwards.

## Scenario 7 — Operator controls (US8)

1. Remove `enabled = true` and restart → exchange endpoint and management routes return `404`; any `glwi_` token gets `401`.
2. With `max_workload_token_lifetime = 12h`, save a policy with `maxLifetimeSeconds: 46800` → `400`.
3. After a request made with a workload token carrying attribution, find `wiRepository`/`wiRef`/`wiRunId` in the "Request Completed" log line.
4. `curl -s -u admin:admin http://localhost:3000/metrics | grep grafana_workload_identity_` → the four metrics, with no label value taken from a token.

## Automated verification

```bash
# Unit tests (policy evaluation, issuer guard and cache, token, exchange, snapshot)
go test ./pkg/services/serviceaccounts/workloadidentity/...

# Request authentication and role ceiling
go test -run 'TestWorkloadIdentity|TestApplyWorkloadTokenRole' ./pkg/services/authn/...

# Management API and permissions
go test -run 'TrustPolic|Exchange' ./pkg/services/serviceaccounts/api/ ./pkg/services/accesscontrol/ossaccesscontrol/

# Store and migrations across databases
make devenv sources=postgres_tests,mysql_tests
go test -run 'TestIntegrationWorkloadIdentity' ./pkg/services/serviceaccounts/workloadidentity/...
make test-go-integration-postgres

# Generated code and lint are current
make gen-go && make gen-feature-toggles && make swagger-gen && git diff --exit-code
make lint-go

# Frontend (frontend PR)
pnpm exec jest --no-watch public/app/features/serviceaccounts
pnpm typecheck && pnpm lint
```

**Expected**: all pass; `git diff --exit-code` is clean after regeneration.
