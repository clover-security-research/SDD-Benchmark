# Contract: Configuration as Code

Covers FR-057 (and FR-014). Effective only when the configuration-as-code integration is installed; core itself only provides the data-bound model it binds to (`WorkloadIdentityConfiguration`, symbol `workloadIdentity`, Security category). Applying configuration requires an administrator, as for all such configuration.

```yaml
security:
  workloadIdentity:
    maxTokenLifetimeMinutes: 720          # 15–1440, default 720
    providers:
      - displayName: "GitHub Actions"
        issuer: "https://token.actions.githubusercontent.com"
        type: GITHUB_ACTIONS              # or GITLAB_CI
      - displayName: "Kestrel GitLab"
        issuer: "https://gitlab.kestrel.example"
        type: GITLAB_CI
    serviceAccounts:
      - folder: "team-payments"
        name: "deployer"
        enabled: true
        scope:
          - folder: "team-payments"       # first entry must be the owning folder
            permissions: ["Item/Read", "Item/Build", "Item/Cancel"]
          - folder: "platform/shared-deploy"
            permissions: ["Item/Read", "Item/Build"]
        rules:
          - name: "main deploys"
            providers: ["GitHub Actions"] # display name or issuer of a declared provider
            repository: "brightline/payments-api"
            branch: "main"
            lifetimeMinutes: 60
          - name: "pull requests"
            providers: ["GitHub Actions"]
            repository: "brightline/payments-api"
            event: "pull_request"
            limitTo:
              - folder: "team-payments/pr-checks"
                permissions: ["Item/Read", "Item/Build"]
            lifetimeMinutes: 30
```

Rules:

- Permissions are written `Group/Name` and must be among the offered item-level permissions; anything else (including any global permission) fails the configuration.
- All validation of the UI applies: names, unique rule names, at least one provider per rule, literal first Repository segment, *limitTo* within scope, lifetime range, https and unique issuers. The actor is the administrator, so the "cannot give more than you have" check is satisfied and no exclusions are recorded.
- Token values are never part of the configuration, in either direction. Static tokens are created in the UI or through the remote API.
- Declared accounts are created or updated; accounts not declared are left alone. A declaration whose folder does not exist yet is applied when the folder is created.
- Export produces the same structure for providers, the maximum lifetime and the declared accounts.
