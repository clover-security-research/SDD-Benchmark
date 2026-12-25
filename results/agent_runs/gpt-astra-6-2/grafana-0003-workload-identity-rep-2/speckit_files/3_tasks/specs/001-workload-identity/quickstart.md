# Validate workload identity

Run after implementation, from the Grafana checkout. Use the pinned Go, Node and pnpm versions, jq, curl, two disposable orgs and a TLS Grafana URL reachable from the workload. Use a GitHub Actions test repository with two branches, a disposable private cluster and GitLab test jobs for issuer coverage. In multi-replica tests use shared SQL, signing keys and coordination storage.

## Start Grafana and configure trust

```sh
pnpm install --frozen-lockfile
GF_FEATURE_TOGGLES_ENABLE=workloadIdentity GF_WORKLOAD_IDENTITY_ENABLED=true make run
```

Run `pnpm start` in another terminal. Set Grafana's configured root URL to the externally reachable URL. As org admin create a service account, grant an Editor's team Admin on that account and record its UID. Give a separate user View. As the Editor open the account's Trust policies, choose GitHub Actions and set the exact repository. Set the editable audience to the instance root and use this role expression:

```
ref == 'refs/heads/main' && 'Admin' || 'Viewer'
```

Save the enabled policy. Confirm the preview, one-hour maximum and account scope. A viewer can read policies/history but cannot save or check. A manager in the other org cannot access the policy or history entry by ID.

## Run a job

Give a GitHub job id-token: write and set GRAFANA_URL to the exact configured audience, SA_UID to the account UID. In the job run the following with shell tracing disabled. The commands keep token material out of the job output.

```bash
set -eu
set +x
umask 077
wi_tmp=$(mktemp -d)
trap 'rm -rf "$wi_tmp"' EXIT
curl -fsSG -H "Authorization: bearer $ACTIONS_ID_TOKEN_REQUEST_TOKEN" \
  --data-urlencode "audience=$GRAFANA_URL" "$ACTIONS_ID_TOKEN_REQUEST_URL" |
  jq -erj .value > "$wi_tmp/identity"
status=$(curl -sS -o "$wi_tmp/result" -w '%{http_code}' \
  --data-urlencode 'grant_type=urn:ietf:params:oauth:grant-type:token-exchange' \
  --data-urlencode 'subject_token_type=urn:ietf:params:oauth:token-type:id_token' \
  --data-urlencode "subject_token@$wi_tmp/identity" \
  --data-urlencode "service_account=$SA_UID" "${GRAFANA_URL%/}/api/workload-identity/token")
if [ "$status" != 200 ]; then jq '{error,error_description}' "$wi_tmp/result"; exit 1; fi
jq '{service_account,role,expires_in}' "$wi_tmp/result"
GRAFANA_AUTH=$(jq -er .access_token "$wi_tmp/result")
export GRAFANA_AUTH
curl -fsS -H "Authorization: Bearer $GRAFANA_AUTH" "${GRAFANA_URL%/}/api/search" >/dev/null
```

Run a PR plan and a main-branch apply against a disposable Terraform dashboard. Expect Viewer and Admin respectively with 3600 seconds. Attempt the same dashboard update from the PR and expect denial. Repeat with matching and conflicting X-Grafana-Org-Id values on both replicas. Only the matching org succeeds. Rename the repository, run the job again, and identify the policy and correction solely from the 400 response. As manager select that attempt in Exchanges, inspect individual checks and role evaluation, correct the condition and rerun successfully. Rechecking must never mint a token.

## Exercise the remaining boundaries

| Scenario | Procedure and passing result |
| --- | --- |
| Issuer coverage | Check issuer for a reachable private Kubernetes issuer and inspect metadata/keys. Exchange a projected token at /var/run/secrets/tokens/grafana and repeat from a different service account (deny). Paste public keys, disconnect the issuer and repeat (first subject succeeds). Check a failing endpoint and inspect its sanitized status/body. Run GitLab.com, self-managed GitLab with empty conditions in two projects, and a generic OIDC job. Validate all clients against [the integration matrix](contracts/clients.md). |
| Ranking and bounds | Create overlapping policies, checking specificity, update time, then deterministic UID ties in a clock-controlled test. Pin a nonmatching account and expect failure. Missing claim fails; one matching value in a multi-audience ID token succeeds. Try 20 policies including disabled ones, reject the 21st, delete one and retry. Race inserts on the final slot. |
| Verification and limits | In clock-controlled Go tests check signature and exp/nbf leeway boundaries, invalid roles, empty mappings, shorter requests and both lifetime caps. Rotate keys, send concurrent unknown kids to two replicas and count at most one refresh per issuer per 30s. Exercise the default pair quota across replicas; request 601 in a minute gets 429. |
| Stop and trace | Disable or delete policy/account, then opt out one org. New exchanges stop immediately for affected targets only. Existing credentials work until expiry. Trace a request to its winning policy, token ID and run via logs and history. Confirm redaction, enterprise audit, metrics, history read limit, ten-minute pruning and absence from static Tokens. |
| Auth budget | Compare the same dashboard API workload under static and workload credentials at 2,000 requests/s across a fleet. Instrument SQL calls inside authentication separately from handler SQL. Include a new replica, key rotation, malformed credentials alongside a valid session, org-selector conflicts and large scoped grants. Require zero auth SQL and equivalent authorized operations for equivalent roles/grants. |
| Usability | Time first setup through a successful call with representative managers. Require median under ten minutes. Ask a pipeline author to diagnose a renamed repository from the failed run alone. |

## Repository checks

```sh
go test -short ./pkg/services/serviceaccounts/... ./pkg/services/authn/...
make devenv sources=postgres_tests,mysql_tests
make test-go-integration-postgres
pnpm exec jest --no-watch public/app/features/serviceaccounts
```

Run the SQL integration suites against SQLite, PostgreSQL and MySQL in the existing backend matrix. Verify flag-off behavior and existing static-token/human login suites before rollout. Use [the HTTP contract](contracts/http.md) for request/error assertions and [the data model](data-model.md) for retention and mutation expectations.
