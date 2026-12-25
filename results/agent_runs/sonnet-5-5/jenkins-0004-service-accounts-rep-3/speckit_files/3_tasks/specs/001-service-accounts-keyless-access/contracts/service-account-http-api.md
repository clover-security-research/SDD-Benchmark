# Contract: Management UI/HTTP Endpoints

All state-changing endpoints are `@POST` with crumb, under the folder URL `…/job/<folder>/service-accounts/`.

| Endpoint | Permission | Purpose |
|---|---|---|
| `GET /` , `GET /account/<name>/` | Item/Read | Tab, account page, scope, rules, history |
| `POST /create`, `/account/<n>/configure`, `/disable`, `/enable`, `/delete` | Item/Configure on folder (+ FR-006 check on every scope folder) | Lifecycle |
| `POST /account/<n>/rules/save|reorder|delete` | Item/Configure | Trust rules |
| `POST /account/<n>/tokens/create|revoke` | Item/Configure | Static tokens (value returned once) |
| `GET /account/<n>/exchangedTokens`, `POST …/revoke` | Read / Configure | Active exchanged tokens (metadata only) |
| `GET /account/<n>/history`, `POST …/history/<i>/retest` | Item/Read (raw token only to Configure, unexpired) | Exchange history |
| `POST /account/<n>/ruleTester/test` | Item/Read | Verify pasted token, no issuance |
| `POST /import` | Item/Configure on folder | Import from user |

Global (`/manage/serviceAccounts/`, Overall/Administer): provider CRUD with presets, max lifetime, list of all accounts, enable/disable/delete everywhere.

Failure contract for save: HTTP 400/403 with a list of missing permissions per folder.
