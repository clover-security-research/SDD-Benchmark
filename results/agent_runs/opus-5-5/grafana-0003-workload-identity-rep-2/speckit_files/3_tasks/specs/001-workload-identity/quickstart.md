# Quickstart & Validation Guide: Workload Identity

**Feature**: `001-workload-identity` | **Contracts**: [exchange-api](./contracts/exchange-api.md), [management-api](./contracts/management-api.md), [workload-token](./contracts/workload-token.md), [configuration](./contracts/configuration.md) | **Model**: [data-model.md](./data-model.md)

This guide shows how to check that the feature works end to end. It does not cover how to build it.

## 1. Prerequisites

- Go (version from `go.mod`), GCC, and Node/pnpm (version from `.nvmrc`), as listed in `AGENTS.md`.
- `curl` and `jq`.
- A way to mint test OIDC tokens. The backend test helper `pkg/tests/api/workloadidentity/testissuer` (added by this feature) serves discovery and JWKS over TLS and signs tokens with chosen claims. Run it standalone with:

  ```bash
  go run ./pkg/tests/api/workloadidentity/testissuer --addr 127.0.0.1:8443 --out /tmp/wi-issuer
  # prints the issuer URL and writes ca.pem; mint tokens with:
  go run ./pkg/tests/api/workloadidentity/testissuer mint --issuer https://127.0.0.1:8443 \
     --aud http://localhost:3000 --claim repository=kestrel/observability-as-code --claim ref=refs/heads/main
  ```

## 2. Configure and run

`conf/custom.ini`:

```ini
[feature_toggles]
workloadIdentity = true

[workload_identity]
enabled = true
```

Add the test issuer's `ca.pem` to the system trust store, or set `SSL_CERT_FILE`, so that Grafana can fetch from it. Then start Grafana with `make run` (backend, `admin/admin`) and `pnpm start` (frontend).

```bash
export GF=http://localhost:3000
SA=$(curl -s -u admin:admin -H 'Content-Type: application/json' \
  -d '{"name":"ci-dashboards","role":"Admin"}' $GF/api/serviceaccounts | jq -r .uid)
```

## 3. Validation scenarios

The **Expect** lines are the pass criteria. In the list, "US" means user story and "FR" means functional requirement from [spec.md](./spec.md).

### V1 — Generic issuer, keyless call (US1, FR-013/017/023)

1. Create a Generic OIDC policy for the test issuer with condition `repository equals kestrel/observability-as-code` (POST `…/trust-policies`, see [management-api](./contracts/management-api.md)).
2. Mint a token as described in §1 and exchange it:

   ```bash
   curl -s $GF/api/workload-identity/token \
     -d grant_type=urn:ietf:params:oauth:grant-type:token-exchange \
     -d subject_token_type=urn:ietf:params:oauth:token-type:id_token \
     --data-urlencode subject_token="$OIDC" | tee /tmp/x.json
   curl -s -H "Authorization: Bearer $(jq -r .access_token /tmp/x.json)" $GF/api/search?limit=1
   ```

   **Expect**: `access_token` starts with `glwi_`, `expires_in` is `3600`, `role` is `Admin`, and the search call returns `200`.
3. Mint a token with `repository=kestrel/other-repo`. **Expect**: `400 invalid_grant` and `no trust policy matched: repository: got "kestrel/other-repo". Reference: wix_…`. The response contains no policy, service account or org names (US3-3).
4. Tamper with one character of the signature, mint with `--alg HS256`, `--alg none`, and `--exp -2m`. **Expect** for each: `signature/expiry check failed`.

### V2 — Role mapping and ceiling (US2, FR-006/012)

Set `roleMapping` to `ref == 'refs/heads/main' && 'Admin' || 'Viewer'`. Exchange with `ref=refs/heads/main`. **Expect**: `Admin`. Exchange with `ref=refs/pull/1/merge`. **Expect**: `Viewer`, and `POST /api/dashboards/db` with that token returns `403`. Change the service account's role to `Viewer` and exchange from `main`. **Expect**: `Viewer`. Save `roleMapping: "ref =="`. **Expect**: `400 workloadidentity.invalid-role-mapping`.

### V3 — Preset safety (US5, FR-008/009)

- A `github_actions` policy with only `ref equals refs/heads/main`. **Expect**: `400 owner-pin-required`.
- The same policy with `repository glob kestrel/*`. **Expect**: `200`. With `repository glob */repo`. **Expect**: `400`.
- A `generic_oidc` policy with issuer `https://token.actions.githubusercontent.com/`. **Expect**: `400 reserved-issuer`.
- A `kubernetes` policy with no conditions and without `acknowledgeUnrestricted`. **Expect**: `400`. With the flag set. **Expect**: `200`. In the UI, a confirmation modal is shown first.

### V4 — Diagnostics and history (US3, FR-019/030/031)

- Exchange a non-matching token **with** `service_account=$SA`. **Expect**: the error's reference ID appears in `GET /api/serviceaccounts/$SA/exchanges` and on the **Exchanges** tab, with expected and actual values and the claims, and with no raw token anywhere in the response.
- Repeat **without** `service_account`. **Expect**: no new history row, and only a server log line under logger `workloadidentity`.
- Run `grep -c "$OIDC" data/log/grafana.log`. **Expect**: `0`.

### V5 — Kubernetes and Check issuer (US4, FR-010/011/011a/028)

- **Check issuer** against the test issuer. **Expect**: `ok` for both steps, and the key IDs are listed.
- **Check issuer** against `https://169.254.169.254`. **Expect**: `error: blocked_address`, and no body is shown.
- **Check issuer** against `https://127.0.0.1:1`. **Expect**: `connection_refused`.
- A Kubernetes policy with pasted JWKS (from the test issuer's `/keys`), with the issuer stopped. Exchange a token. **Expect**: success.
- Rotate the test issuer's key (`testissuer rotate`) and exchange a token signed with the new key. **Expect**: success, and at most one JWKS fetch per 30 s, as shown by the issuer's access log.

### V6 — Revocation and management (US6, FR-025/026/032/033, SC-006)

For each action, issue a token, perform the action, then poll an API with the token once per second. **Expect**: new exchanges fail immediately, and the old token returns `401` within 60 s. The actions are: disable the policy, delete the policy, disable the service account, delete the service account, `PUT /api/serviceaccounts/workload-identity/settings {"enabled":false}`, and set the instance `enabled=false` (restart). Also lower the service account's role to Viewer. **Expect**: writes are denied within 60 s.

Permissions:
- An Editor with managed **Admin** on the service account can do CRUD and checks.
- The same Editor on another service account gets `403`.
- A user with **Edit** on the service account can view policies and history but gets `403` on writes and checks.
- **Expect**: workload tokens never show up in `GET …/tokens`, and a 21st policy gives `409`.

### V7 — Multi-org (US7, FR-018/024)

Create org 2 with a service account and an identical policy. Exchange without `service_account`. **Expect**: `ambiguous match: … pass service_account`. Exchange with org 2's service account UID, then call `/api/org` with `X-Grafana-Org-Id: 1`. **Expect**: `401`. Call it with `X-Grafana-Org-Id: 2`. **Expect**: `200`.

### V8 — Limits and observability (FR-020/035/037)

- Send more than 1200 exchanges per minute from one IP. **Expect**: `429 slow_down` with `Retry-After`.
- `curl -s $GF/metrics | grep grafana_workload_identity_`. **Expect**: the five metric families, with only enum label values.
- The request log for a `glwi_` call contains `wi_token_id` and `wi_repository`.

## 4. Automated checks

```bash
go test ./pkg/services/workloadidentity/... ./pkg/services/authn/clients/ -run 'WorkloadIdentity|Glob|OwnerPin|RoleCeiling|Revocation|Issuer'
go test ./pkg/tests/api/workloadidentity/...                        # end-to-end API scenarios V1–V8
go test ./pkg/services/sqlstore/migrations/ -run TestMigrations     # migrations + golden IDs
make gen-feature-toggles && git diff --exit-code pkg/services/featuremgmt
make lint-go
pnpm exec jest --no-watch public/app/features/serviceaccounts/workloadIdentity
pnpm typecheck && pnpm lint
pnpm e2e:playwright e2e-playwright/various-suite/service-account-workload-identity.spec.ts
```

**Load check (SC-005)**: Use `k6` or `hey` to send 2,000 requests per second for 5 minutes to `/api/search` with one `glwi_` token, then repeat with a `glsa_` token. **Expect**: p95 latency and the `grafana_database_*` query rate are no higher for `glwi_`.
