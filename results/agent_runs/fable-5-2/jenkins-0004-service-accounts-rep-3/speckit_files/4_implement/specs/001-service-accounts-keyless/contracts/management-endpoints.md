# Contract: Management pages and endpoints

Covers FR-001 – FR-009, FR-017 – FR-028, FR-040, FR-045 – FR-050, FR-052, FR-057. All state-changing endpoints are
`POST` with a crumb (normal Jenkins form/`fetch` submission), answer `403` to any service-account caller, and write a
change-history entry plus an `INFO` log line. `<folder>` is the folder's URL (`job/a/job/b`).

Authorization vocabulary:

- **reader** — `Item/Read` on the owning folder.
- **owner** — `Item/Configure` on the owning folder, or `Overall/Administer`.
- **holds(S)** — the acting user holds every permission of scope `S`, each in the folder its entry names (or is an
  administrator).

## Folder tab — `<folder>/service-accounts/`

| Endpoint | Method | Requires | Behaviour |
|---|---|---|---|
| `./` | GET | reader | accounts of this folder (state, scope, rules, last use) and, read-only, accounts of other folders holding a grant here (permissions, grantor). Folders the viewer cannot see are shown as "a hidden folder" |
| `./create` | POST | owner + holds(new scope) | body: `name`, `grants[]`; `400` on invalid/duplicate name or id collision with a user; `403` listing each lacking `(permission, folder)` |
| `./account/<name>/` | GET | reader | account page: scope with grant status ("in effect" / "not in effect — re-save by an owner who holds it"), rules, static tokens (metadata only), live exchanged tokens (metadata only), exchange history, change history, rule tester |
| `./account/<name>/configure` | POST | owner; adding/widening a grant needs holds(resulting grant) | scope edit (rules in research R-10) |
| `./account/<name>/disable` | POST | owner | disables; deletes exchanged-token records |
| `./account/<name>/enable` | POST | owner + holds(scope) | |
| `./account/<name>/delete` | POST | owner | |
| `./account/<name>/tokens/create` | POST | owner + holds(scope) | body: `name`, `expiresInDays` (1 – 90, default 30). Response is the **only** place the value appears: `{"name":…, "value":"jsa_s_…", "expiresAt":…}` with `Cache-Control: no-store` |
| `./account/<name>/tokens/<uid>/revoke` | POST | owner | |
| `./account/<name>/exchanged/<tokenId>/revoke`, `./exchanged/revokeAll` | POST | owner | |
| `./account/<name>/rules/create`, `./rules/<uid>/configure` | POST | owner + holds(rule's *Limit to*, else scope) | validation per data-model `TrustRule`; `400` with field errors |
| `./account/<name>/rules/<uid>/delete` | POST | owner | |
| `./account/<name>/rules/reorder` | POST | owner + holds(scope) | body: ordered rule uids |
| `./account/<name>/history/<uid>/` | GET | reader | one exchange-history entry: normalized claims, received claims, per-rule reasons, fingerprint |
| `./account/<name>/test` | POST | reader | Rule tester. Body: `historyEntry=<uid>` **or** `idToken=<JWS>`. Verifies a pasted token exactly as the exchange does, evaluates the *current* rules, returns per-rule outcome. Issues nothing, stores nothing, does not write history |
| `./folders` | GET | owner | picker data: folders the viewer can read |

Users without `Item/Read` on the folder receive the folder's own not-found response for every URL above.

Form-validation helpers (`checkName`, `checkRepository`, `checkLifetime`, …) are `POST`, require owner, and return
only validation text.

## Manage Jenkins » Service Accounts — `manage/service-accounts/`

Requires `Overall/Administer`.

| Endpoint | Method | Behaviour |
|---|---|---|
| `./` | GET | every account: folder, state, scope summary, last use; links to the folder pages |
| `./import` | GET/POST | Import from user: pick user and folder → proposed scope (the FR-005 permissions that user holds on the folder) → editable → creates the account. No token is copied; the user is not modified; the result page states that the old user is still active |
| `./api/json` | GET | counters: exchanges by provider and result, active accounts, authentications by token kind |

## Manage Jenkins » Security » Workload identity providers — `manage/workload-identity-providers/`

Requires `Overall/Administer`.

| Endpoint | Method | Behaviour |
|---|---|---|
| `./` | GET | providers (name, issuer, type, last refresh time and result), presets not yet added, controller maximum lifetime, a warning when no root URL is configured |
| `./addPreset` | POST | `preset=github-actions` \| `gitlab-com` |
| `./add`, `./provider/<uid>/configure` | POST | `displayName`, `issuer`, `type`; fetches metadata and keys; refuses with the reason when unreachable, issuer mismatch, non-`https`, or duplicate issuer |
| `./provider/<uid>/refresh` | POST | refresh keys now |
| `./provider/<uid>/delete` | POST | removes the provider from all rules (recorded in each affected account's change history) |
| `./configure` | POST | `maxExchangedTokenLifetimeMinutes` 15 – 1440 |

## Never returned by any endpoint in this document

Static token values (after creation), static-token hashes, exchanged token values, ID tokens or their signatures.
