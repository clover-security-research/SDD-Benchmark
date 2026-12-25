# Contract: Configuration as Code, Java API, Observability

Covers FR-043, FR-044, FR-054 – FR-056.

## Configuration as code (data-bound model)

Core exposes the model through data-bound setters and `@Symbol`s; the configuration-as-code plugin
maps it. Shape (under the security section):

```yaml
security:
  serviceAccounts:
    enabled: true
    maxTokenLifetimeMinutes: 720
    providers:
      - displayName: "GitHub Actions"
        issuer: "https://token.actions.githubusercontent.com"
        type: GITHUB_ACTIONS
      - displayName: "Company GitLab"
        issuer: "https://gitlab.example.com"
        type: GITLAB_CI
    accounts:
      - folder: "team-payments"
        name: "deployer"
        scope:
          - folder: "team-payments"
            permissions: ["Item/Read", "Item/Build", "Item/Cancel"]
        rules:
          - name: "main-deploys"
            providers: ["GitHub Actions"]
            repository: "brightline/payments-api"
            branch: "main"
            lifetimeMinutes: 60
```

- Token values can never be supplied or exported.
- Permissions outside the catalogue are rejected (load fails with a clear message).
- This channel is administrator-level: the "no more than you have" check is not applied; grants are
  recorded as approved by `configuration-as-code`, with no exclusions computed.
- An account whose folder does not exist is skipped with a warning and applied when the folder appears.
- Providers are matched by issuer on re-application, so their ids (and tokens issued through them)
  survive an unchanged reload.

## Java API added to core

| Element | Kind | Stability |
|---|---|---|
| `jenkins.security.serviceaccounts.ServiceAccountCause` | `Cause` subclass with getters `getAccountId()`, `getProvider()`, `getRepository()`, `getBranch()`, `getWorkflow()`, `getRunId()`; `@Exported` | public |
| `SecurityListener#serviceAccountAuthenticated(String accountId, String tokenKind)` and `SecurityListener.fireServiceAccountAuthenticated(…)` | new callback, default no-op | public |
| `ServiceAccounts.isServiceAccount(Authentication)` | static helper for plugins | public |
| `ServiceAccounts.authenticationFor(Queue.Item)` | scope-limited authentication of the triggering token, or `null` | public (for `QueueItemAuthenticator`s) |
| everything else in `jenkins.security.serviceaccounts` | implementation | `@Restricted(NoExternalUse.class)` |

Existing public signatures do not change. `authenticated2` of `SecurityListener` is **not** invoked
for service accounts (it would create a user record).

## Logs

| Logger | Level | Content |
|---|---|---|
| `jenkins.security.serviceaccounts.audit` | INFO | who, what, when for every change to accounts, scopes, rules, tokens, providers |
| `jenkins.security.serviceaccounts.exchange` | FINE | each failed exchange with its reason category |
| `jenkins.security.serviceaccounts` | WARNING | key refresh failures, stale keys |

No log line contains a token value or an identity token; claim values are stripped of control characters.

## Counters (administrator page and `manage/service-accounts-admin/api/json`)

| Name | Dimensions |
|---|---|
| `exchanges` | provider × result (`issued`, `reused`, `no_matching_rule`, `invalid_identity_token`, `rate_limited`, `unavailable`) |
| `tokenAuthentications` | type (`static`, `exchanged`) × result (`accepted`, `refused`) |
| `activeAccounts` | — (gauge: enabled accounts) |

## System properties

| Property | Effect |
|---|---|
| `jenkins.security.serviceaccounts.ServiceAccounts.DISABLED` | `true` forces the feature off regardless of configuration |
