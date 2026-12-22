# Quickstart Validation

Run these checks after implementation with the checkout's pinned Go and Node versions, pnpm, curl and jq. Use a disposable Grafana installation, two orgs, an Editor with Admin access to a test service account, a read-only account user and test issuers. Use the [interface contract](contracts/workload-identity.md) for configuration and request fields.

## Start and configure

Enable `workloadIdentity` and `[workload_identity] enabled` in `conf/custom.ini`. Approve the test issuer and its discovery and key destinations. Run `make run` and `pnpm start` in separate terminals. Create a test account with an Admin role. In its UI, add GitHub policies for one repository with PR Viewer and main Admin mappings, plus an independent exact subject binding for the mismatch test. Use the root URL as audience. Set up a second org and account to verify explicit account targeting. Obtain a fresh OIDC token from an approved test workload and place it in `SUBJECT_TOKEN` without printing it.

```bash
set +x
GRAFANA_URL=http://localhost:3000
ACCOUNT_UID="replace-with-test-account-uid"
ORG_ID="replace-with-test-org-id"
EXCHANGE_JSON=$(curl --silent --show-error --fail-with-body \
  --data-urlencode 'grant_type=urn:ietf:params:oauth:grant-type:token-exchange' \
  --data-urlencode 'subject_token_type=urn:ietf:params:oauth:token-type:id_token' \
  --data-urlencode "subject_token=$SUBJECT_TOKEN" \
  --data-urlencode "service_account_uid=$ACCOUNT_UID" \
  "$GRAFANA_URL/api/serviceaccounts/token-exchange")
jq '{token_type,expires_in,service_account_uid,effective_role}' <<< "$EXCHANGE_JSON"
GRAFANA_AUTH=$(jq -er '.access_token | select(startswith("glwi_"))' <<< "$EXCHANGE_JSON")
curl --silent --show-error --fail-with-body \
  -H "Authorization: Bearer $GRAFANA_AUTH" -H "X-Grafana-Org-Id: $ORG_ID" \
  "$GRAFANA_URL/api/search"
unset EXCHANGE_JSON SUBJECT_TOKEN GRAFANA_AUTH
```

Replace the account and org placeholders before running. Run on an isolated test machine because the commands pass temporary credentials as process arguments.

## Verify the outcomes

| Scenario | Expected outcome |
| --- | --- |
| GitHub PR, then main | Default 3,600-second credential. PR can read and cannot write even with broader account-specific grants. Main gets Admin within current account authority. |
| Organization scope | Same-org selection and separate authorized exchange for the second account work. Conflicting or malformed org headers and ambiguous UID targeting fail. |
| Issuer matrix | Repeat exchange and read for GitLab.com, private GitLab, Kubernetes and generic OIDC. Private GitLab can use empty conditions. Test private Kubernetes discovery and a disconnected cluster with pasted public JWKS. Deny an unapproved destination and verify bounded key refresh after rotation. |
| Diagnostics | With a verified bound token, mismatch a secondary claim and inspect its expected and actual values. Without a binding, expect a generic error and correlation ID. Signature and time errors have distinct reasons. |
| Policy management | Use Check issuer and Check policy with a sample token and authorized replay. Verify no token in either result. Verify reader and manager privileges, policy quota, history retention, and redaction. |
| Disable and expiry | Disable the policy, account and org in separate runs and try fresh exchanges on another replica. Repeat with policy deletion. Confirm policy and org exchange disables leave earlier credentials usable until expiry if account authorization remains valid. |
| Clients | Run PR and main Terraform workflows with the Action and GitLab CI job tokens. Validate environment and file inputs and renewal in Terraform and grafanactl, and projected token rotation in Operator and Alloy. |
| Performance and usability | Compare database reads on cold and warm caches and completion rates at 2,000 requests/s with existing service-account Bearer auth. Time first setup and measure claim diagnosis from pipeline output against the spec thresholds. |

## Automated checks

Once the new packages and tests exist, run the focused backend and frontend suites.

```bash
go test ./pkg/services/serviceaccounts/... ./pkg/services/authn/...
pnpm exec jest --no-watch --runInBand public/app/features/serviceaccounts
```

Run SQL-dependent tests against SQLite, PostgreSQL and MySQL using the repository's integration targets. Cover clock boundaries and retention with controlled time, cross-replica issuance and quota races, signed credential expiry, org isolation, RBAC scopes, downstream authorization and redacted audit output.
