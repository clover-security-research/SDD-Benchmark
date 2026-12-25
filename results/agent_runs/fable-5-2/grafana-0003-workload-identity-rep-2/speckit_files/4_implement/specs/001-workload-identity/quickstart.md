# Quickstart: Validating Workload Identity

**Feature**: `001-workload-identity` | Contracts: [token exchange](./contracts/token-exchange.md), [workload token](./contracts/workload-token.md), [management API](./contracts/trust-policy-api.md), [configuration](./contracts/configuration.md) | [Data model](./data-model.md)

This guide proves the feature end to end on a local instance. It is a validation guide, not an implementation guide.

## Prerequisites

- Go and Node versions pinned in `go.mod` and `.nvmrc`; GCC for SQLite.
- `conf/custom.ini`:

  ```ini
  [feature_toggles]
  workloadIdentity = true

  [auth.workload_identity]
  enabled = true
  ```

- A test OIDC issuer served over HTTPS that Grafana trusts. The implementation adds a small test helper (an `httptest` TLS issuer with discovery, JWKS and a token minting function) used by the Go tests; for manual runs any local OIDC issuer with a certificate trusted by the Grafana process works. Below, `$ISSUER` is its URL and `mint` stands for "produce a token from it with these claims".

## Run

```bash
make run                      # backend on localhost:3000, admin/admin
bash -lc 'pnpm start'         # frontend dev server (for UI scenarios)
```

## Automated checks

```bash
go test ./pkg/services/workloadidentity/...
go test -run 'TestWorkloadIdentity' ./pkg/services/authn/clients/
go test -run 'TestIntegrationWorkloadIdentity' ./pkg/services/workloadidentity/database/
go test -run 'TestIntegration.*TrustPolic' ./pkg/services/sqlstore/migrations/...
make lint-go
bash -lc 'pnpm exec jest --no-watch public/app/features/serviceaccounts'
bash -lc 'pnpm typecheck && pnpm lint'
```

Expected: all pass.

## Scenario 1: keyless exchange and use (User Story 1)

1. Create a service account and a policy:

   ```bash
   SA=$(curl -s -u admin:admin -H 'Content-Type: application/json' \
     -d '{"name":"ci-dashboards","role":"Editor"}' localhost:3000/api/serviceaccounts)
   SA_ID=$(echo "$SA" | jq .id); SA_UID=$(echo "$SA" | jq -r .uid)

   curl -s -u admin:admin -H 'Content-Type: application/json' \
     -d "{\"name\":\"deploy-main\",\"issuerKind\":\"oidc\",\"issuer\":\"$ISSUER\",\"audience\":\"http://localhost:3000/\",
          \"conditions\":[{\"claim\":\"repository\",\"operator\":\"equals\",\"value\":\"kestrel/observability-as-code\"}]}" \
     localhost:3000/api/serviceaccounts/$SA_ID/trust-policies
   ```

2. `mint` a token with `aud=http://localhost:3000/`, `repository=kestrel/observability-as-code`, then:

   ```bash
   curl -s localhost:3000/api/workload-identity/token \
     --data-urlencode grant_type=urn:ietf:params:oauth:grant-type:token-exchange \
     --data-urlencode subject_token_type=urn:ietf:params:oauth:token-type:jwt \
     --data-urlencode "subject_token=$PLATFORM_TOKEN"
   ```

   Expected: `200` with `access_token` starting `glwi_`, `token_type` `Bearer`, `expires_in` 3600, the service account UID and `role` `Editor`.

3. `curl -H "Authorization: Bearer $WI_TOKEN" localhost:3000/api/org` → `200`, the service account's org.
4. Same request with `-H 'X-Grafana-Org-Id: 2'` (another org) → `401`. With the token's own org ID → `200`.
5. Repeat step 2 with `lifetime_seconds=60`; after 60 s the token returns `401`.
6. Present an unsigned token, one signed by another key, an expired one → `400 invalid_grant`, description starting `token verification failed:` and containing no policy, service account or org names.

## Scenario 2: self-serve management (User Story 2)

1. As an Editor granted `Admin` on the service account (not org admin), open **Administration → Users and access → Service accounts → ci-dashboards → Trust policies**, add a policy from the GitHub Actions preset. Expected: issuer and audience pre-filled; `repository`, `ref`, `environment` suggested; preview shows the conditions.
2. Save a GitHub Actions policy with no repository condition → refused with the shared-issuer message.
3. Create policies until there are 20; the 21st → `400` naming the limit.
4. As a user with `Edit` only: policies are visible; create, edit, delete and check controls are absent and the API returns `403`.
5. Call `PUT /api/serviceaccounts/<other SA>/trust-policies/<this policy uid>` → `404`.
6. Disable the policy; repeat the Scenario 1 exchange → `400 invalid_grant`.

## Scenario 3: actionable failure (User Story 3)

`mint` a token with `repository=kestrel/other` and exchange. Expected: `invalid_grant` listing policy `deploy-main`, service account `ci-dashboards`, the org ID and name, and `repository: expected "kestrel/observability-as-code", got "kestrel/other"`. With `service_account=<another SA's UID>`, only that account's policies appear.

## Scenario 4: private issuers and pasted keys (User Story 4)

1. On a `kubernetes` policy press **Check issuer** → discovery metadata and keys shown. Point it at an unreachable or non-issuer HTTPS address → status and truncated response shown.
2. Create a `kubernetes` policy with a pasted JWKS and an issuer that does not resolve. A token signed by a pasted key and satisfying the policy exchanges successfully; the server log shows no fetch for that issuer.
3. With a second policy for the same issuer and no pasted keys, the same token never matches the second policy.
4. Rotate the test issuer's key and exchange a token signed with the new key → success; a second unknown `kid` within 30 s fails without another fetch.

## Scenario 5: role mapping (User Story 5)

Service account role `Admin`, mapping `ref == 'refs/heads/main' && 'Admin' || 'Viewer'`.

- Token with `ref=refs/pull/1/merge` → `role` `Viewer`; `POST /api/folders` with it → `403`.
- Token with `ref=refs/heads/main` → `role` `Admin`.
- Service account role `Viewer`, mapping returns `Admin` → `role` `Viewer`.
- Mapping returns `GrafanaAdmin` → `invalid_grant`, and a failed entry with that reason in the history.
- Lower the service account's role to `Viewer` while holding an `Admin` token → the next request with that token is evaluated as `Viewer`.

## Scenario 6: history and Check policy (User Story 6)

1. Open **Exchanges**: the attempts above are listed with time, policy, outcome, reason and claims; successes show token ID, role and expiry. No entry contains a token (also check `workload_identity_exchange` in the database).
2. **Check policy** with a failed history entry → each condition marked, mapped role shown; the exchange list does not grow.
3. **Check policy** with a pasted token → additionally shows verification result.
4. **Tokens** tab lists no workload tokens.

## Scenario 7: controls (User Story 7)

1. As org admin turn Workload Identity off in the service accounts settings → exchange for that org fails; an exchange for a service account in another org still succeeds.
2. Set `enabled = false`, restart → exchange `403 access_denied`; an earlier workload token `401`.
3. Set `max_token_lifetime = 12h`; save a policy with `maxLifetimeSeconds` 46800 → `400`.
4. Disable the service account → exchange fails, and a token issued earlier now returns `401`.
5. Send more than the configured rate of exchanges for one subject → `429` with `Retry-After`. A burst of forged tokens claiming the same subject does not cause genuine exchanges to receive `429`.

## Observability check

`curl -s -u admin:admin localhost:3000/metrics | grep grafana_workload_identity_` shows the four metrics. The server log has one `workloadidentity` line per exchange and request lines for workload-token calls carry `wiTokenId` and attribution fields. `grep -c glwi_ data/log/grafana.log` and a search for the platform token both return nothing.
