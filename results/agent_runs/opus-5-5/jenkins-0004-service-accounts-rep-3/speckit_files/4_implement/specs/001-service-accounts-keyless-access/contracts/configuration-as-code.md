# Contract: Configuration as Code Model

**Requirements**: FR-006, FR-020, FR-024, FR-048, US11 | **Implementation**: `WorkloadIdentityConfiguration` (`@Symbol("workloadIdentity")`, Security category), `ServiceAccountsConfiguration` (`@Symbol("serviceAccounts")`, no UI page), `ServiceAccountDefinition`, `GrantDefinition`, `TrustRuleDefinition`

Core does not depend on the Configuration-as-Code plugin. These classes follow the data-binding conventions (`@DataBoundConstructor`, `@DataBoundSetter`, getters, `@Symbol`) that the plugin discovers automatically, so YAML like the example below applies and exports. Token values are **never** part of this model.

```yaml
security:
  workloadIdentity:
    maxTokenLifetimeMinutes: 720          # 15..1440
    providers:
      - displayName: "GitHub Actions"
        issuer: "https://token.actions.githubusercontent.com"
        type: GITHUB_ACTIONS
      - displayName: "Kestrel GitLab"
        issuer: "https://gitlab.kestrel.example"
        type: GITLAB_CI

unclassified:
  serviceAccounts:
    accounts:
      - folder: "team-payments"
        name: "deployer"
        enabled: true
        grants:                            # first grant must be the owning folder
          - folder: "team-payments"
            permissions: ["hudson.model.Item.Read", "hudson.model.Item.Build", "hudson.model.Item.Cancel"]
          - folder: "platform/shared-deploy"
            permissions: ["hudson.model.Item.Read", "hudson.model.Item.Build"]
        rules:
          - name: "deploy-main"
            providers: ["GitHub Actions", "Kestrel GitLab"]   # by displayName (or issuer URL)
            repository: "kestrel/ledger"
            branch: "main"
            lifetimeMinutes: 60
          - name: "pr-checks"
            providers: ["GitHub Actions"]
            repository: "brightline/payments-api"
            event: "pull_request"
            lifetimeMinutes: 30
            limitTo:
              - folder: "team-payments/pr-checks"   # equal to or below a scope grant folder
                permissions: ["hudson.model.Item.Read", "hudson.model.Item.Build"]
```

> **`limitTo` folder rule**: a `limitTo` folder must equal, or be below, a folder in `grants`, and its permissions must be a subset of that grant's permissions (data model §3). In the example, `team-payments/pr-checks` sits below the `team-payments` grant, and Read and Build are a subset of that grant's permissions.

## Semantics

- **Providers**:
  - Matched by `issuer`. Existing provider UUIDs are kept, so rules and live tokens remain valid.
  - Listing `providers` replaces the whole provider list, as with any JCasC list.
  - Key fetch errors are logged and shown in the admin monitor. They do **not** fail CasC application, because the controller may start without network.
- **Accounts**:
  - Keyed by `folder` + `name`. Declared accounts are created or updated. Accounts not declared are left unchanged.
  - Rules are matched by `name`, which keeps their UUIDs. A rule whose conditions changed gets a new `revision`.
  - Static tokens, history and the revocation timestamp are kept.
- **Validation**:
  - Same as UI saves (data model §1–§3): offered permissions only, valid names, globs, providers, `limitTo` subset and lifetime range.
  - Invalid input throws `IllegalArgumentException` from the setter or constructor, which JCasC reports as a configuration error. Example: `permissions: ["hudson.model.Hudson.Administer"]` → *"Permission hudson.model.Hudson.Administer cannot be granted to service accounts"* (US11-2).
- **Saver check**: Skipped when applied as `ACL.SYSTEM2` (the JCasC default at startup). Enforced when the current authentication is a user, for example a reload triggered by a non-system identity (FR-010, FR-048).
- **Missing folder**: The definition is kept pending and materialized when the folder is created or loaded. A warning is logged until then.
- **Export**: Round-trips every field above. `ServiceAccountsConfiguration.getAccounts()` returns definitions for **all** accounts, whether created through CasC or the UI, so exporting gives a complete picture.
