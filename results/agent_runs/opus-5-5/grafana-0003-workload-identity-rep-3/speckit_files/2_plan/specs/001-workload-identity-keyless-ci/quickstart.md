# Quickstart: Validating Workload Identity

This guide shows how to confirm that the feature works end to end once it is implemented. It does not describe how to
build the feature. For the API shapes, see:

- [contracts/exchange-api.md](./contracts/exchange-api.md)
- [contracts/trust-policy-api.md](./contracts/trust-policy-api.md)
- [contracts/workload-token.md](./contracts/workload-token.md)
- [contracts/configuration.md](./contracts/configuration.md)

## Prerequisites

- Go and Node versions as pinned in `go.mod` and `.nvmrc`, and GCC for SQLite (see AGENTS.md).
- `jq` and `curl`.
- A local OIDC test issuer. The automated tests use an in-process `httptest` issuer. For manual runs, the helper
  `pkg/services/workloadidentity/testutil/cmd/fakeissuer` (added by the implementation) listens on `127.0.0.1:8099`,
  serves `/.well-known/openid-configuration` and `/jwks`, and prints signed tokens with any claims you pass to
  `POST /mint`.

## 1. Configure and start Grafana

Create `conf/custom.ini`:

```ini
[feature_toggles]
workloadIdentity = true

[workload_identity]
enabled = true
issuer_allowed_hosts = 127.0.0.1
allow_insecure_http_issuers = true
```

Then start the backend:

```bash
make run
go run ./pkg/services/workloadidentity/testutil/cmd/fakeissuer
```

Grafana runs on `localhost:3000` (admin/admin). The `issuer_allowed_hosts` and `allow_insecure_http_issuers` settings
exist only because the fake issuer runs on loopback over HTTP. Leave both unset in the SSRF check in step 7.

## 2. Create a service account and a policy (US1, US3)

Create a service account with the Editor role:

```bash
SA=$(curl -s -u admin:admin -H 'Content-Type: application/json' \
  -d '{"name":"ci-dashboards","role":"Editor"}' localhost:3000/api/serviceaccounts | jq -r .uid)
```

Add a trust policy to it:

```bash
curl -s -u admin:admin -H 'Content-Type: application/json' \
  -d '{"name":"deploy-main","issuerKind":"generic_oidc","issuer":"http://127.0.0.1:8099",
       "audience":"http://localhost:3000","conditions":[{"claim":"repository","operator":"equals","value":"kestrel/oac"}]}' \
  localhost:3000/api/serviceaccounts/$SA/trust-policies | jq
```

**Expected**: `201`, and the response contains the policy DTO.

## 3. Exchange and use a token (US1)

Mint an identity token from the fake issuer:

```bash
IDT=$(curl -s -d '{"iss":"http://127.0.0.1:8099","aud":"http://localhost:3000","sub":"repo:kestrel/oac:ref:refs/heads/main","repository":"kestrel/oac","ref":"refs/heads/main"}' 127.0.0.1:8099/mint)
```

Exchange it for a Grafana workload token:

```bash
WI=$(curl -s localhost:3000/api/workload-identity/token \
  --data-urlencode grant_type=urn:ietf:params:oauth:grant-type:token-exchange \
  --data-urlencode subject_token_type=urn:ietf:params:oauth:token-type:id_token \
  --data-urlencode subject_token="$IDT" | tee /dev/stderr | jq -r .access_token)
```

Call an API with the workload token:

```bash
curl -s -H "Authorization: Bearer $WI" localhost:3000/api/search | jq length
```

**Expected**:

- The exchange returns `200` with `access_token` starting `glwi_`, `token_type=Bearer`, `expires_in=3600`,
  `service_account=$SA` and `role=Editor`.
- The search call succeeds.
- `GET /api/serviceaccounts/$SA/tokens` does **not** list the workload token (FR-027).

## 4. Failure messages (US2, SD-2)

Mint a token from a different repository (`"repository":"kestrel/other"`), then:

1. Exchange it **with** `service_account=$SA`.
   **Expected**: `400 invalid_grant`. The description contains
   `repository: expected "kestrel/oac", got "kestrel/other"` and names the policy, the service account and the org.
2. Exchange it **without** `service_account`.
   **Expected**: a generic message with `iss`, `aud` and `sub`, plus the hint to pass `service_account`. It contains no
   policy, service account or org name.
3. Exchange a token with a tampered signature.
   **Expected**: `token verification failed: signature`.
4. Exchange a token from an unknown issuer.
   **Expected**: the same generic text as item 2 (only `iss`, `aud` and `sub` differ), and the fake issuer's access log
   shows **no** request.

## 5. Role mapping and cap (US4, SD-3)

1. Set `roleMapping` to `ref == 'refs/heads/main' && 'Admin' || 'Viewer'` on the Editor service account.
   **Expected**: the save is rejected with `400 workload-identity.role-mapping-exceeds-sa-role`.
2. Raise the service account to Admin and save the same mapping again. Then exchange tokens with
   `ref=refs/pull/7/merge` and with `ref=refs/heads/main`.
   **Expected**: the roles are `Viewer` and `Admin`.
3. Lower the service account to Viewer, wait 60 seconds or less, and call `/api/dashboards/db` (a POST) with the
   earlier Admin workload token.
   **Expected**: `403`, because the effective role is now Viewer.

## 6. Revocation (US8, SC-005)

Issue a token, then do each of the following in turn. After each one, poll `GET /api/search` with the token every
5 seconds.

- disable the policy;
- delete the policy;
- disable the service account;
- set the org switch off with `PUT /api/org/workload-identity` and `{"enabled":false}`.

**Expected**:

- The token returns `401` within 60 seconds in every case.
- The `glsa_` tokens in the same org keep working when the org switch is off.

## 7. SSRF protection (SD-5)

Remove `issuer_allowed_hosts` from the config and restart Grafana. Then run Check issuer:

```bash
curl -s -u admin:admin -H 'Content-Type: application/json' -d '{"issuer":"http://169.254.169.254"}' \
  localhost:3000/api/serviceaccounts/$SA/trust-policies/check-issuer
```

**Expected**: `{"ok":false,"step":"discovery","reason":"blocked_destination"}`. The response contains no body content
from the target. The same result comes back for `http://127.0.0.1:8099`, and for a public host whose
`jwks_uri` points at `127.0.0.1`.

## 8. Shared-issuer pinning (SD-1)

Save a policy with issuer `https://token.actions.githubusercontent.com` and `conditions: []`.

**Expected**: `400 workload-identity.unpinned-shared-issuer`.

Then save the same policy with `{"claim":"repository","operator":"glob","value":"*"}`.

**Expected**: this is rejected too.

## 9. Multi-org ambiguity (US9, SD-7)

Create a matching policy on service accounts in two orgs.

1. Exchange without `service_account`.
   **Expected**: `400` with the ambiguous message.
2. Exchange with each service account UID.
   **Expected**: each token works in its own org.
3. Send `X-Grafana-Org-Id: <other org>` with one of those tokens.
   **Expected**: `401 workload-identity.org-mismatch`.

## 10. History and Check policy (US7, SD-6)

1. `GET /api/serviceaccounts/$SA/workload-exchanges`.
   **Expected**: the earlier attempts, newest first, with claims, and no `subject_token` field anywhere.
2. `POST …/trust-policies/<uid>/check` with `{"token":"$IDT"}`.
   **Expected**: the result of each condition and the effective role, with no new history row.

## Automated suites

```bash
go test ./pkg/services/workloadidentity/...                      # unit tests
go test ./pkg/services/authn/clients/ -run TestWorkloadIdentity   # authn client
go test ./pkg/tests/api/workloadidentity/ -run TestIntegration    # end-to-end API (SQLite)
make test-go-integration-postgres                                 # store tests on the SQL matrix
pnpm exec jest --no-watch public/app/features/serviceaccounts/workloadIdentity
make lint-go && pnpm typecheck && pnpm lint
```

**Expected**: all suites pass. The migration golden test passes only after a human has regenerated
`testdata/migration_ids.txt` (see research R-02).
