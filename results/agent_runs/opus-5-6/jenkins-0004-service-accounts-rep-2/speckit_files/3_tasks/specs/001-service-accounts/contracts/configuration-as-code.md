# Contract: Configuration as Code

Implements FR-059. Requires the Configuration as Code plugin; core only exposes data-bound configuration.

```yaml
unclassified:
  workloadIdentityProviders:
    maximumTokenLifetimeMinutes: 720
    providers:
      - displayName: "GitHub Actions"
        issuer: "https://token.actions.githubusercontent.com"
        type: GITHUB_ACTIONS
      - displayName: "Kestrel GitLab"
        issuer: "https://gitlab.kestrel.example"
        type: GITLAB_CI
  serviceAccounts:
    folders:
      - folder: "team-payments"
        accounts:
          - name: "deployer"
            description: "Deploys the payments API"
            disabled: false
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
                limitTo:
                  - folder: "team-payments/pr-checks"
                    permissions: ["Item/Read", "Item/Build"]
                lifetimeMinutes: 30
```

## Behaviour

- **Validation** is the same as in the UI. Structural errors fail the whole application. The applying authority is the administrator, so the hold check passes.
- **Matching**: providers by issuer; accounts by folder and name; rules by name within the account. A match keeps its UUID, so applying the same file twice changes nothing and live tokens keep working.
- **Replacement**: scope and rules of a listed account are replaced as a whole. A provider missing from a listed `providers` is removed, which revokes its tokens. Accounts not listed, and static tokens, are untouched.
- **Rules reference providers by issuer.** An unregistered issuer is an error. `workloadIdentityProviders` may appear in the same file, in any order.
- **Folders that do not exist yet**: the entry is kept, logged, and applied when the folder is loaded or created.
- **Unreachable provider**: configuration is still saved so that a controller can start during an outage; the error is logged and shown, and exchanges fail until keys are fetched. This is the only difference from the UI.
- **Secrets**: there is no attribute for static tokens. Supplying one is an unknown-attribute error, and exports contain none.
