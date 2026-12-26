# Contract: Configuration as Code

Requirement: FR-057. Data-bound to the `serviceAccounts` symbol; no dependency on the Configuration as Code plugin.

```yaml
unclassified:
  serviceAccounts:
    maxTokenLifetimeMinutes: 720
    providers:
      - displayName: "GitHub Actions"
        issuer: "https://token.actions.githubusercontent.com"
        type: "GITHUB_ACTIONS"
      - displayName: "Kestrel GitLab"
        issuer: "https://gitlab.kestrel.example"
        type: "GITLAB_CI"
    accounts:
      - folder: "team-payments"
        name: "deployer"
        description: "Deploys the payments services"
        enabled: true
        scope:
          - folder: "team-payments"
            permissions: ["Item/Read", "Item/Build", "Item/Cancel"]
          - folder: "platform/shared-deploy"
            permissions: ["Item/Read", "Item/Build"]
        trustRules:
          - name: "deploy from main"
            providers: ["GitHub Actions"]
            repository: "brightline/payments-api"
            branch: "main"
            lifetimeMinutes: 60
          - name: "pull request checks"
            providers: ["GitHub Actions"]
            repository: "brightline/payments-api"
            event: "pull_request"
            limitTo:
              - folder: "team-payments/pr-checks"
                permissions: ["Item/Read", "Item/Build"]
            lifetimeMinutes: 30
```

- The rules of [data-model.md](../data-model.md) apply. An invalid declaration fails as a whole with the reason. Only administrators can apply configuration, so FR-009 is met by their rights.
- **Omitted `accounts` or `providers`**: that section is left unchanged. **An empty list**: all managed accounts, or all providers, are removed.
- Existing accounts match by folder and name and keep their UUID, static tokens and history. Rules match by name and keep their UUID. Providers match by issuer.
- A declaration that would take an id belonging to a person is refused.
- Accounts whose folders do not exist yet are applied when the folders appear.
- Omitted `limitTo` means no limit.
- **Export** contains everything above for all accounts, and no static tokens, hashes or keys.
