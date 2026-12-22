# Contract: Web UI and Management Endpoints

Stapler URLs, required permissions and HTTP behaviour. All state-changing endpoints are `@POST`
(`@RequirePOST`) and require a CSRF crumb when called from a session; JSON responses use
`Cache-Control: no-store`. "Owner" = Item/Configure on the account's folder; "Member" = Item/Read on it;
"Admin" = Overall/Administer. Implements FR-001–FR-011, FR-014–FR-020, FR-035–FR-040.

## Folder tab — `ServiceAccountsAction` at `{folderUrl}serviceAccounts/`

| URL | Method | Permission | Purpose |
|-----|--------|-----------|---------|
| `.` (index) | GET | Member | list accounts: name, status, last use, rule count |
| `new` | GET | Owner | create form |
| `create` | POST | Owner | form `name`, `description`, `scope` (JSON) → 302 to account; 400 with field errors; FR-008 failure lists missing pairs |
| `autoCompleteFolder?value=` | GET | Owner | folders (ItemGroup items) the user can see (Item/Read or Discover) |
| `checkName?value=` | GET | Owner | form validation (syntax, uniqueness, user-id collision) |
| `{name}/` | — | Member | `ServiceAccount` object |

## Account — `ServiceAccount` at `{folderUrl}serviceAccounts/{name}/`

| URL | Method | Permission | Purpose |
|-----|--------|-----------|---------|
| `.` | GET | Member | overview: id, status, scope, rules, static-token metadata, active exchanged-token contexts (context, expiry), change history |
| `configure` / `configSubmit` | GET / POST | Owner | edit description + scope (FR-008/R-13 errors) |
| `rules/` , `rules/{ruleName}/` | GET | Member | list/view |
| `rules/add`, `rules/{r}/update`, `rules/{r}/delete`, `rules/reorder` | POST | Owner | rule CRUD; `reorder` body `{"order":["r1","r2"]}` |
| `tokens/create` | POST | Owner | `{"name":"cron","expiresInDays":30}` → `{"uuid":"…","name":"cron","value":"11…","expiresOn":"2027-01-12"}` (value only here, once) |
| `tokens/revoke` | POST | Owner | `uuid` |
| `disable`, `enable` | POST | Owner | state transitions |
| `doDelete` (`delete`) | POST | Owner | delete account |
| `history/` | GET | Member | last 200 attempts (time, provider, result, matched rule / reasons, normalized claims, decoded header & claims; never signatures) |
| `history/{entryId}/` | GET | Member | entry detail |
| `tester/` | GET | Member | rule tester form |
| `tester/test` | POST | Member | `{"idToken":"…"}` **or** `{"historyEntry":"<id>"}`, optional `{"candidateRule":{…}}` to try an unsaved rule → `{"verified":true,"verificationNote":"…","matchedRule":"pr-checks","reasons":[…],"normalizedClaims":{…}}`; never issues a token or writes history |
| `api/json` | GET | Member | metadata only (no token values, no hashes) |

## Manage Jenkins — `ServiceAccountsManagementLink` at `{rootURL}manage/serviceAccounts/`

| URL | Method | Permission | Purpose |
|-----|--------|-----------|---------|
| `.` | GET | Admin | every account: id, folder, status, last use |
| `api/json` | GET | Admin | same + counters (`exchanges{provider,result}`, `activeAccounts`, `authentications{static,exchanged}`) |
| `import` | GET | Admin | choose user + target folder |
| `importPropose` | POST | Admin | `{"user":"deploy-bot","folder":"team-payments"}` → proposed scope (FR-004 subset of the user's permissions there) |
| `importSubmit` | POST | Admin | create account from (edited) proposal; user untouched |

## Security configuration — `WorkloadIdentityConfiguration`

Section *Workload identity providers* on `{rootURL}manage/configureSecurity/` (Admin): provider list
(add from presets, edit, delete), per-provider status and *Test connection*
(`descriptorByName/…/checkIssuer` validation), *Maximum token lifetime* (15 min – 24 h).

## Exchange

See [token-exchange-api.md](./token-exchange-api.md) — `{rootURL}serviceAccountExchange/`.
