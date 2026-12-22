# Management and Diagnostics Contract

| Surface | Access | Behavior |
|---|---|---|
| Folder » Service Accounts | Owning folder Item/Read or administrator | List name, status, scopes, ordered rules and last used. Drill into latest exchange attempts and open tester. A grant target's readers do not thereby gain access to an account owned elsewhere. |
| Folder account editor | Owning folder Item/Configure or administrator | Create, edit, disable, re-enable or delete. Offer only visible eligible folders. Validate all requested permissions on their target and report missing permissions together. Show repository representations for each provider. |
| Token management | Owning folder Item/Configure or administrator | Issue named static tokens with expiry and show value once. Revoke by token ID. Show usage and active exchange expiries without credential material. |
| Rule tester | Owning folder Item/Read or administrator | POST a fresh signed assertion with an ordinary Jenkins crumb or API-token authentication. Show verification outcome, available safe claim values and rule-by-rule outcomes. Issue no credentials and change no account configuration or history. |
| Manage Jenkins » Security » Workload identity providers | Administrator | Add/edit/remove providers and control the lifetime cap. Shipped settings enable the feature with no providers and a 12-hour cap. Presets cover GitHub Actions and GitLab.com and accept custom issuer settings for compatible self-hosted products. |
| Manage Jenkins » Service Accounts | Administrator | List accounts across folders. Preview import of a source user and chosen destination folder, review the permissions held by that user there, and confirm the subset to grant. Create a disabled account and preserve the source user and tokens. |

Use normal Jenkins permission, POST and crumb checks on protected form submissions. Store and display only bounded diagnostic claims relevant to matching. For failed verification, display available allowlisted claims as unverified, with no rule match evaluated. Return an authorization failure for direct access by nonreaders. Keep user-supplied text escaped in responses and out of unstructured log messages.

## Configuration as Code

Adopt the configuration shape below. The folder's surrounding document follows the installed folder configuration integration. Configuration imports go through the same validation and lifecycle rules as interactive edits. Explicit removal of managed rules or providers enforces ordinary revocation. Reapplying identical settings preserves existing account/rule/provider IDs and revisions. Use repository examples and integration tests to establish binding and export behavior.

```yaml
unclassified:
  workloadIdentityProviders:
    lifetimeCapMinutes: 720
    providers:
      - name: GitHub Actions
        issuer: https://token.actions.githubusercontent.com
        mapping: GITHUB
```

Within a folder's configuration node:

```yaml
serviceAccounts:
  - name: deployer
    enabled: true
    grants:
      - folder: team-payments
        permissions: [hudson.model.Item.Read, hudson.model.Item.Build]
    rules:
      - name: main-release
        repository: example/payments
        branch: main
        event: push
        lifetimeMinutes: 60
```

Represent rule scope limits as optional folder/permission lists using the grant structure. An omitted limit inherits account scope. Management exports exclude token values and verifiers, signing material, diagnostics and usage. See [model and transitions](../data-model.md).
