# Contract: Configuration and Integration

## Configuration as Code

```yaml
security:
  serviceAccounts:
    maximumTokenLifetimeMinutes: 720
    providers:
      - displayName: "GitHub Actions"
        issuer: "https://token.actions.githubusercontent.com"
        type: "GITHUB_ACTIONS"
    accounts:
      - folder: "team-payments"
        name: "deployer"
        enabled: true
        scope:
          - folder: "team-payments"
            permissions: ["Item/Read", "Item/Build", "Item/Cancel"]
          - folder: "platform/shared-deploy"
            permissions: ["Item/Read", "Item/Build"]
        rules:
          - name: "main-deploy"
            providers: ["https://token.actions.githubusercontent.com"]
            repository: "brightline/payments-api"
            branch: "main"
            lifetimeMinutes: 60
          - name: "pull-requests"
            providers: ["https://token.actions.githubusercontent.com"]
            repository: "brightline/payments-api"
            event: "pull_request"
            lifetimeMinutes: 30
            limitTo:
              - folder: "team-payments/pr-checks"
                permissions: ["Item/Read", "Item/Build"]
```

- Folders are written by full name and providers by issuer; both are stored by permanent id. The example's *Limit to* is valid because `pr-checks` lies in `team-payments`.
- Existing accounts and rules are matched by name and keep their UUIDs, so reapplying unchanged configuration revokes nothing. `enabled: false` disables as in the UI.
- Accounts and providers not listed are kept. An omitted `accounts` key changes no account.
- Validation is the same as in the UI. Accounts whose folder does not exist yet wait for it; other failures are reported in an administrative monitor. An account is applied completely or not at all, except that `enabled: false` always takes effect. A new declaration replaces what is still waiting from the previous one.
- An omitted `limitTo` means the full scope; `limitTo: []` means no access. The plugin never exports empty lists, so no access is exported as the account's folder without permissions (`limitTo: [{folder: "team-payments"}]`), which means the same. For the same reason, an account without rules is exported without the `rules` key.
- Token values cannot be set. Export contains no token, hash or usage data.

## System properties

Prefix `jenkins.security.serviceaccounts.`

| Property | Default | Purpose |
|---|---|---|
| `ServiceAccounts.enabled` | `false`, then `true` at release | Feature flag |
| `ServiceAccountExchange.failuresPerMinute` | `120` | Failure limit per remote address |

## Log and events

Logger `jenkins.security.serviceaccounts.audit`, level INFO, one line per event with control characters replaced:

- account, rule and token changes: who, what, when;
- each state-changing HTTP request (method, path, status) and each CLI command name used with a service-account token, with account and, for exchanged tokens, provider, repository, branch and run id.

Failed exchanges are logged with their reason category at FINE on `jenkins.security.serviceaccounts.ServiceAccountExchange`.

`SecurityListener.authenticated2` receives each successful authentication with the account id and no authorities; `failedToAuthenticate` receives refusals that name an account. `loggedIn` is never fired.

## For plugins (`@Restricted(Beta.class)`)

- `ServiceAccounts.isServiceAccount(Authentication)` and `ServiceAccounts.isServiceAccount(User)`.
- `ServiceAccountCause` getters, also in the remote API.
- `ServiceAccountMetrics`: exchanges by provider and result, active accounts, authentications by type.

Plugins must check permissions through `AccessControlled` objects, and must keep an `Authentication` object rather than recreate it from a user name.
