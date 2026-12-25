# Contract: Administration UI, Folder Tab and Configuration-as-Code

**Covers**: FR-006, FR-013 to FR-016, FR-043, FR-044, FR-045, FR-046, FR-047, US4 s1 and s3, US6 s4, US9.

## Folder tab: "Service accounts" (`ServiceAccountItemGroupAction`)

Shown on each folder (any `ItemGroup`) to users who can read it (FR-043). Lists, per account (FR-044):

| Column | Source |
|--------|--------|
| Account identifier | `ownerFullName/name` |
| Scope | grants: folder and permissions |
| Rules | count and names, each with lifetime |
| Disabled | yes/no |
| Last used | latest of static and exchanged use (in memory, R-04) |
| Active exchanged tokens | count of rules with a current, unexpired token in the reuse map |

Actions visible only with folder-owner rights (Item/Configure on the folder): Create account, Migrate existing user (FR-047). Jenkins administrators see all accounts in every folder.

## Account page (`ServiceAccount`)

| Section | Who can see | Who can act |
|---------|-------------|-------------|
| Overview and scope | Item/Read on owner folder | Owner: edit scope (save runs FR-007 check); folder picker lists every folder the owner can see (FR-006) |
| Rules | Item/Read | Owner: add, edit, reorder, delete (FR-017); lifetime range validated (FR-023); "Limit to" validated against scope (FR-022) |
| Static tokens | Item/Read: name, creation, expiry, last used, usage count (FR-010) | Owner: create (expiry ≤ 90 days; plain value shown once, FR-008); revoke |
| Disable / enable / delete | Item/Read | Owner only (FR-005) |
| Exchange history | Item/Read (FR-041, US6 s1) | none (read only) |
| Rule tester | Item/Read (FR-042) | paste identity token → shows matching rule or reasons; never issues a token or records history |
| Change history | Item/Read (FR-039) | none |

Folder member with Item/Read only: every create, edit, disable, delete and token action is absent and any direct POST is refused (US6 s4, FR-043).

Rule editor: next to the repository field, the repository is shown as each registered provider writes it (FR-019, see `identity-claims.md`).

Scope editor: offers only the FR-004 permissions. `Credentials/View` appears only when the credentials feature is installed. Global permissions are never offered.

## Identity-provider page (`IdentityProviderRegistry`)

- Administrator only (FR-013).
- Presets: GitHub Actions (`https://token.actions.githubusercontent.com`) and GitLab.com (`https://gitlab.com`), one click, active immediately (FR-014, US9 s1).
- Self-hosted GitLab and GitHub Enterprise Server: display name, issuer address and type. Saved only if discovery and JWKS fetch succeed (FR-014, US9 s2).
- Each provider shows: last successful key fetch time and last failure (FR-015).
- No provider registered by default (FR-016).

## Controller settings

- Administrator sets controller maximum token lifetime, 15 minutes to 24 hours, default 12 hours (FR-045). Out-of-range is refused (US9 s4). Lowering it below an existing rule's lifetime is refused with the list of affected rules (decision).
- Root URL check: an advisory line on the page when the root URL is unset, because every exchange is refused until it is set (FR-025).

## Migration (`ServiceAccountMigration`, FR-047)

- Folder owner chooses an existing user and a folder.
- Proposed scope = folder grant with each FR-004 permission the user holds there (ACL check).
- Creates a service account. The user is not changed or disabled (US9 s3, Assumptions).

## Configuration as code (FR-046)

Same fields as the UI, expressed as data-bound properties:

```yaml
jenkins:
  identityProviders:          # administrator scope
    - displayName: GitHub Actions
      issuer: https://token.actions.githubusercontent.com
      type: GITHUB_ACTIONS
  serviceAccountConfiguration:
    maxTokenLifetime: 12h
  folders:                    # shown here as a shape only; folder config lives with the folder plugin
    team-payments:
      serviceAccounts:
        - name: deployer
          scope:
            - folder: team-payments
              permissions: [Item/Read, Item/Build, Item/Cancel]
          rules:
            - name: main-deploy
              repository: brightline/payments-api
              branch: main
              lifetime: 1h
```

**Notes**
- The top-level YAML keys are a proposal. The configuration-as-code plugin defines the real keys; this repository only exposes data-bound fields (R-23).
- Folder-owned accounts in CasC depend on the folder plugin's CasC support (R-24).

## Error and message conventions

- All strings go in `core/src/main/resources/jenkins/security/serviceaccount/Messages.properties` through the generated `Messages` class, following core convention.
- Refusals shown in the UI state the missing permission or the failing check, never a token value.
