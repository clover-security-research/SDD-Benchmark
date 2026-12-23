# Quickstart: Validate Service Accounts and Keyless Pipeline Access

This guide is for implementation validation in the Jenkins source checkout. The test class names below are planned targets for the implementation; this planning step does not execute tests.

## Prerequisites

- JDK 21 or newer and Maven, matching this Jenkins checkout.
- The repository's normal Maven settings and dependency access.
- Jenkins test-harness dependencies.
- A Folder plugin fixture for tests that exercise folder ownership and nested folders.
- Test signing keys and a local provider discovery/JWKS fixture; do not use live CI tokens or production signing keys.

## Run focused unit validation

From the repository root, run the token verifier, claim normalization, trust-rule matching, scope validation, and persistence tests:

    mvn -pl core -Dtest=jenkins.security.serviceaccount.IdentityTokenVerifierTest,jenkins.security.serviceaccount.IdentityClaimNormalizerTest,jenkins.security.serviceaccount.TrustRuleMatcherTest,jenkins.security.serviceaccount.ServiceAccountConfigurationTest test

Expected result: all deterministic tests pass. Invalid issuer, signature, algorithm, time, audience, rule scope, and unsupported permission inputs are rejected. Repeated exact/glob evaluations are case-sensitive and preserve configured order.

## Run Jenkins integration validation

Run authentication, endpoint, UI authorization, lifecycle, restart, and build-attribution scenarios:

    mvn -pl test -am -Dtest=jenkins.security.serviceaccount.ServiceAccountAuthenticationTest,jenkins.security.serviceaccount.ServiceAccountExchangeTest,jenkins.security.serviceaccount.ServiceAccountFolderActionTest,jenkins.security.serviceaccount.ServiceAccountRestartTest,jenkins.security.serviceaccount.ServiceAccountBuildAttributionTest -Dsurefire.failIfNoSpecifiedTests=false test

Expected result: authenticated requests use standard Jenkins Basic username/token requests; authorization respects the service-account scope on API and build operations; folder readers cannot mutate records; folder owners cannot grant permissions they do not hold; account disablement invalidates subsequent requests.

## Validate the end-to-end scenarios

1. **Folder-local account and scope**: Create two folders with same-named accounts and confirm their identifiers are independent. Grant the first account access to its own folder and a visible shared folder. Confirm granted actions work in both and an item outside both grants returns access denied.
2. **Static credential lifecycle**: Create a named token expiring within 90 days. Confirm plaintext appears only in the creation response, the credential works on an existing Basic-auth Jenkins operation, and expiration, revocation, account disablement, and deletion deny later requests.
3. **OIDC exchange and issuer verification**: Register a test GitHub Actions or GitLab CI issuer backed by the local JWKS fixture. Exchange a correctly signed token with the controller root URL audience and matching repository/branch rule. Confirm the response includes the credential, expiry, account ID, and matched rule. Confirm unknown issuer, bad signature, expired/not-yet-valid token, wrong audience, and no matching rule issue no credential.
4. **Pull-request isolation**: Configure a main-branch rule and a separate pull-request rule restricted to a validation folder. Confirm a pull-request/merge-request identity cannot match the branch-only rule or reach deployment jobs.
5. **Provider normalization and key rotation**: Supply equivalent normalized repository/branch claims from both supported provider adapters. Rotate the fixture key; confirm a known cached key works without a fetch, an unknown key identifier triggers a bounded refresh, and refresh failure denies exchange.
6. **Retry and fan-out**: Exchange the same still-valid identity token repeatedly and verify active issuance is reused. Submit 256 exchanges for one account within one minute and confirm all valid requests succeed without one new credential record per retry.
7. **Restart and immediate disablement**: Issue a credential, restart the test controller, and confirm it works until expiry. Disable the account and confirm the next request fails while the credential is unexpired.
8. **History, rule tester, and configuration**: Generate more than 200 attempts and confirm only the latest 200 remain. Confirm folder readers can view claims/reasons but cannot mutate accounts or issue credentials with the rule tester. Load the declarative configuration example from [declarative-configuration.md](contracts/declarative-configuration.md) and verify it applies atomically or reports path-specific validation errors.
9. **Performance acceptance**: With provider keys warmed and the local fixture isolated from network variance, measure exchange latency and verify at least 95% of valid exchanges complete below 150 ms. Verify the 256-exchange burst succeeds in the same minute.

## Contract and model references

- The request and response JSON contract is in [exchange-api.yaml](contracts/exchange-api.yaml).
- Persistence, validation, authorization, and lifecycle invariants are in [data-model.md](data-model.md).
- Provider and account configuration shape is in [declarative-configuration.md](contracts/declarative-configuration.md).
