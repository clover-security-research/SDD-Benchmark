# Quickstart: Validate Service Account Access

This guide describes the end-to-end validation scenarios for the implementation. It assumes a Jenkins checkout built with a supported JDK, Maven dependencies available, and the first-party folder implementation installed. The contract for the non-interactive exchange request is [service-account-exchange.openapi.yaml](contracts/service-account-exchange.openapi.yaml); model fields and transition rules are in [data-model.md](data-model.md).

## 1. Run the core service-account test suite

From the repository root, run the targeted JUnit tests once the implementation and tests exist:

```sh
mvn -pl core -am -Dtest=ServiceAccount*Test -Dsurefire.failIfNoSpecifiedTests=false test
```

Expected result: model, persistence, authorization, authentication, exchange, and UI tests pass. These tests should use fixed JWT/JWKS fixtures so they do not depend on GitHub, GitLab, DNS, or external network availability.

## 2. Configure a provider and create a scoped account

1. Start a Jenkins controller with the folder implementation. No provider is required to use static credentials.
2. As an administrator, register a GitHub Actions or GitLab CI provider using its HTTPS issuer. For self-hosted GitLab or GitHub Enterprise Server, enter the matching issuer and provider type. Confirm provider metadata and signing keys can be fetched through the controller's configured proxy.
3. As a folder owner, open the folder's **Service Accounts** action and create a uniquely named account.
4. Add Item/Read and Item/Build on the owning folder and one shared folder. Save. The UI should reject a permission the owner does not hold on the corresponding target.
5. Create a named static token with an expiry within 90 days. Record the returned value securely; revisiting the account must not reveal it.
6. Create or use a descendant test job and an unrelated job outside both grants.

Expected result: the account is visible under the owning folder, has no password or interactive sign-in, and has a stable ID even when its owner path changes. Its static token can read and build within the allowed folders and receives a denial outside the grants. Revoke it and confirm the same credential is rejected. Disable and re-enable the account and repeat the auth check for all token kinds.

## 3. Validate the exchange contract

1. Add an ordered rule with a required repository, an exact or glob branch, optional Environment/Event/Workflow conditions, a reduced scope, and a lifetime between 15 minutes and the configured controller maximum.
2. Obtain a provider identity token whose audience is the Jenkins controller root URL and whose claims match the rule.
3. POST `accountId` and `identityToken` as JSON to `/service-account/v1/exchange`. Use HTTPS. Disable request-body logging at the client and any intermediary.
4. Use the returned credential on a permitted endpoint with `Authorization: Bearer <credential>` and as an HTTP Basic password with the returned account ID as username.
5. Repeat the exchange with the same job context and compatible rule. Repeat again after reducing the rule's effective scope or removing the issuing rule.

Expected result: the successful response includes the opaque access token, expiration, account identity, matched rule, and a request ID. A compatible retry with at least ten minutes remaining returns the current credential. A narrower or changed job context cannot reuse a credential whose scope or attribution is incompatible. Scope reduction, account disablement, and rule removal affect the next request that presents an already-issued credential.

Example request shape (supply token material from a protected CI secret store; do not commit it or enable shell tracing):

```json
{
  "accountId": "3b027b4a-f6bf-4db7-a4b0-6b53e1e65b36",
  "identityToken": "<provider-issued-identity-token>"
}
```

Expected error categories include `invalid_identity_token`, `unknown_issuer`, `provider_unavailable`, `account_disabled`, and `no_matching_rule`. Responses must not contain the submitted identity token, Jenkins credential, or configured rule patterns.

## 4. Exercise claim normalization and failure diagnostics

Use fixture tokens for both provider adapters and verify these cases:

- GitHub `repository`, `base_ref` for pull requests, `ref`, `environment`, `event_name`, `workflow`, and `run_id` normalize as specified in [research.md](research.md).
- GitLab `project_path`, `ref`, `environment`, `pipeline_source`, `ci_config_ref_uri`, and `pipeline_id` normalize as specified. `merge_request_event` becomes `pull_request`.
- Invalid signature, unknown `kid`, unknown issuer, expired token, future `nbf`, wrong audience, and unavailable provider key service all fail closed with an understandable category.
- A pull-request or merge-request token does not match a branch-only rule. The first matching rule wins. A rule tester reports which rule matches or safe per-rule mismatch reasons but creates no Jenkins credential.
- Two hundred and one attempts leave exactly the newest 200 records. Only folder readers can view history; only folder owners can edit accounts, rules, and tokens.

Expected result: original and normalized claims and mismatch categories appear in the protected history and tester. Retained input-token material is encrypted at rest and revealed only from the protected history view. Raw tokens are absent from controller logs.

## 5. Validate authorization, attribution, and restart behavior

1. Use static and exchanged credentials on remote API, build trigger, and CLI-over-HTTP and CLI-over-WebSocket paths.
2. Attempt an allowed action on a granted folder descendant and denied actions outside the grant or outside the listed permissions.
3. Start a build using each credential type and inspect its persisted cause.
4. Restart the controller while an exchanged credential is still within expiry, then re-use it. Reduce account scope, remove its rule, and disable the account in separate checks.
5. As an administrator, preview import of an existing bot user's proposed scope; create the service account only after review and confirm the old user remains unchanged.

Expected result: every supported API-token interface enforces the same current effective scope. Builds identify the service account and credential kind; exchanged builds include provider and available repository, branch, workflow, and run identity. A still-valid exchanged credential survives restart, while a disabled account, reduced scope, or removed rule removes the corresponding access immediately. Import preview does not mutate the original user.

## 6. Load and configuration checks

- Run 256 valid exchanges for one account within one minute with provider keys warm. All should succeed; measure p95 exchange latency separately and confirm it remains under 150 ms in the supported test environment.
- Restart after configuring providers and accounts; confirm global settings and folder-owned account state load, account IDs remain stable, and history remains capped at 200.
- Repeat provider and folder configuration through JCasC when the optional plugin is installed. Repeat static-token operation without JCasC or any provider configured.

Expected result: the controller meets the feature's measurable exchange and concurrency goals in the stated environment, and optional integrations do not prevent the static-account path from loading.
