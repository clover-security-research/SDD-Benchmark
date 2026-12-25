# Contract: Configuration as Code

```yaml
unclassified:
  workloadIdentityProviders:
    maxTokenLifetimeMinutes: 720
    providers:
      - { displayName: "GitHub Actions", issuer: "https://token.actions.githubusercontent.com", type: GITHUB_ACTIONS }
      - { displayName: "GitLab.com", issuer: "https://gitlab.com", type: GITLAB_CI }
jenkins:
  serviceAccounts:
    - folder: team-payments
      name: deployer
      disabled: false
      scope:
        - { folder: team-payments, permissions: [Item/Read, Item/Build, Item/Cancel] }
      rules:
        - { name: main-deploy, repository: brightline/payments-api, branch: main, lifetimeMinutes: 60 }
```
Creation uses the same validation as the UI (administrator semantics for FR-006). Static tokens are never defined in CasC.
