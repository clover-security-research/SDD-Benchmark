# Validation after implementation

Use a disposable Grafana checkout with the versions in [plan.md](plan.md), GCC, Docker for the SQL matrix, and two test organizations. Configure a TLS root URL, enable workloadIdentity and [workload_identity] enabled in conf/custom.ini, and set signing_key_file to a protected private RSA signing JWKS with a unique kid shared by test replicas. Use a dedicated test issuer and short-lived ID tokens. Keep shell tracing off.

```bash
pnpm install --frozen-lockfile
make run
# In a second terminal
pnpm start
```

Create ci-dashboards with Viewer and no other dashboard write grants. Give an Editor team Admin on that account. As that Editor create the GitHub policy from the [contract](contracts/http.md), require repository equality for the test repo and set the expression below.

```text
ref == 'refs/heads/main' && 'Admin' || 'Viewer'
```

In each job set ROOT to the configured URL without a trailing slash, SA_UID to the account UID and ID_FILE to a protected file containing only the fresh ID token with the exact configured audience. Use curl and jq. The following keeps the bearer out of terminal output and command arguments.

```bash
set -eu
grant=$(curl -fsS "$ROOT/api/workload-identity/token" \
  -d grant_type=urn:ietf:params:oauth:grant-type:token-exchange \
  -d subject_token_type=urn:ietf:params:oauth:token-type:id_token \
  --data-urlencode "subject_token@$ID_FILE" --data-urlencode "service_account_uid=$SA_UID")
printf '%s' "$grant" | jq -e '{role,expires_in,service_account_uid}'
printf '%s' "$grant" | jq -r '"Authorization: Bearer " + .access_token' |
  curl -fsS -H @- "$ROOT/api/org" | jq .id
unset grant
```

## Acceptance runs

- Expect approximately 3600 seconds and the owning org. Run the same test dashboard update on PR and main. Expect Viewer denial and Admin success respectively. Repeat with matching and conflicting org headers. Confirm reader listing and denied mutation. Repeat with a static token as baseline.
- Run both GitLab presets with project identities, including two projects under an unrestricted private issuer posting annotations. Check private Kubernetes discovery, exact operator sub and wrong subject, then disconnect discovery and repeat with uploaded public keys. Exercise Generic OIDC with a multi-valued audience. Verify environment and rotated file renewal before expiry with client fixtures for Terraform, grafanactl, Operator and Alloy.
- Rename the repository in policy. Inspect invalid_grant, recheck history with a corrected draft, then retry. Expect two attempts, one issued ID matching request logs and no Tokens entry. Inspect reader JSON, logs and audit for credential absence. Confirm failed discovery displays sanitized status and body.
- Opt out one org, disable or delete each owner and policy independently, and toggle each global gate. Confirm targeted new exchanges fail without fallback and earlier grants work until expiry. Repeat across replicas during key rotation.

## Automated evidence

```bash
go test ./pkg/services/serviceaccounts/... ./pkg/services/authn/...
make devenv sources=postgres_tests,mysql_tests
make test-go-integration-postgres
make test-go-integration-mysql
pnpm exec jest --no-watch public/app/features/serviceaccounts
```

Use TestIntegration cases for concurrent creation at 19 including disabled rows, ownership races and [history pruning](data-model.md). Use synctest and fixture issuers for clock boundaries, unknown-key cooldown, independent subject limits, offline key isolation, failed and tied matches, mapping errors, malformed durations, tampering and expiry. Assert metrics and audit outcomes.

Replay identical traffic at 2,000 requests/s against static and workload credentials on the same fleet. Compare failures and storage calls per request, isolating authentication from authorization. Require zero workload authentication queries and no additional failures or storage load. Alternate roles for one UID to check cache isolation. Time first-job setup from account open and score unaided mismatch correction from job output. Require median under ten minutes and at least 90% correct diagnoses.
