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

For browser acceptance, enable both gates on the test server and run the workload identity test in the `various` Playwright project.

```bash
GRAFANA_URL=http://localhost:3000 pnpm exec playwright test --project various workload-identity.spec.ts
```

Run SQL-dependent tests against SQLite, PostgreSQL and MySQL using the repository's integration targets. Cover clock boundaries and retention with controlled time, cross-replica issuance and quota races, signed credential expiry, org isolation, RBAC scopes, downstream authorization and redacted audit output.

## Preview client dependencies

The Grafana endpoint is available through the feature flag and instance setting. Preview release tracking also needs the published client versions and evidence from each client repository.

| Client | Preview validation |
| --- | --- |
| GitHub Action and Terraform provider | Exchange with the configured audience in PR and main jobs and supply the result as `GRAFANA_AUTH`. Verify provider renewal from environment and file inputs. Record released versions and workflow runs with the maintainers. |
| GitLab CI | Run a job with a GitLab.com identity token and another with an approved self-managed issuer. Verify the same Terraform operations. |
| grafanactl | Verify environment and file inputs and repeat exchange with a fresh subject token before expiry. |
| Grafana Operator and Alloy | Verify projected token file rereads after Kubernetes rotates the workload token. |
| Enterprise | Verify that policy create, update, and delete events and successful exchanges reach the Enterprise audit sink. |

Track adoption among eligible preview customers and the retirement of long-lived tokens in release reporting against SC-004. Client maintainer coordination and release evidence are pending.

For private DNS issuers, include the HTTPS hostname origin and each private dial-address origin with its port in `allowed_destinations`. Keep the issuer address and its TLS certificate consistent with the issuer metadata. Workload lifetime defaults to one hour per policy and twelve hours at the instance level. The instance can allow up to twenty-four hours within the signing key retention window.

## Local implementation results

| Criterion | Result |
| --- | --- |
| SC-001 | A disposable HTTPS issuer exercised GitHub-style PR and main claims, self-managed GitLab, Kubernetes discovery, disconnected Kubernetes with pasted keys, and generic OIDC against Grafana. A verifier test exercised GitLab.com issuer metadata. These checks used locally signed tokens. Hosted CI jobs and released clients still need preview runs. |
| SC-002 | Scoped diagnostics identified a failed claim and its approved expected and actual values. An unbound subject received a generic mismatch. Timed setup and diagnosis exercises with participants remain pending. |
| SC-003 | In a local SQLite burst of 6,000 `GET /api/search` requests offered at 2,000 requests per second with a three-second client timeout, the standard credential completed 963 requests and the workload credential completed 4,928. Both used the same account and Admin role. The host was saturated. A separate SQL trace counted seven cold and two warm reads for the standard credential, and five cold and one warm for the workload credential. |
| SC-005 | Two local orgs and two Grafana replicas rejected conflicting and malformed org selections and accepted a separate exchange for the second org. The Bearer tests also rejected duplicate org headers. |

The replica lifecycle check covered policy disable and delete, org disable, account disable and delete, and the continued use of outstanding credentials after policy and org disable. Unit tests covered expiry and bounded issuer key refresh.

The Go suites, TypeScript check, frontend build, React tests, and Playwright acceptance passed locally. The OSS audit logger recorded policy mutations and successful exchanges. The local request logs contained no raw workload credentials or subject tokens.

The focused SQL integration suite passed on SQLite, PostgreSQL, and MySQL. The MySQL rerun used an initialized schema and a longer timeout after the first run timed out during fixture setup.
