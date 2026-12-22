# Contract: Configuration as code

**Requirements**: FR-040 | **Research**: R19

The JCasC plugin discovers these through `@Symbol`, `@DataBoundConstructor` and `@DataBoundSetter`; nothing
JCasC-specific is added to core. Static tokens are neither importable nor exported.

```yaml
security:
  workloadIdentity:
    maxTokenLifetimeMinutes: 720          # 15..1440, default 720
    providers:
      - id: github-actions
        displayName: "GitHub Actions"
        issuer: "https://token.actions.githubusercontent.com"
        type: GITHUB_ACTIONS
      - id: kestrel-gitlab
        displayName: "Kestrel GitLab"
        issuer: "https://gitlab.kestrel.example"
        type: GITLAB_CI

unclassified:
  serviceAccounts:
    accounts:
      - folder: "team-payments"
        name: "deployer"
        enabled: true
        scope:
          - folder: "team-payments"
            permissions: ["hudson.model.Item.Read", "hudson.model.Item.Build", "hudson.model.Item.Cancel"]
          - folder: "platform/shared-deploy"
            permissions: ["hudson.model.Item.Read", "hudson.model.Item.Build"]
        rules:
          - name: "main-push"
            providers: ["github-actions"]
            repository: "brightline/payments-api"
            branch: "main"
            event: "push"
            lifetimeMinutes: 60
          - name: "pull-requests"
            providers: ["github-actions"]
            repository: "brightline/payments-api"
            event: "pull_request"
            lifetimeMinutes: 30
            limitTo:
              - folder: "team-payments/pr-checks"
                permissions: ["hudson.model.Item.Read", "hudson.model.Item.Build"]
```

## Semantics

- Permission values are `Permission.getId()` strings; the short forms `Item/Build` are also accepted on input.
- Applying a configuration creates missing accounts and updates existing ones (matched by folder + name); accounts
  not listed are not deleted. Rule revisions change only for rules whose fields changed (re-applying identical YAML
  does not invalidate exchanged tokens).
- Rejected with a configuration error: global permissions or unknown permission ids, non-folder or missing folders,
  first grant not the owning folder, owner wildcard in `repository`, unknown provider ids, lifetime outside range,
  duplicate names, issuer not `https`. Provider discovery/JWKS fetch failures on CasC load are **not** fatal
  (reported by `ProviderKeyRefreshMonitor`) so the controller can start offline.
- Export omits `version`, `generation`, rule `revision`, change log, history and static tokens.
