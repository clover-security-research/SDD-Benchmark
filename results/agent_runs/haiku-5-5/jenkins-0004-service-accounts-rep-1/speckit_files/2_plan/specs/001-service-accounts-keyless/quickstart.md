# Quickstart: Validate Service Accounts & Keyless Access

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Contracts**: [contracts/](./contracts/) | **Data model**: [data-model.md](./data-model.md)

This guide proves the feature works end to end on a local controller. It does not repeat the contracts; it links to them.

> **Status**: The commands below are the expected workflow for this repository and have **not been run**. This machine has no JDK or Maven installed. The first implementation task must confirm each command, and update this file if a command differs.

## Prerequisites

- JDK at the release level set by the Jenkins parent POM (see research.md R-00). Maven 3.9+ (confirm the wrapper or version used by the repository).
- A GitHub Actions workflow or a GitLab CI job you can run against your controller. Or use the test fixtures (below) for offline validation.
- Controller root URL set in *Manage Jenkins → System* (required for any exchange, FR-025).
- For GitLab self-hosted testing, an instance you control, reachable over HTTPS.

## Build and run

From the repository root:

```bash
# Compile core (confirm module name and flags against the existing build)
mvn -pl core -DskipTests install

# Run the service-account test suite (planned package)
mvn -pl core -Dtest='jenkins.security.serviceaccount.**' test

# Start a local controller from the war module (confirm the run goal for this checkout)
mvn -pl war jetty:run
```

Expected: build succeeds; tests pass; controller starts on `http://localhost:8080/` (default).

## Scenario 1: Self-service static token (US1)

1. Sign in as a user with Item/Configure on folder `team-payments` (non-administrator).
2. Open `team-payments` → **Service accounts** → **Create**. Name `deployer`; scope Item/Read, Item/Build, Item/Cancel on `team-payments`.
3. Create a static token with an expiry of 30 days. Copy the value shown once.
4. From a terminal:

```bash
# Expect HTTP 200 for a job in team-payments (Basic: user = account id, password = token)
curl -s -o /dev/null -w '%{http_code}\n' -u 'team-payments/deployer:<token>' \
  http://localhost:8080/job/team-payments/job/<job>/api/json

# Expect HTTP 403 for a global admin page or job configure
curl -s -o /dev/null -w '%{http_code}\n' -u 'team-payments/deployer:<token>' \
  http://localhost:8080/manage/
```

Expected: first `200`, second `403`. Bearer form (`-H 'Authorization: Bearer <token>'`) returns the same results (R-20).

Contract: [contracts/token-use.md](./contracts/token-use.md).

## Scenario 2: Keyless exchange (US2)

1. As administrator, open **Manage Jenkins → Identity providers** → add the **GitHub Actions** preset. Confirm "keys loaded".
2. As the folder owner, add rule `main-deploy`: repository `brightline/payments-api`, branch `main`, lifetime 1 h.
3. From a GitHub workflow on `main` (or the offline fixture below), exchange the identity token:

```bash
curl -s -X POST http://localhost:8080/service-accounts/exchange \
  -H 'Content-Type: application/json' \
  -d '{"accountId":"team-payments/deployer","identityToken":"'"$ID_TOKEN"'"}'
```

Expected: `200` with `token`, `expiresAt` (ISO 8601 UTC), `accountId`, `rule: main-deploy`. Repeat on `feature/x`: `403` with `no matching rule`.

Contract: [contracts/exchange-endpoint.md](./contracts/exchange-endpoint.md).

## Scenario 3: Disable is immediate (US3)

1. Create an account with a static token and an exchanged token.
2. Disable the account. Both tokens → `403` on next use. Exchange → `403 account disabled`.
3. Re-enable. Static token works again. The old exchanged token stays refused; a new exchange succeeds.
4. Delete the `main-deploy` rule. Tokens issued through it are refused.

Contract: [contracts/token-use.md](./contracts/token-use.md) (Revocation and timing).

## Scenario 4: Pull-request rules are explicit (US5)

1. Add rule `main` (no event) and rule `pr-check` (event `pull_request`, job limit to one check job, lifetime 30 min).
2. Present a PR token whose base branch is `main`. Expect the match to be `pr-check`, with only the limited scope and a 30-minute expiry.
3. Present the same token with the `main` rule alone. Expect `403 no matching rule`.

Contract: [contracts/identity-claims.md](./contracts/identity-claims.md) (Rule matching).

## Scenario 5: Debug a failed exchange without an administrator (US6)

1. Trigger a failing exchange (`feature/x`).
2. As a folder member with Item/Read only, open the account's **Exchange history**. Confirm the entry shows time, provider, result, per-rule reasons, normalized claims, raw claims and the identity token.
3. Paste the identity token into the **Rule tester**. It shows the reason, or the matching rule. Confirm no token is issued and no successful exchange is added to history.
4. Edit the rule, re-run the stored token in the tester. It reflects the edit.

Contract: [contracts/admin-ui-and-casc.md](./contracts/admin-ui-and-casc.md) (Account page).

## Scenario 6: Restart keeps long pipelines working (US7)

1. Set the controller maximum to 12 h. Create a rule with lifetime 12 h. Exchange a token.
2. Restart the controller (`Ctrl-C` and restart the run command).
3. Use the same token. Expect success until its expiry.

Contract: [contracts/token-use.md](./contracts/token-use.md) (Controller restart).

## Scenario 7: Attribution (US8)

1. Start a build with an exchanged token from `main`. Expect the build page to show account, provider, repository, branch, workflow and run id.
2. Start a build with a static token. Expect only the account identifier.

Contract: [contracts/token-use.md](./contracts/token-use.md) (Attribution).

## Offline validation with fixtures

Until a real CI platform is available, the exchange can be validated with a locally generated RSA key pair:

1. Serve a discovery document and JWKS for a test issuer over HTTP on localhost (test-only).
2. Sign a compact JWS (RS256) with the test key, with `aud` equal to the controller root URL and claims matching the GitHub or GitLab shape in [contracts/identity-claims.md](./contracts/identity-claims.md).
3. Exchange it and check the results above.

Test code for these fixtures lives under `core/src/test/java/jenkins/security/serviceaccount/verify/` (planned).

## Success check

| Success criterion | How to verify |
|-------------------|---------------|
| SC-001 (under 5 minutes, no administrator) | Time Scenario 1 with a non-administrator folder owner |
| SC-002 (100% out-of-scope refused) | Automated loop of 100 out-of-scope requests (test) |
| SC-004 (PR rules explicit) | Scenario 4 with a `main` rule present |
| SC-005 (disable immediate) | Scenario 3 |
| SC-006 (256 jobs succeed) | Test: 256 parallel exchanges for one account and rule |
| SC-007 (survives restart) | Scenario 6 |
| SC-009 (150 ms p95, cached keys) | Benchmark test on exchange with warm key cache |

## Troubleshooting

- `invalid identity token: audience mismatch`: the root URL in the controller does not match the `aud` the CI platform sent. Fix the root URL or the workflow's audience.
- `identity provider keys unavailable, retry`: the controller cannot reach the provider's JWKS through the configured proxy. Check *Manage Jenkins → Plugins → Advanced → HTTP Proxy*.
- `root URL not configured`: set it in *Manage Jenkins → System*.
