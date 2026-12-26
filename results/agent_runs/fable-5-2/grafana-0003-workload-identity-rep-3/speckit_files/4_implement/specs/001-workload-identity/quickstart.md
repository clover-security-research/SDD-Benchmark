# Quickstart: validating Workload Identity

**Feature**: `001-workload-identity` | Contracts: [token exchange](./contracts/token-exchange.md), [workload token](./contracts/workload-token.md), [management API](./contracts/management-api.md), [configuration](./contracts/configuration.md) | Data: [data-model.md](./data-model.md)

This is a guide for proving the feature works once it is built. It contains no implementation.

## Prerequisites

- Go and Node at the versions pinned in `go.mod` and `.nvmrc`; GCC for SQLite.
- `conf/custom.ini`:

  ```ini
  [feature_toggles]
  workloadIdentity = true

  [service_accounts.workload_identity]
  enabled = true
  ; only for scenario 5, which uses an issuer on a private address
  allowed_private_issuer_destinations = 127.0.0.1
  ```

- A test issuer: any small OIDC issuer that serves `/.well-known/openid-configuration` and a key set over HTTPS and can sign tokens with chosen claims. The backend tests include one as a test helper; for manual runs use the same helper or a real GitHub Actions job.

## Run

```bash
make run                                   # backend on localhost:3000, admin/admin
bash -lc 'pnpm start'                      # frontend
```

## Automated checks

```bash
go test ./pkg/services/serviceaccounts/workloadidentity/...
go test -run 'TestWorkloadIdentity' ./pkg/services/authn/clients/
go test -run 'TestWorkloadIdentity' ./pkg/services/authz/...
go test -run 'TestIntegrationWorkloadIdentity' ./pkg/services/serviceaccounts/workloadidentity/...
go test -run 'TestMigrations' ./pkg/services/sqlstore/migrations/
bash -lc 'pnpm exec jest --no-watch public/app/features/serviceaccounts'
make lint-go
bash -lc 'pnpm lint && pnpm typecheck'
```

Expected: all pass.

## Scenarios

Each maps to a user story in [spec.md](./spec.md). `$SA` is a service account UID, `$TOKEN` a token from the test issuer.

### 1. Exchange and use (US1)

1. Create a service account with role Editor and, on it, a trust policy for the test issuer with one condition the token meets.
2. Exchange:

   ```bash
   curl -s http://localhost:3000/api/workload-identity/token \
     -d grant_type=urn:ietf:params:oauth:grant-type:token-exchange \
     -d subject_token_type=urn:ietf:params:oauth:token-type:jwt \
     --data-urlencode "subject_token=$TOKEN" \
     -d "service_account=$SA"
   ```

   Expected: 200 with `access_token` starting `glwi_`, `expires_in` 3600, the service account UID and role `Editor`.
3. `curl -H "Authorization: Bearer $GLWI" http://localhost:3000/api/org` → 200, the service account's organization.
4. Repeat step 2 with `-d lifetime=60`, wait past expiry, repeat step 3 → 401.
5. Exchange a token with a wrong audience, an expired token, and a token signed by another key → 400 `invalid_grant` each, no token.

### 2. Self-service and permission boundary (US2)

1. As an Editor user with *Admin* on one service account: create, edit, disable, enable and delete a policy → all succeed.
2. As the same user on another service account, and using the first policy's UID under another service account's URL, and from another organization → 403 or 404, never data.
3. Create 20 policies, then a 21st → 400 naming the limit.
4. Save a GitHub Actions policy with no condition, and one whose only condition is `ref` → 400 with the explanation. Add `repository equals <owner>/<repo>` → saved.

### 3. Error messages (US3)

1. Exchange a valid token failing one condition, naming the service account → `invalid_grant` naming the policy, the service account, the claim and the token's value, with an `exchange_ref`; the expected value is absent.
2. Open the service account's *Exchanges* tab → the attempt is listed with expected and actual values.
3. Same token without `service_account` → the generic "no policy accepted" text with the token's `iss`, `aud`, `sub`; no policy or service account names.
4. Same token naming a service account UID that does not exist → the same text as step 3.
5. A token with a bad signature → a message about verification only.

### 4. Role mapping (US4)

1. Service account role Admin; mapping returning `Viewer` for one claim value and `Admin` for another.
2. Exchange a token of each kind. With the Viewer token, `POST /api/folders` → 403, and creating a folder through `/apis/folder.grafana.app/...` → 403. With the Admin token both succeed.
3. Set the service account's role to Viewer; the Admin token's writes are refused on the next request.
4. A mapping returning `Owner`, and one returning a number → exchange fails and the reason is in the history.

### 5. Private issuers (US5)

1. With the test issuer on `127.0.0.1` and that address permitted: **Check issuer** shows metadata and keys; an exchange succeeds.
2. Remove the address from `allowed_private_issuer_destinations`, restart: Check issuer reports `not_permitted`; the test issuer's access log shows no request.
3. Point a policy at a permitted public HTTPS address that redirects to `http://169.254.169.254/` → `not_permitted` or `redirect`; no content shown.
4. Point Check issuer at a URL that returns arbitrary text → `invalid_metadata`; the text is not in the response.
5. Kubernetes policy with a pasted key set and an unreachable issuer → exchange succeeds without any fetch. A second policy with the same issuer on another service account, without pasted keys, does not accept the same token.
6. Rotate the test issuer's key and exchange a token signed with the new key → succeeds with no change in Grafana.

### 6. History and Check policy (US6)

1. After one success and one failure, the *Exchanges* tab lists both; the success shows token ID, role and expiry.
2. Run **Check policy** on the failed entry → the failing condition is shown; edit the policy and run again → accepted, with the resulting role; the history has no new entry and no token was returned.
3. Search the database rows of `sa_token_exchange` for the presented token and the issued token → neither is present.
4. The *Tokens* tab does not list workload tokens.

### 7. Turning it off (US7)

1. Issue a token; disable the policy → a new exchange fails at once; the issued token gets 401 within one minute.
2. Repeat with: deleting the policy; disabling the service account (immediate); the organization switch (other organizations unaffected); editing the policy's conditions.
3. Set `enabled = false` and restart → the exchange and management routes answer 404, an existing `glwi_` token gets 401, and the UI shows no trust-policy section or *Exchanges* tab.

## Security checks (SC-007)

| Check | Expected |
|-------|----------|
| Token with `alg: none`, HS256 signed with the issuer's public key, or carrying `jwk` / `jku` headers | Refused |
| A workload token, an ID token or a plugin access token as `subject_token` | Refused |
| An ID token sent as `Bearer glwi_<id token>` | 401 |
| A workload token (with and without prefix) in `X-Access-Token` or `X-Grafana-Id` | Refused |
| Workload token with `X-Grafana-Org-Id` of another organization, or an `/apis` namespace of another organization | 401 |
| Two policies in different organizations accept the same token, no `service_account` | Fails asking for the service account |
| Audience that is a prefix or substring of the policy's audience | Refused |
| 1,000 failed exchanges with distinct subjects naming one service account | Failure rows stay within the write budget; successes remain listed |
| 1,000 unverified requests from one address | 429 after the limit; no issuer fetches beyond one per 30 seconds |
| Token from an issuer no policy names | Generic failure; no outbound request |
| Role-capped token on a deployment whose AuthZ engine cannot carry a role bound | 403 on routes authorized by that engine |

## Performance check (SC-005)

Run the same request burst with a service-account token and with a workload token against `GET /api/org`, with `[database] log_queries` or the `db_call_count` request-log field on. Expected: the count per request with a workload token is not higher.
