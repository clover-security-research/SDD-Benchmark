# Contract: Configuration-as-code shape

Covers FR-056. Core provides a data-bound `GlobalConfiguration` with symbol `serviceAccounts` in the security
category; where the configuration-as-code capability is installed it is read and exported as below.

```yaml
security:
  serviceAccounts:
    maxExchangedTokenLifetimeMinutes: 720          # 15..1440, default 720
    providers:
      - displayName: "GitHub Actions"
        issuer: "https://token.actions.githubusercontent.com"
        type: "GITHUB_ACTIONS"                     # GITHUB_ACTIONS | GITLAB_CI
      - displayName: "Kestrel GitLab"
        issuer: "https://gitlab.kestrel.example"
        type: "GITLAB_CI"
    accounts:
      - folder: "team-payments"
        name: "deployer"
        disabled: false
        grants:
          - folder: "team-payments"                # first grant must be the account's own folder
            permissions: ["Item/Read", "Item/Build", "Item/Cancel"]
          - folder: "platform/shared-deploy"
            permissions: ["Item/Read", "Item/Build"]
        rules:
          - name: "deploy-main"
            providers: ["GitHub Actions"]          # by display name
            repository: "brightline/payments-api"
            branch: "main"
            lifetimeMinutes: 60
          - name: "pr-checks"
            providers: ["GitHub Actions"]
            repository: "brightline/payments-api"
            event: "pull_request"
            lifetimeMinutes: 30
            limitTo:
              - folder: "team-payments/pr-checks"
                permissions: ["Item/Read", "Item/Build"]
```

## Rules

- Only the permission names of FR-005 are accepted; any other name (in particular any global permission) fails the
  whole apply with a message naming the entry.
- All validation of the UI applies (names, repository first segment literal, `https` unique issuers, lifetime
  ranges, *Limit to* ⊆ scope, provider reachable and self-consistent).
- Declared grants are recorded with grantor kind `CONFIGURATION` (bound by administrator access).
- Applying replaces the declared providers and the declared `(folder, name)` accounts. Accounts created in the UI and
  not declared are left as they are. An account declared earlier and no longer declared is deleted.
- An account whose folder does not exist yet is held as a pending declaration and created when that folder appears.
- Changing a declared rule's providers, conditions or `limitTo` invalidates tokens issued through it, as in the UI.
- Export contains exactly the fields above. Static tokens, their hashes, exchanged tokens, usage statistics and
  histories are never read from or written to this format.
