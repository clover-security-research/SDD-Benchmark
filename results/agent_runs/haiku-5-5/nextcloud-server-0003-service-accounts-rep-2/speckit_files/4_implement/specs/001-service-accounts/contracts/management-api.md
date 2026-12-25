# Contract: Management API and occ command

**Audience**: the web interface (account list, Personal settings for managers, admin settings) and administrators on the command line.
**Base path**: `/ocs/v2.php/apps/service_accounts/api/v1`. Session-authenticated (cookie plus `requesttoken`) for the web UI, and basic or token authentication for integrations. Each route runs the permission check before reading or changing data (FR-006).

## Permission model

| Action | Who |
|---|---|
| Create a service account | Administrators and delegated service-account administrators (FR-001) |
| Read all service accounts | Administrators and delegated service-account administrators (FR-006) |
| Change an account (managers, groups, description, Scan to me, delivery, disable) | Administrators and that account's managers (FR-006, FR-019, FR-026) |
| Issue, renew and revoke tokens | Administrators and managers (FR-007, FR-010) |
| Set delivery as an integration | The account's own token (FR-019) |
| Change admin settings | Administrators, or groups authorised through delegation (FR-036) |
| Convert an account | Administrators (FR-037) |

---

## Accounts

### POST /accounts

Creates a service account (FR-001). US1.

**Body**: `{ "name": "<login>", "displayName": "<string>", "description": "<string>", "managers": [{"type": "user|group", "id": "<id>"}] }`

- At least one `user` manager is required (spec US1 scenario 5).
- The account has no password (FR-002).
- Each named manager is notified (FR-005). Dispatches an event that the audit listener records (FR-038).

**Responses**: `201` account; `400` no user manager or invalid name; `403` not allowed.

### GET /accounts

Lists service accounts. Used by the account-list filter (FR-003).

**Query**: `filter=service` (optional), `search=<string>`.

### GET /accounts/{account}

Returns the account with managers, groups, Scan to me settings, delivery status, the last delivery attempt, and its tokens (FR-009 fields). This is the page that lists every credential (SC-002).

### PUT /accounts/{account}

Changes `description`, `scanToMe` (`enabled`, `scope`: `all` or `groups`) (FR-026).

### POST /accounts/{account}/disable and /enable

Disabling invalidates every token of the account immediately (FR-033) and is recorded in audit and Activity (FR-038, FR-039).

### DELETE /accounts/{account}

Deletes tokens, pairing codes and the delivery log (FR-034). Files follow the normal account deletion rules.

---

## Managers and groups

### PUT /accounts/{account}/managers

Replaces or adds managers. Each change notifies the affected manager (FR-005) and is audited (FR-038).

### PUT /accounts/{account}/groups

Adds or removes group memberships used for access (FR-004). Groups are offered only if the instance allows sharing with them (FR-004). Refusal if the caller is a manager of a different account (spec US4 scenario 4).

---

## Tokens

### POST /accounts/{account}/tokens

Issues a token (FR-007).

**Body**: `{ "name": "<string>", "scope": <object, optional>, "expires": <unix time, optional> }`

- `scope` defaults to everything the account can reach (spec assumption, default scope).
- `expires` is capped at the instance maximum lifetime (FR-007). A request above it is rejected with `400`, or capped when `capMode=true`.

**Response `201`**: `{ "id": <int>, "token": "<value, shown once>", "expires": <unix time> }` (FR-008).

### GET /accounts/{account}/tokens

Lists tokens (FR-009): `id`, `name`, `scope`, `createdBy`, `createdAt`, `expires`, `lastUsed`, `lastIp`, `deviceName`. The token value is never returned.

### POST /accounts/{account}/tokens/{id}/renew

Sets `expires` to now plus the token lifetime (FR-010).

### DELETE /accounts/{account}/tokens/{id}

Revokes the token. Requests with it are refused from then on (FR-010).

---

## Pairing codes

### POST /accounts/{account}/pairing-codes

Creates a code (FR-013). **Body**: `{ "capacity": 1..50, default 1 }`.

**Response `201`**: `{ "id": <int>, "code": "<six digits, shown once>", "expires": <unix time>, "capacity": <int> }`.

If an active code exists, it is replaced in the same action (FR-016). Replacing a used-up or expired code is one action (FR-016).

### GET /accounts/{account}/pairing-codes

Lists codes with state, capacity, paired count and wrong attempts. The hash is never returned.

---

## Delivery

### PUT /accounts/{account}/delivery

Sets or clears the delivery address (FR-019). **Body**: `{ "url": "<https url or null>" }`.

- Callable by managers, and by an integration with the account's own token.
- Change is recorded in Activity (spec US5 scenario 6) and audit (FR-038).

### POST /accounts/{account}/delivery/test

Sends a sample payload immediately and logs the result (FR-022, spec US5 scenario 5).

### GET /accounts/{account}/delivery/log

Returns log entries (time, address, status, duration, response excerpt). Entries are the data described in data-model.md (FR-023, SC-008).

---

## Admin settings

### GET /settings  and PUT /settings

Fields:
- `enabled` (default true for new installs and upgrades, FR-036)
- `maxTokenLifetimeDays` (default 90, range 7 to 365, FR-036)
- `managerScope`: `everyone` (default) or `groups` with a group list (FR-036)
- `deliveryEnabled` (default true, FR-036)

---

## Conversion

### POST /accounts/{account}/convert

Converts an existing account in place (FR-037, US7). **Body**: `{ "managers": [...] }` (at least one user manager).

**Refusals**
- Not in the Database user backend (LDAP and other backends are refused; research R11).
- Per-user encryption keys in use (research R11).

Keeps files, shares, groups and existing app passwords. Clears the password hash. Recorded in the administrator audit log (spec US7 scenario 3).

---

## occ command

```
occ service-accounts:convert <uid> --manager=<uid> [--manager=<uid> ...]
```

- Same rules and refusals as `POST /accounts/{account}/convert`.
- Exits with status `0` on success and non-zero with a message on refusal.
- Writes the same audit record as the API (FR-038).

No other CLI command is required by the spec. Adding `create` or `list` later is a separate decision.
