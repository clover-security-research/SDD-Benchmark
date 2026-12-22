# Workload identity validation

Run these scenarios after the implementation lands. Use a development Grafana, two orgs with separate service accounts, and a delegated Editor with account Admin in one org. You need curl, jq, a publicly reachable CI issuer or a controlled HTTPS OIDC fixture, and a fresh identity minted for Grafana's configured audience. Keep test tokens in restricted files and disable shell tracing.

## Build and configure Grafana

From the repository root, run the generated-code steps, then start the development backend and frontend in separate terminals.

```sh
make gen-feature-toggles
make gen-go
GF_WORKLOAD_IDENTITY_ENABLED=true GF_FEATURE_TOGGLES_ENABLE=workloadIdentity make run
```

```sh
pnpm start
```

Use an instance URL reachable by the test workload. For local verification fixtures, configure the exact HTTPS destinations and install the trusted test CA. For the offline Kubernetes case, supply the fixture issuer and its public JWKS in the policy and leave the issuer unreachable. See the [interface contract](contracts/workload-identity.md) for configuration names and the [data model](data-model.md) for matching and retention rules.

## Exchange and use a credential

As the delegated account Admin, add a GitHub policy for the test repository. Set the role mapping to return Viewer for pull requests and Admin for main, and confirm the editor identifies Admin delegation. Prepare projected or CI-provided identity files without trailing newlines. Export `GRAFANA_URL`, `GRAFANA_ACCOUNT_UID`, `GRAFANA_IDENTITY_FILE` and `OTHER_ORG_ID`. Start with a pull-request token.

```sh
set -eu
reply="$(curl --fail-with-body -sS -X POST "$GRAFANA_URL/api/login/workload-identity/token" \
  --data-urlencode 'grant_type=urn:ietf:params:oauth:grant-type:token-exchange' \
  --data-urlencode 'subject_token_type=urn:ietf:params:oauth:token-type:jwt' \
  --data-urlencode "subject_token@$GRAFANA_IDENTITY_FILE" \
  --data-urlencode "service_account_uid=$GRAFANA_ACCOUNT_UID" \
  --data-urlencode 'requested_lifetime=300')"
grafana_token="$(printf '%s' "$reply" | jq -er '.access_token | select(startswith("glwi_"))')"
printf '%s' "$reply" | jq '{role, expires_in, service_account_uid}'
curl -fsS -H "Authorization: Bearer $grafana_token" "$GRAFANA_URL/api/search"
curl -sS -o /dev/null -w '%{http_code}\n' \
  -H "Authorization: Bearer $grafana_token" -H "X-Grafana-Org-Id: $OTHER_ORG_ID" \
  "$GRAFANA_URL/api/search"
unset reply grafana_token
```

Expect Viewer in the exchange response, at most 300 seconds of validity, a successful same-org read and a non-2xx cross-org request. In the disposable org use the same header to attempt a known Admin-only write, such as creating a service account with a unique test name. Expect the pull-request credential to receive a forbidden response. Repeat the exchange and write with a fresh main-branch token and expect Admin and a successful write. Verify the credential cannot switch org through either the header or an API namespace. Select a nonexistent account on exchange and expect a generic invalid-grant response with no fallback.

## Validate controls, diagnostics and integrations

| Scenario | Action and expected outcome |
| --- | --- |
| Delegation | As the Editor with account Admin, run Check issuer and Check policy with a fresh token. Read results from history. Repeat with a read-only grant and confirm inspection works while checks and mutations are denied. |
| Kubernetes and GitLab | Use an approved private Kubernetes discovery issuer, then repeat with pasted public keys and no issuer connection. Exchange against GitLab.com and self-managed GitLab. A self-managed policy with empty conditions should accept a valid token from another project with the configured audience. Perform a Grafana read in each reference workflow without a static credential. |
| Failure disclosure | Submit a verified targeted condition mismatch, then repeat without a selector and with an unverifiable token. Only the safely targeted failure identifies the failed check. Inspect account history and operational logs for attribution and credential redaction. Verify expiry, not-before, unknown key, denied redirect, ambiguous selection and rate-limit cases in deterministic tests. |
| Rollout and retention | Exchange once, then separately disable/delete the policy or account and opt out of the org. Fresh exchanges fail after each change, but the prior credential works through expiry. Disable the feature instance-wide and retry the prior credential to confirm authentication also fails. Use a small configured history limit, exceed it and verify the query cap immediately and physical pruning within ten minutes. Confirm Tokens contains only static credentials. |
| Client lifecycle | Run GitHub Action and Terraform release smoke tests for preview, then GitLab CI, grafanactl, Operator and Alloy against the same server. Rotate the identity file before renewal for long-running clients and confirm successive Grafana operations work. Check that successful exchanges and policy changes appear in Enterprise audit and that workload operations carry available verified pipeline identifiers. |

## Automated validation

```sh
go test ./pkg/services/serviceaccounts/... ./pkg/services/authn/... ./pkg/services/accesscontrol/...
pnpm exec jest --no-watch public/app/features/serviceaccounts
```

Run the integration suite for the SQL matrix and concurrent issue-versus-disable and policy-cap cases. Compare the same read workload at 2,000 requests/sec with static and workload credentials on identical topology. Measure achieved throughput, auth failures, and SQL reads per authenticated request under cold and warm permission caches. Workload credentials must sustain the same throughput with no added failures or reads.

Time delegated setup and sample pipeline authors using a real failure message. The acceptance thresholds are median setup below ten minutes and at least 90% identifying the next step. Track Cloud adoption and secret-scanning revocations after rollout using the specification's Q3 and year-over-year targets.
