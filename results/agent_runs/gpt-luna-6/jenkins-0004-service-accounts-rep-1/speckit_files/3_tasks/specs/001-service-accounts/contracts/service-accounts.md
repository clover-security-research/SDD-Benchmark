# Service Account Interface Contracts

These contracts define the core HTTP/Stapler interface and authorization behavior for the feature. JSON examples omit optional fields unless noted. Jenkins item paths use normal URL-encoded `/job/{name}` segments.

## Authentication and response rules

- Static credentials are accepted as Basic username/password (`username` is the account's qualified identity; `password` is the static secret) and as `Authorization: Bearer <secret>`.
- Exchanged credentials are accepted as bearer tokens and, for compatibility with Jenkins API-token clients, through Basic using the account's qualified identity and exchanged secret.
- Every authenticated request resolves the token and account, checks token validity and account enablement, and evaluates the current permission against current account/rule grants and the target item's ACL.
- Jenkins administrators may manage any account or provider. Folder/item actions require the relevant current item permission: configure permission for mutations; read permission for listing, history, and rule testing.
- Browser/session mutations require the normal Jenkins crumb. The machine-to-machine exchange endpoint is intentionally sessionless and crumb-free. A supplied workload identity token is its credential.
- Invalid or inactive credentials return the normal Jenkins unauthenticated response. Authenticated callers without the required permission receive the normal Jenkins forbidden response. Validation failures use a JSON error response with a stable `code` and readable `message`.
- No response, error, security log, build cause, or configuration export includes a generated Jenkins credential secret except the one-time static-token creation response and successful exchange response.

## Provider administration

Base path: `/manage/service-account-providers`

| Method and path | Required permission | Contract |
|---|---|---|
| `GET /manage/service-account-providers/api/json` | `Jenkins.ADMINISTER` | Lists provider id, display name, type, issuer, preset, and refresh state. Signing keys/secrets are not returned. |
| `POST /manage/service-account-providers/create` | `Jenkins.ADMINISTER` + crumb | Creates a provider from `displayName`, `providerType`, and `issuer` (or a preset). Validate issuer metadata and fetch keys through the configured proxy before saving. |
| `POST /manage/service-account-providers/{id}/update` | `Jenkins.ADMINISTER` + crumb | Updates provider display name or issuer; validate and refresh before committing. |
| `POST /manage/service-account-providers/{id}/delete` | `Jenkins.ADMINISTER` + crumb | Removes trust in the issuer; later exchanges and token use whose rule depends on this provider are rejected. |
| `POST /manage/service-account-providers/{id}/refresh` | `Jenkins.ADMINISTER` + crumb | Forces metadata/JWKS retrieval. Failure leaves the provider untrusted for keys not already verified. |

Create/update JSON shape:

```json
{
  "displayName": "GitHub Actions",
  "providerType": "GITHUB_ACTIONS",
  "issuer": "https://token.actions.githubusercontent.com",
  "preset": "GITHUB_ACTIONS"
}
```

`providerType` is `GITHUB_ACTIONS` or `GITLAB_CI`. Presets are available for GitHub Actions and GitLab.com. Custom issuer URLs support GitHub Enterprise Server and self-hosted GitLab.

## Folder/item account management

Base path: `{itemUrl}/service-accounts`, where `{itemUrl}` identifies an eligible item group.

| Method and path | Required permission | Contract |
|---|---|---|
| `GET {itemUrl}/service-accounts/api/json` | `Item.READ` | Returns account summaries, scope, ordered rules, token metadata without secrets, last-used time, and exchange history summary. |
| `POST {itemUrl}/service-accounts/create` | `Item.CONFIGURE` + crumb | Creates an account owned by this item group with required name and initial scope. Reject duplicate local names and permissions the caller does not hold. |
| `POST {itemUrl}/service-accounts/import-proposal` | `Item.CONFIGURE` + crumb | Reads the selected existing user's effective permissions in this folder and returns a proposed service-account scope. Does not create a service account or modify/disable the user. |
| `POST {itemUrl}/service-accounts/{accountId}/update` | `Item.CONFIGURE` + crumb | Updates name, scope, rules, or enabled state after full validation. |
| `POST {itemUrl}/service-accounts/{accountId}/disable` | `Item.CONFIGURE` + crumb | Disables the account immediately. |
| `POST {itemUrl}/service-accounts/{accountId}/enable` | `Item.CONFIGURE` + crumb | Re-enables the account subject to current scope and trust rules. |
| `POST {itemUrl}/service-accounts/{accountId}/delete` | `Item.CONFIGURE` + crumb | Deletes the account and makes all credentials unusable. |
| `GET {itemUrl}/service-accounts/{accountId}/api/json` | `Item.READ` | Returns account detail, current scope/rules, token metadata, last-used data, and latest 200 exchange attempts. |

Account create/update request shape:

```json
{
  "name": "release-bot",
  "scopeGrants": [
    {"folderFullName": "engineering/release", "permissionIds": ["Item.READ", "Item.BUILD"]}
  ],
  "trustRules": [
    {
      "repository": "acme/release",
      "branch": "main",
      "event": "push",
      "lifetimeSeconds": 3600
    }
  ]
}
```

An empty/missing rule repository is invalid. Scope grants and narrowed rule scopes are validated against available supported permissions and the actor's current permissions. `Overall/Read` is an implicit baseline for API and CLI operation and is not submitted as a grant; other global permissions cannot be submitted.

Import-proposal request and response:

```json
{"userId": "legacy-bot"}
```

```json
{
  "userId": "legacy-bot",
  "ownerFolder": "engineering/release",
  "proposedScopeGrants": [
    {"folderFullName": "engineering/release", "permissionIds": ["Item.READ", "Item.BUILD"]}
  ]
}
```

The proposal is an editable suggestion for the regular account-create operation. The existing user remains unchanged and enabled.

## Repository representation preview

`GET {itemUrl}/service-accounts/repository-representations?repository={normalizedRepository}` requires `Item.READ`. Returns the provider-specific repository claim representation for each registered GitHub Actions and GitLab CI provider so a folder owner can check that a shared normalized rule will match both.

## Service-account metrics

`GET /manage/service-account-metrics/api/json` requires `Jenkins.ADMINISTER`. Returns active service-account count, authentication counts by static/exchanged token type, and exchange counts grouped by provider and outcome. Counts survive controller restart and contain no credential or claim values.

## Static token management

| Method and path | Required permission | Contract |
|---|---|---|
| `POST {itemUrl}/service-accounts/{accountId}/tokens/create` | `Item.CONFIGURE` + crumb | Creates a named token with `expiresAt` (at most 90 days away). Returns the secret exactly once. |
| `POST {itemUrl}/service-accounts/{accountId}/tokens/{tokenId}/revoke` | `Item.CONFIGURE` + crumb | Revokes the token immediately. |
| `GET {itemUrl}/service-accounts/{accountId}/tokens/api/json` | `Item.READ` | Returns id, name, creation, expiry, revoked state, last-used time, and usage count; never returns secret material. |

One-time create response:

```json
{
  "id": "token-id",
  "name": "release-job",
  "expiresAt": "2027-02-01T00:00:00Z",
  "secret": "<shown-once>"
}
```

## Workload identity exchange

`POST /service-accounts/{accountId}/exchange`

No Jenkins session or crumb is required. The request body is JSON:

```json
{"identityToken": "<provider-issued-oidc-jwt>"}
```

The endpoint validates issuer registration, issuer metadata/key, JWT signature and time claims, and `aud` equal to the configured Jenkins root URL before using claims. It normalizes supported provider claims and evaluates the selected account's rules in configured order. The first matching rule authorizes the exchange. A successful response contains:

```json
{
  "tokenId": "exchanged-token-id",
  "token": "<jenkins-service-account-token>",
  "account": "engineering/release/release-bot",
  "matchedRuleId": "rule-id",
  "expiresAt": "2026-12-22T13:00:00Z"
}
```

For the selected account, return its current exchanged token when it has at least 600 seconds remaining; otherwise issue a replacement. The response does not expose the upstream token or rule secrets. No match returns a stable `NO_MATCHING_RULE` code. An unknown account returns `ACCOUNT_NOT_FOUND`; a disabled account returns `ACCOUNT_DISABLED`. Invalid issuer, signature, audience, not-before, or expiration failures return stable categorized errors and do not authenticate a Jenkins principal.

## Trust rule tester

`POST {itemUrl}/service-accounts/{accountId}/test-rule`

Requires `Item.READ` and a Jenkins session/crumb when invoked through the browser. Request:

```json
{"identityToken": "<provider-issued-oidc-jwt>"}
```

Response reports token validation status, normalized claims, and each ordered rule's match result or reason. It never creates or returns a Jenkins credential and never authenticates a request as the account.

## Exchange history and diagnostics

`GET {itemUrl}/service-accounts/{accountId}/exchanges/api/json` requires `Item.READ` on the owning item. It returns no more than the latest 200 records, ordered newest first. Each record contains timestamp, provider, outcome, matched rule or ordered rule failure reasons, normalized claims, raw claims, and the upstream identity token received. It must not include the issued Jenkins token secret.

## Authentication and build attribution integration

- Static/exchanged credentials are accepted anywhere core accepts API-token authentication, including remote API calls, build triggers, CLI over HTTP, and WebSocket upgrades.
- An authenticated action checks the scope permission on the actual target item and preserves normal Jenkins ACL implications.
- Builds started using the service-account credential receive a `ServiceAccountCause` in their `CauseAction`. Exchanged credentials include provider, repository, branch, workflow, and run id when available.
- Build authorization remains controlled by Jenkins' existing configuration; the cause only records identity and origin.

