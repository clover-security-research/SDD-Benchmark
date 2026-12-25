# Validate workload identity after implementation

Use a disposable Grafana instance with the planned backend and UI, the pinned Go/Node toolchains, pnpm, curl, jq, and a Kubernetes test cluster with kubectl access. Use an org admin to create an org and service account and grant a team Admin on that account. Sign in as an Editor on that team for policy setup. Start the backend and frontend in separate shells from the repository root.

```sh
GF_FEATURE_TOGGLES_ENABLE=workloadIdentity GF_WORKLOAD_IDENTITY_ENABLED=true make run
```

```sh
pnpm install --frozen-lockfile
pnpm start
```

### Exchange a projected identity

1. In Service accounts, open the account and create a Kubernetes policy below Tokens. Set the exact cluster issuer, the instance root URL as audience and an equal condition on sub with value system:serviceaccount:default:grafana-wi. Choose Viewer. Supply the cluster's public JWKS for offline verification or use Check issuer if the cluster issuer is reachable from Grafana. Confirm the policy shows “Never”.
2. Set GRAFANA_URL to the instance root URL exactly as saved, ACCOUNT_UID to the selected Grafana account UID and ORG_ID to its numeric org. The commands below request a Kubernetes service-account token for that audience and exchange it without a stored Grafana secret. Use a shell with tracing disabled.

```sh
set -eu
umask 077
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
kubectl create serviceaccount grafana-wi --namespace default --dry-run=client -o yaml | kubectl apply -f -
kubectl create token grafana-wi --namespace default --audience="$GRAFANA_URL" | tr -d '\n' > "$tmp/subject"
curl -fsS "${GRAFANA_URL%/}/api/workload-identity/token" \
  --data-urlencode grant_type=urn:ietf:params:oauth:grant-type:token-exchange \
  --data-urlencode subject_token_type=urn:ietf:params:oauth:token-type:id_token \
  --data-urlencode "subject_token@$tmp/subject" \
  --data-urlencode "service_account=$ACCOUNT_UID" \
  --data-urlencode requested_lifetime=120 > "$tmp/issued"
jq -e '{service_account,role,expires_in} | select(.role == "Viewer" and .expires_in <= 120)' "$tmp/issued"
jq -r '"Authorization: Bearer " + .access_token' "$tmp/issued" > "$tmp/header"
curl -fsS -H @"$tmp/header" -H "X-Grafana-Org-Id: $ORG_ID" "${GRAFANA_URL%/}/api/search"
```

3. Repeat the authenticated call with a different org ID. Expect authentication failure. Submit the exchange with a second Kubernetes account as subject. Expect 400 invalid_grant with expected and actual subject. Check Exchanges as a reader, then recheck as a manager. The recheck displays condition outcomes and role without creating history or issuing a token. Confirm Tokens has no new entry.
4. Disable the org setting and repeat the original exchange. Expect rejection while the previously issued credential still works through expiry. Verify issuance in a second enabled org. Repeat with policy and account disable/delete using fresh fixtures.

### Acceptance matrix

| Fixture | Procedure and pass condition |
| --- | --- |
| GitHub Terraform | Remove static secret. Use the Action with repository equality and role expression `ref == 'refs/heads/main' && 'Admin' \|\| 'Viewer'`. Preview and apply under the same UID. Prove dashboard read succeeds on both branches and write only on main. Copy to a different repo and identify the correction from the job log alone. |
| GitLab and generic OIDC | Run two projects on a condition-free internal GitLab policy that permits annotations. Repeat a valid call with hosted GitLab and a generic issuer. Reject wrong audience, expired and incorrectly signed tokens on empty conditions. |
| Client renewal | Use short lifetimes with Terraform and grafanactl env/file inputs and projected-token Operator/Alloy mounts. Rotate the underlying file. Confirm subsequent calls work with a new issuance ID. |
| Selection and concurrence | Use two orgs and tied rules. Assert condition count, update time and UID decide in order. Explicit target miss fails. Concurrently create policies at capacity and exchange at the limit from two replicas. Verify at most 20 policies and the configured admission count. |
| Keys and permissions | Rotate issuer keys, count fetches through TTL and 30-second cooldown. Isolate policy-local pinned keys for identical issuers. Alternate simultaneous Viewer/Admin tokens on the same account, including through restart and instance-key rotation. Exercise direct and team managers, read-only access and cross-org denial via UI and direct API. |
| Investigation and retention | Change a dashboard, correlate its request log and enterprise audit with issuance ID and available run identifiers. Verify counters and histogram; generate excess history, advance ten minutes in a clock-controlled test and inspect retained rows. |
| Throughput | Replay the same dashboard-read mix at 2,000 requests/s with static and workload tokens on identical warmed fleets. Compare completed requests, SQL reads/request and traced authentication SQL spans. Require zero workload-verification reads, no increase in total reads/request and sustained target throughput. |

### Repository checks

```sh
go test ./pkg/services/serviceaccounts/... ./pkg/services/authn/clients ./pkg/services/authn/authnimpl/... ./pkg/services/accesscontrol/...
pnpm exec jest --no-watch public/app/features/serviceaccounts
make devenv sources=postgres_tests,mysql_tests
make test-go-integration-postgres
make test-go-integration-mysql
```

Use synctest for expiry, cooldown and pruning boundaries. Run SQLite-only tests in the standard suite and database-dependent TestIntegration cases against the supported SQL matrix. Record actual client versions, permissions and measurements with release acceptance evidence.
