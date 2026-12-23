# Declarative Configuration Contract

## Configuration surface

Expose the controller maximum lifetime, identity providers, and folder-owned account definitions through the bean-bound service-account global configuration. Jenkins Configuration as Code may bind that global configuration when installed; Jenkins core must not depend on that plugin. Configuration reload uses declarative values as the source of truth for provider and account policy.

An illustrative Jenkins Configuration as Code fragment:

    unclassified:
      serviceAccountConfiguration:
        maximumCredentialLifetimeMinutes: 720
        providers:
          - id: github-actions
            type: GITHUB_ACTIONS
            displayName: GitHub Actions
            issuer: https://token.actions.githubusercontent.com
          - id: engineering-gitlab
            type: GITLAB_CI
            displayName: Engineering GitLab
            issuer: https://gitlab.example.com
        accounts:
          - folder: teams/release
            name: deploy
            enabled: true
            grants:
              - folder: teams/release
                permissions:
                  - item.READ
                  - item.DISCOVER
                  - item.BUILD
              - folder: shared/release-tools
                permissions:
                  - item.READ
                  - item.BUILD
            trustRules:
              - name: protected-main
                repository: acme/release-service
                branch: main
                event: push
                lifetimeMinutes: 720
                grants:
                  - folder: teams/release
                    permissions:
                      - item.READ
                      - item.BUILD

## Validation and merge behavior

- Maximum lifetime is an integer from 15 to 1440 minutes; default is 720 minutes.
- Provider issuer values are unique, absolute HTTPS URLs and are used to obtain provider discovery/JWKS metadata.
- Provider IDs, account names, and rule names are stable identifiers within their documented scope.
- Account names are unique within the specified folder.
- The account's owning folder is automatically the first required scope grant; a declarative configuration that omits it is normalized to include it, while an explicit duplicate is rejected.
- All folder paths must resolve. Permission values must be in the supported whitelist and available on the controller.
- Every trust rule requires a repository condition, a lifetime within the controller maximum, and scopes contained by the account scope.
- Invalid configuration is rejected with a path-specific error and must not partially apply provider or account changes.
- Declarative reload updates policy records atomically. Account disablement takes effect on subsequent credential authentication.
- Do not serialize generated static-token plaintext, raw identity tokens, or issued credential plaintext into configuration. Static tokens are created through the one-time UI flow; configuration can enable/disable the account and revoke credentials by account disable/delete.
- Runtime UI changes to declaratively managed policy may be overwritten by a later configuration reload. UI changes are supported for non-declarative installations and must still be auditable.

## Administration authorization

- Provider registration/removal and controller maximum changes require Jenkins administrator permission.
- Folder account creation, edits, scope changes, rule changes, account disable/enable, deletion, and static credential lifecycle require `Item.CONFIGURE` on the owning folder or Jenkins administrator permission.
- Read-only account, scope, trust rule, and exchange history views require `Item.READ` on the owning folder.
- The rule tester requires folder read access and never issues a credential.
- Every mutation records actor, changed values, and timestamp.
