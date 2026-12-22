# Workload Identity Validation

Run this guide after implementation on a disposable Grafana instance. Use the pinned Go and Node versions from the repository, pnpm with the lockfile, SQLite for local runs and a controllable OIDC test issuer that publishes public JWKS and mints signed test JWTs. Use TLS for the issuer and explicitly permit its destination in the operator trust settings if it is private.

## Start Grafana and prepare accounts

Enable the `workloadIdentity` feature toggle and workload identity instance setting in `conf/custom.ini` using the implemented settings documented alongside the defaults. Leave TTL, refresh, throttling and retention at defaults for the primary run.

```bash
pnpm install --frozen-lockfile
make run
# In another terminal if frontend assets are needed
pnpm start
```

In Grafana, create organizations A and B. In A, create an Admin service account, a dashboard it can read and a user with account Admin but without org admin. Add a trusted fixture issuer policy with `Viewer` mapping for pull requests and a more specific policy mapping main-branch jobs to `Admin`. Set the fixture token audience to Grafana's public root URL. Add a read-only account grant for a separate user.

## Exchange and use a credential

Set `GRAFANA_URL`, `DASHBOARD_UID`, `ACCOUNT_UID`, `ORG_A` and `ORG_B` to the fixture values. Set `SUBJECT_TOKEN_FILE` to a file containing a fresh main-branch fixture JWT without a trailing newline. Disable shell tracing and mask credential outputs in CI.

```bash
exchange() {
  curl -sS --fail-with-body "${GRAFANA_URL}/api/workload-identity/token" \
    --data-urlencode 'grant_type=urn:ietf:params:oauth:grant-type:token-exchange' \
    --data-urlencode 'subject_token_type=urn:ietf:params:oauth:token-type:jwt' \
    --data-urlencode "subject_token@${SUBJECT_TOKEN_FILE}" "$@"
}
result=$(exchange --data-urlencode "service_account_uid=${ACCOUNT_UID}" --data 'expires_in=60')
jq -e --arg account "$ACCOUNT_UID" '.token_type == "Bearer" and
  (.access_token | startswith("glwi_")) and .expires_in == 60 and
  .service_account_uid == $account and .role == "Admin"' <<<"$result"
credential=$(jq -er '.access_token' <<<"$result")
for org in "$ORG_A" ''; do
  curl -fsS -H "Authorization: Bearer $credential" -H "X-Grafana-Org-Id: $org" \
    "${GRAFANA_URL}/api/dashboards/uid/${DASHBOARD_UID}" >/dev/null
done
curl -sS -o /dev/null -w '%{http_code}\n' \
  -H "Authorization: Bearer $credential" -H "X-Grafana-Org-Id: $ORG_B" \
  "${GRAFANA_URL}/api/dashboards/uid/${DASHBOARD_UID}"
unset result credential
```

The last request must be denied. Repeat using a pull-request token and assert Viewer can read and cannot write. Repeat without UID and assert condition count, updated timestamp and UID tie-breaking using overlapping fixture policies. Omit lifetime to assert 3,600 seconds, request an above-policy lifetime to assert capping, and test hard expiry using a short lifetime or a controlled test clock.

## Exercise management, diagnostics and isolation

- As the delegated Admin, create, edit, disable and delete policies. Check issuer and use a fresh token in Check policy to verify role and claim outcomes without issuance. As the scoped reader, confirm policy/history access and denial of mutations and checks. As org B, check denial against org A's account.
- Exchange fixture variants with a bad signature, expired token, wrong audience and wrong repository claim. Expect their distinct error reasons and no token. Inspect sanitized history for attributable attempts and correlate successful credential IDs with request audit attribution.
- Rotate the issuer key and exercise unknown-key refresh coalescing. Test operator-approved private discovery, a destination outside the trust rules, and a Kubernetes policy with a pasted JWKS. Confirm pasted keys apply only to their own policy.
- Disable a policy, account, organization and instance issuance in separate runs. Confirm new exchanges stop and previously issued credentials still work inside the issuing organization until expiry. Exercise rate limits and history pruning with lowered test settings and controlled clocks.

## Automated and interoperability checks

```bash
go test ./pkg/services/workloadidentity/... ./pkg/services/serviceaccounts/... ./pkg/services/authn/...
pnpm exec jest --watchAll=false public/app/features/serviceaccounts
```

Run persistence integration tests across SQLite, MySQL and PostgreSQL with the repository backend test targets. Compare a 2,000 request/s workload credential run against the same static-token workload, dashboard, org, replica count and test duration. Record successful throughput and instrument database calls on the workload auth path. Exercise cross-replica signing refresh and shared throttling.

Run GitHub.com Actions with `id-token: write` and no Grafana secret. Exchange the job identity and pass the ephemeral credential to Terraform through `GRAFANA_AUTH` for a dashboard read. Repeat with GitLab.com and self-managed GitLab using an explicit audience, Kubernetes using a projected audience-bound token, and a generic OIDC issuer. For CLI/Terraform and Grafana Operator/Alloy, exercise the maintained integration build with identity supplied by environment or file as applicable. Observe a successful read after renewal across one credential expiry. Record client/provider versions with the matrix results.
