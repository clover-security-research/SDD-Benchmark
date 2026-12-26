# Validate workload identity

Run this guide against the implementation once the backend and UI changes are available. Use a disposable organization with two service accounts, a dashboard readable by Viewer, two Editors with team-granted Admin and View respectively on the first account, and an org admin. You need bash, curl, jq and an OIDC issuer that can mint short-lived job or pod identities for your test audience. Use HTTPS when jobs connect remotely.

## Start a development instance

From the repository root, start these commands in separate terminals with the repository's Go and Node versions installed.

```bash
GF_FEATURE_TOGGLES_ENABLE=workloadIdentity GF_WORKLOAD_IDENTITY_ENABLED=true make run
```

```bash
pnpm install --frozen-lockfile
pnpm start
```

Open Administration → Users and access → Service accounts. As org admin, enable exchanges in Settings. As the team-granted account Admin, open the first account and create a GitHub Actions policy below Tokens. Keep the audience equal to the exact configured instance root URL, including its trailing slash. Set an exact repository condition and map the verified ref with the JMESPath expression `ref == 'refs/heads/main' && 'Admin' || 'Viewer'`. Give the policy its one-hour default. Check the live preview, save and reopen it. As the View delegate, confirm you can inspect the policy and history and that the server denies an attempted write.

## Exchange and use a real job identity

Run the following in a GitHub Actions job with `id-token: write`. Set `GRAFANA_URL` to the exact audience shown by the form, `ACCOUNT_UID` to the service-account UID, and `ORG_ID` to the account's numeric org ID. Use the same job on a pull request and on main. Keep shell tracing off.

```bash
set -eu
umask 077
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT

curl -fsSG -H "Authorization: Bearer $ACTIONS_ID_TOKEN_REQUEST_TOKEN" \
  --data-urlencode "audience=$GRAFANA_URL" "$ACTIONS_ID_TOKEN_REQUEST_URL" |
  jq -jer '.value' > "$work/subject"

exchange() {
  curl -sS --data-urlencode 'grant_type=urn:ietf:params:oauth:grant-type:token-exchange' \
    --data-urlencode 'subject_token_type=urn:ietf:params:oauth:token-type:id_token' \
    --data-urlencode "subject_token@$work/subject" \
    --data-urlencode "service_account=$ACCOUNT_UID" "$@" \
    "${GRAFANA_URL%/}/api/workload-identity/token"
}

exchange > "$work/result"
jq -e --arg uid "$ACCOUNT_UID" '
  .service_account == $uid and .token_type == "Bearer" and
  .expires_in == 3600 and (.access_token | startswith("glwi_"))
' "$work/result" >/dev/null
jq '{service_account,role,expires_in}' "$work/result"
jq -r '"Authorization: Bearer " + .access_token' "$work/result" > "$work/header"

curl -fsS -H @"$work/header" -H "X-Grafana-Org-Id: $ORG_ID" \
  "${GRAFANA_URL%/}/api/search?type=dash-db" | jq 'map(.title)'
exchange --data-urlencode requested_lifetime=120 | jq -e '.expires_in == 120'
```

The PR job should report Viewer and list the dashboard. The main job should report Admin. Supply the access token as `GRAFANA_AUTH` to Terraform and run the test repository's dashboard plan on the PR and apply on main. Repeat the read with a conflicting org header and require a denial. The account's Tokens list should have the same rows as before both jobs.

## Diagnose, recheck and revoke issuance

1. Run the job from a second repository under the same issuer. Inspect the HTTP 400 `invalid_grant` response and look for the policy, account, org and expected and actual repository names. Assign a manager to fix the condition using only that log.
2. Open Exchanges as the View delegate. Verify the recorded claims and decision, newest first. As the Admin delegate, select the failed input in Check policy after editing the rule. Expect each condition and resulting role. A check must leave token issuance counts unchanged. Rerun the job and verify success, role and expiry in history.
3. Disable the winning policy and repeat a targeted exchange. It must fail even when a policy for the second account would match. An unexpired previously issued token should still read the dashboard. Repeat with account disablement, policy deletion and the org Settings switch, restoring the fixture between cases.
4. Submit a fresh issuer token minted for a different audience and an expired identity older than the one-minute leeway. Expect audience mismatch and time verification failure respectively. Verify the latter reveals no candidate details or role.

## Exercise the remaining presets and clients

| Fixture | Procedure and expected result |
| --- | --- |
| GitLab.com and self-managed GitLab | Request a job ID token via GitLab CI `id_tokens` with `aud` equal to the instance root. Write the raw token to the protected subject file without a newline and run the same exchange helper. Verify the hosted preset's project/ref constraints. On a trusted internal issuer, save a zero-condition policy for a different account and post a test annotation from each of two projects with its bearer. |
| Kubernetes | Use a projected service-account token with the configured audience at `/var/run/secrets/tokens/grafana`. Match `sub` exactly to `system:serviceaccount:<namespace>:<account>`. Check issuer and inspect returned metadata and keys. Exchange the projected file and sync a dashboard through the Operator. Exercise Alloy with the same projected-file exchange flow. Repeat with discovery unreachable and the cluster's public JWKS pasted into the Kubernetes policy. |
| Generic OIDC | Configure the customer's issuer, use Check issuer, then present a real matching ID token and read the seeded dashboard. Point Check issuer to a controlled test issuer returning an HTTP error and confirm the manager can see the status and diagnostic body. |
| Client refresh | With compatible Terraform provider and grafanactl builds, exercise both environment and file input, set a short issued lifetime and run requests across expiry. Rotate the projected file during the run. Subsequent requests must use a newly exchanged bearer with a different token ID and succeed without a stored Grafana secret. |
| Packaged CI integrations | Repeat GitHub and GitLab jobs with the preview Action and CI component once released. Verify the Action exports usable masked `GRAFANA_AUTH`, and the component requests the configured audience. Record client versions and the successful request per preset. |

## Regression and load checks

```bash
go test ./pkg/services/serviceaccounts/... ./pkg/services/authn/...
pnpm exec jest --no-watch public/app/features/serviceaccounts
```

Run the new workload-identity tests described in the plan, including cross-database store tests and fake-clock coverage for key refresh, expiry, rate limits and history pruning. Inspect the workloadidentity log and, on Enterprise, the audit trail for successful exchanges and policy changes. Verify no raw subject or access token appears in logs, history responses or metrics.

For SC-005, drive an identical authenticated read on a representative staging fleet first with managed tokens, then workload tokens, at 2,000 requests/s. Acquire tokens before each measured interval, hold request mix and duration constant, and count SQL reads attributable to authentication separately from dashboard reads. Include cold authentications across replicas. Require zero reads in the workload authentication path and no increase over baseline. Record throughput, errors and both read counts.

## Implementation verification — 2026-12-25

Two local Grafana OSS processes shared an SQLite database and instance root. A locally signed Kubernetes identity using the policy's static JWKS exchanged successfully. The PR and main fixtures mapped to Viewer and Admin. Both bearers listed dashboards through the normal HTTP entry point. The Authorization headers measured 1,466 and 3,094 bytes, including the header name and space. A bearer issued on the first replica also authenticated on the second. The managed-token list remained empty until a managed baseline token was created explicitly.

The repository mismatch returned the expected and actual repository in the job response. Editing the condition and selecting that exchange as historical input produced a successful read-only evaluation. History length stayed constant. Disabling the policy rejected a new exchange while the previous bearer continued to authenticate. This exercise used a synthetic issuer and automated client. Human diagnosis and delegated setup duration still require a usability session.

SQLite, MySQL and PostgreSQL exercised policy revision conflicts, concurrent slot allocation, account isolation and history retention. Controlled issuer tests exercised TLS discovery, offline public keys and replica refresh cooldown. The client exchange examples are in `pkg/services/serviceaccounts/workloadidentity/testdata/client_exchange.json`. No external client release or maintainer acceptance was available in this checkout.

### Rollout and measurements

Deploy backend migrations, local verifier support and key refresh to every replica before distributing the frontend or enabling issuance. Verify a representative bearer on every serving replica and through the deployment's ingress. Enable issuance for the pilot organizations. To roll back, disable issuance, keep verification and retained public keys serving, and drain existing bearers through their latest expiry. Confirm a stopped replica has left the serving fleet before removing stale readiness records after an ungraceful shutdown.

The design-partner target is January 18, 2027. The GitHub Action and Terraform provider target the Grafana 13.2 preview on February 10. Coordinate GitLab CI, grafanactl, Operator and Alloy projected-file renewal with each consumer's maintainer. Capture versions and successful operations in the preset table when those builds are available. Cloud enablement targets March 1 and Grafana 13.4 GA targets May 12.

For SC-003, record each delegate's elapsed time from opening the account to the first successful automation run and compute the median against ten minutes. For SC-001, divide Cloud stacks using workload identity with Terraform by all active Terraform-provider stacks at the end of Q3 2027, targeting at least 30%. For SC-002, compare annual secret-scanner revocations to the 4,870 baseline, targeting at most 2,435. These measurements require participant and Cloud reporting data.

### Local paired load result

Both processes used the same binary and local SQLite database. With router logging and database instrumentation enabled, an open-loop driver offered 2,000 authenticated `GET /api/org` requests per second for one second per credential type. Requests alternated between replicas and used the same Viewer account. The counter covers the authentication service and all its post-authentication hooks.

| Credential | Successful / offered | Completed requests/s, including drain | Authentication database calls |
| --- | ---: | ---: | ---: |
| Managed | 2,000 / 2,000 | 481.9 | 2,630 |
| Workload | 2,000 / 2,000 | 1,997.7 | 0 |

The first workload search on each replica also recorded zero authentication database calls. The corresponding managed searches recorded eight and six. This local result covers a short burst on one host. A representative staging deployment, production ingress, sustained traffic and the external client builds remain outstanding for T035–T037.
