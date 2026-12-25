# Contract: Management Pages and Endpoints

Covers FR-001 – FR-012, FR-016 – FR-027, FR-045 – FR-054, FR-057. Paths are relative to the root URL.
`<folder>` is the folder's URL, e.g. `job/team-payments`.

## Access rules (apply to every row below)

| Class | Requirement |
|---|---|
| **View** | signed-in person (not anonymous, not a service-account token) with `Item/Read` on the folder |
| **Manage** | signed-in person with `Item/Configure` on the folder, or `Overall/Administer` |
| **Widen** | Manage **and** the person holds every permission involved, in each grant's folder (FR-006) |
| **Admin** | `Overall/Administer` |

- Every state-changing endpoint is `POST` with a crumb. `GET` never changes state.
- Failing the class requirement gives `403` (or `404` where the folder itself is not visible).
- A *Widen* failure gives `400` with the list of `folder → missing permissions`; a folder the person
  cannot see is reported with the same message as a folder that does not exist.
- Narrowing actions (remove permission or grant, disable, delete account, delete rule, revoke
  token, revoke all exchanged tokens) need only **Manage**.
- No response except token creation contains a token value. All claim-derived text is escaped.

## Folder: Service accounts tab

| Method & path | Class | Purpose |
|---|---|---|
| `GET <folder>/service-accounts/` | View | list: name, state, scope summary, #rules, #tokens, last use; plus accounts of other folders holding grants here |
| `GET <folder>/service-accounts/new` | Manage | creation form |
| `POST <folder>/service-accounts/create` | Widen | fields: `name`, scope JSON → redirect to the account page; `400` on duplicate name, user-id collision, invalid name |
| `POST <folder>/service-accounts/removeIncomingGrant` | Manage (of this folder) | fields: `accountUid` — removes that account's grant on this folder |
| `GET <folder>/service-accounts/folders?q=` | Manage | folder picker: only folders the person has `Item/Read` on |

## Account

Base: `<folder>/service-accounts/account/<name>/`

| Method & path | Class | Purpose |
|---|---|---|
| `GET .` | View | scope (with approver, approval time, exclusions, lapsed grants), rules in order, static tokens (name, created, expires, last use, count), active exchanged tokens (metadata), last use |
| `POST scope` | Widen if anything is added, else Manage | replace scope; exclusions recomputed for added/re-approved grants |
| `POST disable` / `POST enable` | Manage / Widen (full scope) | |
| `POST delete` | Manage | |
| `POST rules/add`, `POST rules/<ruleId>/update` | Widen (rule's effective scope) | validates providers, conditions, pin, *Limit to* ⊆ scope, lifetime range |
| `POST rules/<ruleId>/delete`, `POST rules/reorder` | Manage | |
| `GET rules/describeRepository?value=` | View | how the repository is written per registered provider (FR-027) |
| `POST tokens/create` | Widen (full scope) | fields: `name`, `expiresInDays` (1–90, default 30) → **the only response containing the value** (`Cache-Control: no-store`) |
| `POST tokens/<uuid>/revoke` | Manage | |
| `POST revokeExchangedTokens` | Manage | |
| `GET history/` | View | last 200 verified attempts + unverified list |
| `GET history/<entryId>/` | View | claims as received, normalized values, per-rule result, repository id for pinning |
| `POST history/<entryId>/test` | View | re-evaluate against current rules; issues nothing |
| `GET tester/`, `POST tester/test` | View | field `identityToken`; verified as an exchange would; validity problems reported **and** rule evaluation shown; token not retained, not logged |
| `GET changes/` | View | change history |

`POST …/test` endpoints are read-only in effect (they change no state) but use `POST` so that
identity tokens never appear in URLs.

## Administrator

| Method & path | Class | Purpose |
|---|---|---|
| `GET manage/workload-identity-providers/` | Admin | list, presets, limits, feature switch |
| `POST manage/workload-identity-providers/addPreset` | Admin | `preset` = `github-actions` \| `gitlab-com` |
| `POST manage/workload-identity-providers/add` | Admin | `displayName`, `issuer`, `type`; rejected with reason when not HTTPS, duplicate, unreachable, or metadata issuer differs |
| `POST manage/workload-identity-providers/<id>/remove` | Admin | |
| `POST manage/workload-identity-providers/<id>/refreshKeys` | Admin | |
| `POST manage/workload-identity-providers/configure` | Admin | `maxTokenLifetimeMinutes` (15–1440), `enabled` |
| `GET manage/service-accounts-admin/` | Admin | all accounts: folder, creator, created, state, last use; metrics |
| `GET manage/service-accounts-admin/api/json` | Admin | same data and counters, no secrets |
| `POST manage/service-accounts-admin/disable` / `delete` | Admin | `accountUid` |
| `GET manage/service-accounts-admin/import` | Admin | choose user + folder → proposed scope (item permissions only) |
| `POST manage/service-accounts-admin/import` | Admin | creates the account from the reviewed form; the user is untouched; page shows the token-revocation reminder |

## Validation summary

| Input | Rule |
|---|---|
| account name | `[A-Za-z0-9][A-Za-z0-9._-]{0,62}`, unique in folder, resulting id not an existing user id |
| permission | member of the catalogue (data-model.md); global permissions rejected everywhere |
| rule name | unique within the account |
| rule providers | ≥ 1, all registered |
| repository pattern | required, first `/` segment contains no wildcard |
| rule lifetime | 15 min … controller maximum |
| *Limit to* | subset of the account scope |
| static token expiry | 1 … 90 days |
| issuer URL | `https`, unique, metadata issuer equal |
