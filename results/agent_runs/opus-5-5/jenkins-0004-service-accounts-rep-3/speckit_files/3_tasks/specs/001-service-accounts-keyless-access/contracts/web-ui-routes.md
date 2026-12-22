# Contract: Web UI and Stapler Routes

**Requirements**: FR-001, FR-005–FR-011, FR-014–FR-017, FR-020–FR-030, FR-037, FR-038, FR-040, FR-042–FR-047 | **Implementation**: Jelly views under `core/src/main/resources/jenkins/security/serviceaccounts/**`, JS under `war/src/main/js/pages/service-accounts/`

Conventions:
- Every mutating route is `@POST` (`@RequirePOST`) and needs a crumb when called from a browser session.
- **Owner** = Item/Configure on the folder (administrators have it implicitly) **and** a current authentication that is not a service account (FR-015, FR-044).
- **Reader** = Item/Read on the folder.
- Every form that edits an account sends `version`. A stale `version` gets `409` "account changed, reload".
- Validation errors use Jenkins' standard `FormValidation` / `FormException` rendering. The saver-check failure lists every missing `(permission, folder)` pair.

## Folder: Service accounts tab

Base: `{folderUrl}service-accounts/`. It is provided by `ServiceAccountsFolderAction` through a `TransientActionFactory<AbstractItem>`, shown only for folders (research R2) to Readers.

| Method & path | Access | Purpose |
|---|---|---|
| `GET ./` | Reader | Lists the folder's accounts (name, state, last used, token counts) and an **External access** panel: accounts from other folders that hold grants on this folder or a parent, with their permissions (FR-014). |
| `GET ./new` | Owner | Create form: name, scope editor with the owning folder preset, *Add folder* picker. |
| `POST ./create` | Owner | Creates an account (FR-001, FR-004, FR-010). Redirects to the account page. |
| `GET ./folderPicker?q=` | Owner | JSON list of folders the current user can see (`Item.READ`), excluding the current scope (FR-011). |
| `POST ./removeExternalGrant` (`account`, `grant`) | Owner of **this** folder | Removes another account's grant on this folder, and its *Limit to* references. Logged (FR-014, FR-050). |
| `GET ./account/{name}/` | Reader | Account page with sections for Scope, Trust rules, Static tokens (metadata), Active tokens, Exchange history, Rule tester, Change history. |
| `POST ./account/{name}/configSubmit` | Owner | Saves the scope (FR-005, FR-006, FR-010, FR-029 subset re-check). |
| `POST ./account/{name}/disable`, `/enable`, `/doDelete` | Owner | FR-007, FR-008. |
| `POST ./account/{name}/tokens/generate` (`name`, `expiryDays` 1–90) | Owner | Returns JSON `{uuid, name, value, expiresOn}`. The value is shown once with a copy button (FR-016). |
| `POST ./account/{name}/tokens/revoke` (`uuid`) | Owner | FR-017. |
| `POST ./account/{name}/revokeActiveTokens` | Owner | FR-037. |
| `POST ./account/{name}/rules/add`, `rules/{ruleId}/configSubmit`, `rules/{ruleId}/delete`, `rules/reorder` | Owner | FR-025–FR-030. Shows a warning when the lifetime is above the controller maximum. |
| `GET ./account/{name}/rules/checkRepository?value=&providers=` | Owner | `FormValidation`: format hint per selected provider (FR-027), and refuses repositories that are all wildcards. |
| `GET ./account/{name}/history/` | Reader | The last 200 entries (FR-040). There is no token or signature anywhere. |
| `POST ./account/{name}/history/{entryId}/retest` | Reader | Re-evaluates the stored claims against the current rules (FR-042). |
| `POST ./account/{name}/testRule` (`id_token`) | Reader | Full verification and evaluation. Returns normalized claims plus the matching rule or per-rule reasons. Issues no token, records nothing, and doesn't store the input (FR-043). |
| `GET ./account/{name}/api/json` | Reader | Exported metadata (scope, rules, token metadata, active-token metadata). It **never** includes token values or hashes. |

## Manage Jenkins

| Method & path | Access | Purpose |
|---|---|---|
| `GET /manage/serviceAccounts/` | Administer | Global list of every account: folder, id, state, last use, links (FR-046). |
| `GET /manage/serviceAccounts/import` | Administer | Import form: pick an existing user and a target folder (FR-047). |
| `POST /manage/serviceAccounts/proposeImport` (`user`, `folder`) | Administer | Returns a proposed scope: the offered item permissions the user holds in that folder (via `folder.getACL().hasPermission2(User.impersonate2(), p)`), and a notice listing dropped global permissions. |
| `POST /manage/serviceAccounts/importSubmit` | Administer | Creates the account. Runs the saver check (FR-010) and leaves the source user unchanged. |
| `GET /manage/serviceAccounts/api/json` | Administer | Accounts and metrics ([token-formats.md §6](token-formats.md)). |
| `GET /manage/configureSecurity` → section **Workload identity providers** | Administer | List of providers (display name, issuer, type, key status, last refresh error), *Add GitHub Actions* / *Add GitLab.com* preset buttons, *Add custom provider*, and the maximum token lifetime (15 min–24 h) (FR-020, FR-024). |
| `POST /descriptorByName/jenkins.security.serviceaccounts.oidc.WorkloadIdentityProvider/testConnection` | Administer | Fetches discovery and JWKS through the proxy and reports the result (FR-021). |

An administrative monitor, `WorkloadIdentityKeyRefreshMonitor`, is shown when any provider's last refresh failed (US9-3).

## Build pages

The **Started by** text on a build whose cause is `ServiceAccountCause`:
- Static: "Started by service account `team-payments/deployer` (static token `cron`)"
- Exchanged: "Started by service account `team-payments/deployer` via GitHub Actions — repository `brightline/payments-api`, branch `main`, workflow `.github/workflows/deploy.yml`, run `123456:1`"

The account id links to `{folderUrl}service-accounts/account/{name}/` while the account exists, and is plain text otherwise (US5-6, FR-039).

## People and users

- `/people` and `/asynchPeople` show service-account user records with a "Service account" badge.
- `/user/{id}/` for a service account redirects to the account page.
- The user configuration page offers no password, API token, or other configurable properties for a service-account user record.
