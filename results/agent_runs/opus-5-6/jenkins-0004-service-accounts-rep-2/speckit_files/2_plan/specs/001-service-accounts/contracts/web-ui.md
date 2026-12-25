# Contract: Pages and Web Methods

Implements FR-005 to FR-016, FR-019, FR-022 to FR-028 and FR-052 to FR-060. State-changing methods are `@POST` and require a crumb as usual. Rights are enforced in `ServiceAccountManager`, not in the page.

## Folder: `<folder URL>/service-accounts/`

| Path | Method | Purpose | Needs |
|---|---|---|---|
| `/` | GET | List: name, status, scope, last used | Item/Read |
| `/<name>/` | GET | Scope, rules, static tokens, active tokens, change history | Item/Read |
| `/<name>/history/`, `/<name>/history/<id>/` | GET | Exchange history; unverified counts | Item/Read |
| `/<name>/tester/` | GET | Rule tester | Item/Read |
| `/<name>/test` | POST | Body `idToken` **or** `historyId` | Item/Read |
| `/create` | POST | Create | Manage + hold |
| `/<name>/configSubmit` | POST | Description and scope | Manage; + hold unless only reducing |
| `/<name>/enable` | POST | Re-enable | Manage + hold |
| `/<name>/disable`, `/<name>/doDelete` | POST | | Manage |
| `/<name>/createRule`, `/<name>/updateRule`, `/<name>/reorderRules` | POST | | Manage + hold |
| `/<name>/deleteRule` | POST | | Manage |
| `/<name>/createToken` | POST | Returns the value once, with `no-store` | Manage + hold |
| `/<name>/revokeToken` | POST | | Manage |
| `/folderCandidates` | GET | Folders for the *Add folder* picker visible to the user | Manage |

- **Manage**: Item/Configure on the owning folder, or Overall/Administer; never a service account.
- **Hold**: the person has every permission that would result, on each folder concerned and the folders below it (research R16). A failure is a 403 that saves nothing and lists `folder – permission` pairs.
- Invalid input is a 400 with field messages. Without Item/Read the folder itself is 404.

### Display rules

- A folder the viewer cannot read is shown as "Hidden folder", in every list, error, change record and history entry. The form refers to it by reference, so it can be kept or removed; an unknown reference is rejected like a missing folder.
- *Disable* is one click, with no confirmation.
- When several providers are selected, the rule editor shows the repository as written on each and advises confirming that the same organisation controls it.
- The page warns that renaming or moving the folder changes the account id.
- Claims are escaped text, never links or markup.
- The tester shows signature result, normalized claims and each rule's result, marks expired tokens, and stores nothing. The token is accepted only in the POST body.
- `/api/json` on the account exposes the same information as the page to the same people.

## Administration (Overall/Administer)

| Path | Purpose |
|---|---|
| `/manage/workload-identity-providers/` | Providers (add from GitHub Actions or GitLab.com preset, or a custom issuer), maximum lifetime, last key refresh and error. Saving fetches keys; a failure is shown and nothing is saved |
| `/manage/service-accounts/` | All accounts with folder, status, scope, last use; quarantined and flagged accounts; counters (also at `/api/json`) |
| `/manage/service-accounts/import` | Choose user and folder → review proposed scope → save. The proposal evaluates the user's permissions on that folder, limited to FR-005. The user is not changed, and the page reminds that its tokens still work. If the realm cannot resolve the user, the proposal is empty with an explanation |

Both links are in the *Security* section of *Manage Jenkins*. Removing a provider names the number of rules that use it.

## Counters

`exchanges` by provider and result; `activeServiceAccounts`; `authentications` by `static` and `exchanged`. Since startup. Unregistered issuers are counted together, so callers cannot create new series.
