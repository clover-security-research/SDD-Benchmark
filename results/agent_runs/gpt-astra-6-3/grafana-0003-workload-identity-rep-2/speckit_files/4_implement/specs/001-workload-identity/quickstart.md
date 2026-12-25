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

## Implementation and rollout review

The administrator configures an RSA JWKS file outside the repository. The first private RS256 key signs grants. Each key needs a distinct kid and at least 2048 bits. Verifiers can run with only public keys and issuance disabled. Use the same root URL and keys on each replica. Roll out verifiers first, check existing static tokens and test a grant on every replica before enabling issuance. To rotate, deploy the next public key everywhere, restart with the next private signer, then retain the old public key through the longest outstanding expiry. For rollback disable issuance first and keep verification running until all issued grants expire.

Use the instance data source proxy allowlist to approve private hosts, including any redirect or JWKS host and nondefault port. Keep that list narrow. A mapped Admin can exceed the account's basic role. Review delegated account management, require restrictive subject conditions, and examine every expression before preview. A verified mismatch can disclose organization, account and policy names across organizations. Review expected condition values for secrets and use a target UID to restrict selection. Enterprise listeners can subscribe to WorkloadIdentityAuditEvent on the Grafana event bus.

The GitHub Action and Terraform provider target 13.2 preview on February 10, 2027. Coordinate grafanactl, Operator and Alloy renewal checks before Cloud enablement on March 1 and 13.4 GA on May 12. Proposed measurement owners are Cloud product analytics for the share of active Terraform stacks using exchange by September 30, 2027 (target 30%), and the identity security team for calendar-year secret scanning revocations (baseline 4,870, target at most 2,435).

For the disposable Playwright server enable both gates and use a dedicated signing file. Run the serviceaccounts project against its GRAFANA_URL. The scenario creates a temporary account and a separate offline job key, rotates the evidence file and cleans up the dashboard, annotation and account. No external client release, fleet replay or human study is implied by a local test pass.

## Local validation record, December 25, 2026

Two Grafana processes shared an SQLite WAL database, root URL and signing ring. A local Go HTTP driver scheduled 4,000 requests per credential type at 500 microsecond intervals across both processes, alternating Viewer and Admin grants for the same account. Four preflight requests per credential type warmed caches. Request log query counts include authorization and handlers.

| Endpoint | Static | Workload |
|---|---|---|
| GET /api/login/ping | 0 failures, 13.082 s elapsed | 0 failures, 2.001 s elapsed |
| Mean queries including warmup, login ping | 1.055 | 0.732 |
| GET /api/org with 12 s client timeout | 3,483 timeouts or non-200 results | 283 timeouts or non-200 results |

The local verifier reads its key ring from memory and has no storage dependency. The ping workload drained at the offered rate. The organization endpoint saturated this local setup. These are development measurements. SC-003 still needs representative fleet confirmation. No usability participants were available, so SC-001 and SC-004 remain unmeasured. Do not count automated setup or an automated repository correction as human usability data.

The Playwright journey passed on a local Grafana server using embedded authorization. It exercised the environment and rotated-file exchange contract with a test client. Terraform, grafanactl, Operator and Alloy binaries were unavailable, so release-level interoperability remains unverified.
