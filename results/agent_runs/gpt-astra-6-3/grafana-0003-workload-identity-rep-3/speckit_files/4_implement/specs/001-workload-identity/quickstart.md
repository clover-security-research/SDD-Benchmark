# Validation after implementation

Use an isolated Grafana checkout with Go and Node versions from [plan](plan.md), pnpm, curl, jq and a disposable TLS OIDC issuer. Use test identities only. From repository root run:

```sh
pnpm install --frozen-lockfile
go test ./pkg/services/workloadidentity/... ./pkg/services/serviceaccounts/api ./pkg/services/authn/...
pnpm exec jest --no-watch public/app/features/serviceaccounts
```

Run TestIntegration cases on SQLite and repeat with make devenv sources=postgres_tests,mysql_tests and make test-go-integration-postgres and make test-go-integration-mysql. Verify concurrent slot 20, deletion reuse, shared limits and cleanup. Use synctest for expiry and refresh boundaries.

Start make run and pnpm start in separate terminals. Confirm default absence, then enable workloadIdentity in [feature_toggles] via enable and enabled = true in [workload_identity] in conf/custom.ini. Restart and verify each gate independently.

1. Create two organizations and a Viewer service account. Give a team Admin on it and View on another. As a team Editor verify both lists, change and check only the first. Verify Edit alone cannot manage trust. In Settings opt out and restore as org admin.
2. Below Tokens choose Generic OIDC, check the fixture issuer and save repository equals kestrel/observability-as-code. Map main with the expression below. Obtain a fresh fixture ID token with that repository, sub, exp, ref and root URL audience. Set ID_TOKEN in the test shell without echoing it.

```text
ref == 'refs/heads/main' && 'Admin' || 'Viewer'
```

```sh
base=http://localhost:3000
grant=$(printf %s "$ID_TOKEN" | curl -fsS "$base/api/workload-identity/token" \
  --data-urlencode subject_token@- \
  -d grant_type=urn:ietf:params:oauth:grant-type:token-exchange \
  -d subject_token_type=urn:ietf:params:oauth:token-type:id_token \
  -d duration_seconds=900)
printf %s "$grant" | jq '{role,expires_in,service_account_uid}'
printf 'Authorization: Bearer %s\n' "$(printf %s "$grant" | jq -er .access_token)" |
  curl -fsS -H @- "$base/api/search"
unset grant ID_TOKEN
```

3. Expect Admin for 900 seconds and successful search. Repeat with PR ref and omit duration for Viewer and 3600 seconds. Compare a disposable dashboard deployment and repeat with matching and conflicting X-Grafana-Org-Id. Confirm no writes on denial. Disable policy, account or organization separately. New grants fail immediately and existing credentials work until expiry.
4. Repeat with all [preset scenarios](spec.md), including two unrestricted GitLab projects, private discovery and offline Kubernetes JWKS. Test bad audience, unknown key, 30s cooldown, 15m reuse, tied policies, explicit UID misses, invalid roles and attempt 601. Compare [contract](contracts/http.md) errors. Invalid signatures reveal no comparisons.
5. Rename repository, inspect mismatch and replay from Exchanges against corrected draft. Verify no new issuance or history from checks. Retry and correlate issuance ID across history, request logs and Enterprise audit. Confirm token inventory unchanged, no credentials in telemetry and [retention](data-model.md) after ten minutes.
6. Across two replicas rotate keys and restart one node. Compare identical authorized traffic at 2,000 requests/s with traditional and workload credentials. Require no increase in failures and instrument authentication separately to assert zero SQL reads.
7. Time first jobs from account opening (median under ten minutes). Have ten authors diagnose from logs alone (at least nine correct). Track Cloud Terraform stack adoption against 30% by September 30, 2027 and comparable annual traditional-token revocations against 2,435 using aggregate release reporting.

## Implementation validation record

The automated suites use disposable identities. SQLite, MySQL and PostgreSQL exercised slot contention, scoped history, allowance, opt-out, TLS discovery and offline keys. Two signing service instances sharing SQL verified old and new credentials across a simulated month boundary and a fresh instance restart. The verification test disconnects both SQL and signing services before use. The client benchmark targeted 2,000 authentications per second with 4,000 requests per credential type. Neither client reported a failure. The traditional client used a fixture lookup, so this check alone cannot establish SC-003.

No usability participants were available. SC-001 has no measured median and SC-004 has no measured success rate. Recruit pipeline authors before preview, record elapsed times and count correct diagnoses without collecting their tokens or claims. For SC-005, divide active Terraform-managed Cloud stacks with a successful workload exchange by all active Terraform-managed stacks on September 30, 2027. For SC-006 compare equivalent twelve-month secret-scanning revocation totals to the 4,870 baseline. Use aggregate reporting only. Neither post-release outcome is available yet.

A local OSS server with a fresh SQLite database and disposable TLS issuer completed all five preset exchanges. Each credential authorized a search and each conflicting organization selector returned 403. The live comparison offered 6,000 searches per credential type at 2,000 requests/s, cycling result limits of one, two and three. Traditional credentials completed in 50.93 seconds and workload credentials in 16.13 seconds. Both had zero failed requests. The server queued requests, so sustained completion at 2,000 requests/s remains unverified. Repeat the comparison on production-equivalent replicas before rollout. The local server used a temporary static root excluding pnpm symlinks and did not serve a built UI.
