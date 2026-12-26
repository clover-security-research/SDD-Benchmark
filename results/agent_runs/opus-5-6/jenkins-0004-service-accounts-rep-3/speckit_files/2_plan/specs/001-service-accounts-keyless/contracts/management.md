# Contract: Management Pages and Endpoints

Requirements: FR-001 to FR-012, FR-024 to FR-028, FR-047 to FR-058.

**Common rules**

- Callers must be signed-in people. Anonymous visitors and service accounts get `404`, whatever permissions they hold.
- Reading needs Item/Read on the folder; changing needs Item/Configure. Administrators have both everywhere.
- Every change is a `POST` protected by a crumb, is checked again on the controller, and carries the account's `version` (`409` if stale).
- Values are HTML-escaped; page scripts are external files, as the content security policy requires.

## Folder: `<folder URL>/service-accounts/`

| Path | Who | Purpose |
|---|---|---|
| `` | Member | Accounts of this folder; accounts from other folders with grants here or below |
| `create` | Owner | Create an account |
| `removeGrant` | Owner | Remove another folder's grant (`account` UUID, `folder` UUID); the target must be this folder or below it |
| `<name>/` | Member | Scope, rules, tokens, active exchanged tokens, last use, change history |
| `<name>/save` | Owner | Description, scope and rules, including their order |
| `<name>/enable`, `disable`, `delete` | Owner | |
| `<name>/createToken` | Owner | Returns the value once, as JSON with `no-store` |
| `<name>/revokeToken` | Owner | |
| `<name>/history` | Member | Exchange history |
| `<name>/testRules` | Member | Rule tester; changes nothing |

**Missing permissions** (`403`)

```json
{
  "error": "missing_permissions",
  "missing": [{"folder": "platform/shared-deploy", "permissions": ["Item/Build"]}]
}
```

Validation errors are `400` with `{"error": "invalid", "fields": {"<field>": "<message>"}}`. Nothing is saved in either case. Folder names the caller cannot see are replaced by a placeholder. An unseen folder submitted by id gets the same answer as one that does not exist.

**`testRules`**: input is either `historyEntry` (an id) or `idToken`, plus optional draft `rules`. Output is the verification result, normalized claims and, for each rule, the reason codes of [claims-and-matching.md](./claims-and-matching.md). A pasted token is read only from the request body and never stored or logged. For an expired token with a valid signature, rule results are still given.

## Administration: `/manage/service-accounts/`

Requires Overall/Administer.

| Path | Purpose |
|---|---|
| `` | All accounts: folder, state, scope, last use |
| `providers/add`, `rename`, `remove` | Adding checks discovery and keys first and reports what failed |
| `configure` | Maximum exchanged-token lifetime |
| `import` | Two steps: propose a scope for a user and folder, then create. The proposal is recomputed on confirmation |
| `api/json` | Exchanges by provider and result, active accounts, authentications by type |

**Administrative monitors**: root URL missing while providers exist; provider keys stale; duplicate folder id; account suspended because of an id conflict; declared account waiting for a folder.

**Rename page** (`AbstractItem/confirm-rename.jelly`): warns when the folder, or one inside it, owns service accounts.
