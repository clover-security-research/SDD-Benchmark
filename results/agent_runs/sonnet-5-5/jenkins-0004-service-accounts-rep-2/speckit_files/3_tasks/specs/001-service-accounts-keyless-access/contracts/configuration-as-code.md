# Contract: Configuration as code

Controller level (unclassified root `serviceAccounts`):
```yaml
unclassified:
  serviceAccounts:
    maxTokenLifetimeMinutes: 720
    providers:
      - displayName: GitHub Actions
        issuerUrl: https://token.actions.githubusercontent.com
        type: GITHUB_ACTIONS
```
Per folder (property name `serviceAccounts`, applied via `ServiceAccountsConfigurer`):
```yaml
serviceAccounts:
  - name: deployer
    enabled: true
    scope:
      - folder: team-payments
        permissions: [Item/Read, Item/Build, Item/Cancel]
    rules:
      - name: main-deploys
        repository: brightline/payments-api
        branch: main
        lifetimeMinutes: 60
```
Static token values are never exported; tokens are not configurable as code. Same validation as UI (FR-008 applies to the applying principal; system applies as SYSTEM).
