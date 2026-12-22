# Contract: Configuration as Code

Implements FR-009, FR-039. Requires the Configuration-as-Code plugin; core exposes
`@DataBoundConstructor`/`@DataBoundSetter`/`@Symbol` bindings only.

```yaml
security:
  workloadIdentity:
    maxTokenLifetime: 720          # minutes, 15..1440
    providers:
      - gitHubActions:
          displayName: "GitHub Actions"
          issuerUrl: "https://token.actions.githubusercontent.com"
      - gitLab:
          displayName: "Kestrel GitLab"
          issuerUrl: "https://gitlab.kestrel.example"
  serviceAccounts:
    accounts:
      - folder: "team-payments"
        name: "deployer"
        description: "Deploy bot"
        enabled: true
        scope:
          - folder: "team-payments"            # must be first and equal to `folder`
            permissions: ["Item/Read", "Item/Build", "Item/Cancel"]
          - folder: "platform/shared-deploy"
            permissions: ["Item/Read", "Item/Build"]
        rules:
          - name: "main-deploy"
            providers: ["GitHub Actions"]      # displayName or issuerUrl
            repository: "brightline/payments-api"
            branch: "main"
            lifetime: 60                       # minutes
          - name: "pr-checks"
            providers: ["GitHub Actions"]
            repository: "brightline/payments-api"
            event: "pull_request"
            lifetime: 30
            limitTo:
              - folder: "team-payments/pr-checks"
                permissions: ["Item/Read", "Item/Build"]
```

Permissions are written as `Group/Name` (as in matrix-auth CasC) or full ids
(`hudson.model.Item.Build`).

## Semantics

- Apply is a non-destructive **upsert** keyed by `folder` + `name`; undeclared accounts are untouched;
  declared rules replace the account's rule list; declared scope replaces the scope.
- Validation: FR-003 (first grant = own folder), FR-004 (allowed permissions only; global permissions
  are an error), rule validation (Repository required, literal owner, lifetime bounds, providers exist).
  FR-008 is not applied (administrator path).
- Folders that do not exist yet: the declaration is kept and applied when the folder is loaded or
  created; a warning is logged meanwhile.
- Static tokens cannot be declared or exported.
- Export (`/manage/configuration-as-code/export`) emits all accounts in the same shape.
