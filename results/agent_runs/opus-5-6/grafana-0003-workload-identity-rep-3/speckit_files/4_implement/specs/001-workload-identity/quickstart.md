# Quickstart: Validate Workload Identity

Run these after implementation to confirm the feature works end to end. Request and response details are in [contracts/](./contracts/), field rules in [data-model.md](./data-model.md).

## Prerequisites

- Go and Node versions pinned by the repository, GCC, `curl`, `jq`
- For database tests: `make devenv sources=postgres_tests,mysql_tests`
- A test OIDC issuer served over HTTPS that can sign tokens with chosen claims. The backend integration tests provide one; for manual use, any local OIDC server works if its CA is in the server's trust store (`SSL_CERT_FILE`).

`conf/custom.ini`:

```ini
[feature_toggles]
workloadIdentity = true

[workload_identity]
enabled = true
allowed_private_issuers = 127.0.0.1
```

Start with `make run` and `pnpm start`, then set:

```bash
export GRAFANA=http://localhost:3000
export ISSUER=https://127.0.0.1:8443      # test issuer
export SA_UID=<service account UID>
export OIDC_TOKEN=<token from the test issuer; aud = Grafana's root_url>
```

Exchange helper:

```bash
exchange() {
  curl -sS "$GRAFANA/api/workload-identity/token" \
    --data-urlencode grant_type=urn:ietf:params:oauth:grant-type:token-exchange \
    --data-urlencode subject_token_type=urn:ietf:params:oauth:token-type:jwt \
    --data-urlencode "subject_token=$OIDC_TOKEN" \
    --data-urlencode "service_account=$SA_UID"
}
```

## Automated checks

```bash
go test ./pkg/services/workloadidentity/... ./pkg/services/authn/... ./pkg/services/serviceaccounts/...
go test ./pkg/services/accesscontrol/... ./pkg/services/authz/...
go test ./pkg/services/sqlstore/migrations/ -run TestOSSMigrationIDsGolden
go test -run TestIntegration ./pkg/tests/api/workloadidentity/
make test-go-integration-postgres
make lint-go
pnpm exec jest --no-watch public/app/features/serviceaccounts
pnpm typecheck
pnpm lint
```

Expected: all pass.

## Scenarios

### 1. Exchange and use (User Story 1)

1. As an org Editor with Admin on the service account, add a Generic OIDC policy for `$ISSUER` with `repository equals kestrel/observability-as-code`.
2. Run `TOKEN=$(exchange | jq -r .access_token)`.
3. Run `curl -sS -H "Authorization: Bearer $TOKEN" "$GRAFANA/api/search"`.
4. Repeat the exchange with another `repository`, an expired token and a wrong audience.
5. Try to save a GitHub Actions policy with only `ref equals refs/heads/main`.

**Expected**: step 2 gives a token starting `glwi_` with a 3,600-second lifetime; step 3 returns 200; step 4 returns `invalid_grant` each time; step 5 is refused with an explanation.

### 2. Cut-off (User Story 2)

Poll any API with a valid token while you, in separate runs, disable the policy, delete it, disable the service account, and turn the org off.

**Expected**: new exchanges fail at once and polling turns to 401 within 60 seconds. Re-enabling the policy or org does not restore the old token. With two servers on one database, both refuse in time. Lowering an Admin service account to Viewer leaves its token with only Viewer access.

### 3. Role separation (User Story 3) — release blocker

1. Give the service account the Admin role and use the mapping `ref == 'refs/heads/main' && 'Admin' || 'Viewer'`.
2. With the Admin token, create a top-level folder and a dashboard in it.
3. With the Viewer token, try to change both through `/api/folders`, `/api/dashboards/db` and `/apis/…`, alternating with the Admin token.
4. Repeat with each authorization mode in the matrix from [research R6](./research.md#r6-enforcing-role-only-access-on-every-authorization-path-highest-risk).

**Expected**: every Viewer attempt is refused and every Admin attempt works, in any order. The mappings `'Admn'` and `'GrafanaAdmin'` refuse the exchange. An Editor service account with mapping `'Admin'` returns `Editor` and `role_capped: true`.

### 4. Failure explanation (User Story 4)

Exchange with a wrong repository, open *Exchanges*, search for the reference, then run **Check policy** on it. Also exchange with an unknown account, a disabled account, and one with no policy for the issuer.

**Expected**: the response shows only the token's own value; the history shows expected and actual values. The three other responses are identical apart from the reference.

### 5. Private issuers (User Story 5)

Remove `allowed_private_issuers`, restart, and run **Check issuer**. Restore it and repeat. Then paste the key set into a Kubernetes policy, stop the issuer, and exchange. Also test an issuer that redirects to a private address that is not permitted.

**Expected**: first `not_permitted` with no connection made; then success with key IDs; the pasted keys work with the issuer stopped; the redirect is refused.

### 6. History and tracing (User Story 6)

Send more than 500 failures after some successes. Delete a dashboard with a workload token and search the server log for the repository. Search the log and a database dump for `glwi_` and for a signature fragment of the presented token.

**Expected**: successes remain; the delete entry shows repository and run; no token is found.

### 7. Several orgs (User Story 7)

Add matching policies in two orgs. Exchange without `service_account`, then naming each one. Use the first org's token with `X-Grafana-Org-Id`, `?orgId=` and `/apis/…/namespaces/` set to the second org.

**Expected**: the unnamed exchange asks for a name; each token works in its own org or when no org is selected; all three cross-org attempts are refused.

### 8. Upgrade

Start the previous version, give one user Edit and another Admin on a service account, then upgrade.

**Expected**: the first can view policies but not change them; the second can do both, with no permission changes made by hand.

### 9. Performance

Load an instance at 2,000 requests per second with a `glsa_` token, then with a `glwi_` token, and compare the database query rate.

**Expected**: no more queries with `glwi_`, and comparable latency.

## Real platforms before preview

Complete one change from a GitHub Actions job, a GitLab job and a Kubernetes pod with no stored Grafana credential (SC-002). This needs a Grafana address those platforms can reach.

## Results of T132

Run on 2026-12-26 with the final code. All commands under "Automated checks" pass, except for one unrelated test that needs a file missing on the machine used:

- `TestIntegration*` in `pkg/tests/api/workloadidentity` on SQLite, Postgres 17.4 and MySQL 8.0.32.
- 191 of 192 packages with integration tests on Postgres. The other one, `pkg/services/store`, needs a system MIME database that knows `.geojson`. It passes on SQLite when the type is registered. On MySQL, only the 36 packages related to this feature were run.
- `make lint-go` was limited to the packages this feature changes.

To repeat the Postgres run:

- Check `git status` afterwards. Tests in `pkg/services/store` overwrite their golden file when they fail, and then pass on the next run.
- Packages share one database, so run them one at a time per database server, as `make test-go-integration-postgres` does.
- Delete `node_modules` and `dist` in `public/app/plugins/datasource/{grafana-testdata-datasource,graphite}` first. A frontend install or build creates them, and `pkg/tests/api/diagnostics` and some provisioning tests then fail.
- Inside a container, set `TESTCONTAINERS_HOST_OVERRIDE=localhost`. Otherwise, the provisioning tests use a private address that Grafana refuses.

## Results of T133

Run on 2026-12-26 against real servers on Postgres 17.4 with a local HTTPS issuer, before the last changes to layout, documentation and test formatting.

| Scenario | Result |
|---|---|
| 1. Exchange and use | Passed |
| 2. Cut-off | Passed with two servers. A disabled service account was refused after 4.5 s, a disabled or deleted policy and a disabled org after about 21 s. A demotion applied after 5.2 s. Old tokens stayed refused |
| 3. Role separation | Passed in the default authorization mode, on `/api` and `/apis`, alternating tokens, on both servers. The other modes were covered by `role_separation_test.go`, not by hand |
| 4. Failure explanation | Passed through the API. The UI steps are covered by component tests and screenshots |
| 5. Private issuers | Passed, including the redirect and pasted keys with the issuer stopped |
| 6. History and tracing | Passed. Successes were kept after 620 failures; no token or signature was found in the log or the database dump |
| 7. Several orgs | Passed. All three cross-org attempts returned 401 |
| 8. Upgrade | Passed from a build of the commit this branch starts from. Edit could read but not create, Admin could do both |
| 9. Performance | **Not run at 2,000 requests per second**: a debug build on a busy machine did not reach it with either kind of token. At 400 per second for 10 s, two runs each, median latency was 22 and 49 ms with `glsa_` and 4.4 and 4.6 ms with `glwi_`; database transactions were 22,006 and 18,910 against 17,168 and 13,899. Repeat at full rate with a release build |

Not run: "Real platforms before preview" (T138) and Enterprise access control (T137).
