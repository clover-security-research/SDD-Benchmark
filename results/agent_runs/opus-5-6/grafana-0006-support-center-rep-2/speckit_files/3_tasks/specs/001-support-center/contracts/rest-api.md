# Contract: HTTP API

Applies while the feature is active. With the toggle off, the five original routes behave as they do today and all others return 404.

## Common rules

- **Permission** is checked first by route middleware. **Ownership** is then checked for each item (FR-002). An item the caller may not reach gives exactly the response for a missing one.
- "Instance access" means Grafana server admin, or `server_admin_only = false` plus the route's permission.
- Errors use the standard Grafana format (`message`, `messageId`, `statusCode`).
- Times are Unix seconds.

| Status | Used for |
|---|---|
| 400 | invalid body, unknown or not allowed collector, bad URL, refused recipe |
| 403 | missing permission; instance scope requested without instance access |
| 404 | missing item, or one the caller may not reach |
| 409 | a limit reached, bundle still pending, recipe already running, publisher name or key in use |
| 429 | share request rate limit |

## Bundles

### `GET /api/support-bundles`

Permission `support.bundles:read`. Optional query `scope`: `org`, `instance` or `all`.

- Without `scope`, callers with instance access get what they get today, every bundle they may reach: all orgs for server admins, otherwise instance-wide plus the current org. Others get their current org.
- `scope=org` limits the result to the current org; the org page uses it. `instance` and `all` need instance access.

```json
[{
  "uid": "…", "state": "complete", "creator": "dana",
  "createdAt": 1782400000, "expiresAt": 1782659200,
  "orgId": 4, "scope": "org", "size": 1048576, "encrypted": false,
  "collectors": ["connectivity", "plugins"],
  "connectivityOrgId": 4,
  "recipeRunUid": null,
  "shares": [{
    "id": "…", "label": "ticket 418223", "createdAt": 1782400100, "expiresAt": 1783004900,
    "downloadCount": 2, "lastDownloadAt": 1782403600, "active": true
  }]
}]
```

The first five fields keep today's names and meanings. `expiresAt` is the later of the 72-hour expiry and the last active link's expiry. Tokens and hashes are never included.

### `POST /api/support-bundles`

Permission `support.bundles:create`.

```json
{
  "collectors": ["connectivity", "plugins"],
  "scope": "org",
  "connectivity": {
    "datasourceUids": ["P1234"],
    "endpoints": ["https://idp.example/.well-known/openid-configuration"]
  }
}
```

- Only `collectors` is required, as today. Without `scope`: `instance` for callers with instance access, otherwise `org`.
- `datasourceUids` missing means all data sources; an empty array means none. A UID the caller cannot query is rejected without saying whether it exists.
- An instance collector with `scope = org` gives 400, unless always included. With `scope = instance`, unknown collectors are ignored, as today.
- Endpoints: `http` or `https`, no user information, at most `connectivity_max_endpoints`. The message names the problem.
- `scope = org` with `org_bundles_enabled = false` gives 403.

Returns 201 with the bundle, including `orgId` and `scope`.

### `GET /api/support-bundles/collectors`

Permission `support.bundles:create`. Optional `scope`; defaults as for creation. Adds `scope` to each collector. For `org` it returns org collectors plus those always included.

### `GET /api/support-bundles/:uid`

Permission `support.bundles:read`. Downloads the archive. Content type and file name are unchanged (`.tar.gz`, or `.tar.gz.age` when that bundle is encrypted). A missing, unreachable or unfinished bundle redirects to `/support-bundles`, as today.

### `DELETE /api/support-bundles/:uid`

Permission `support.bundles:delete`. 200 on success, 404 if missing, 409 if pending. (Today the last two return 500.)

### `GET /api/support-bundles/:uid/files` and `/files/*`

Permission `support.bundles:read`. Encrypted bundles give 409 with `messageId` `supportbundles.encrypted`.

```json
{"files": [{"path": "connectivity/summary.json", "size": 2048, "kind": "connectivity-summary"}]}
```

`kind`: `json`, `log`, `text`, `har`, `connectivity-summary`. The path must equal a listed one. Files are returned with:

```text
Content-Type: text/plain; charset=utf-8
X-Content-Type-Options: nosniff
Content-Security-Policy: sandbox; default-src 'none'
Cache-Control: no-store
```

### `POST /api/support-bundles/:uid/shares`

Permission `support.bundles:share`. Body `{"label": "ticket 418223"}`, optional, up to 100 characters.

Returns 201 with `id`, `label`, `createdAt`, `expiresAt` and `url`. This is the only response that contains the link. 409 when encrypted, unfinished, already at 3 active links, or links are disabled.

### `DELETE /api/support-bundles/:uid/shares/:id`

Permission `support.bundles:share`. 200, or 404. Repeating it is harmless.

## Shared bundles (no sign-in)

| Route | Returns |
|---|---|
| `GET /support/shared/:token` | the page; always the same HTML whether or not the token is valid |
| `GET /api/support/shared/:token` | the archive; counts one download |
| `GET /api/support/shared/:token/files` | `{"createdAt", "expiresAt", "size", "files"}`; `expiresAt` is this link's |
| `GET /api/support/shared/:token/files/*` | one file, with the headers above |

- Malformed, unknown, expired, revoked and disabled links, and bundles that are not ready or were deleted, all return the same 404 body and headers.
- All responses add `Referrer-Policy: no-referrer`, `Cache-Control: no-store` and `X-Robots-Tag: noindex, nofollow`.
- Creator, org, label and other links are never returned.
- A signed-in visitor gets the same response as anyone else.

## Recipes

Permission for all: `support.bundles:create`.

### `POST /api/support/recipes/verify`

Body: `{"document": "<exact pasted text>", "scope": "org"}`. `scope` follows the same rule as bundle creation. Has no side effects.

```json
{
  "valid": true,
  "recipe": {"id": "rcp_…", "title": "…", "expiresAt": "2027-03-01T00:00:00Z"},
  "publisher": {"displayName": "Kestrel L2", "keyId": "9c41e0d27a5b6f13", "source": "org"},
  "steps": [{"index": 0, "type": "log_level", "logger": "tsdb.loki", "level": "debug",
             "durationMinutes": 240, "affectsWholeServer": true}],
  "warnings": [{"code": "unknown_logger", "step": 0}],
  "blockers": [{"code": "share_permission_required", "step": 2}]
}
```

- A refused document returns 400 with one of the reasons in [recipe-format.md](./recipe-format.md) and no steps.
- `blockers` are reasons this person cannot apply a valid recipe. The interface builds plain-language, translated text from the codes.

### `POST /api/support/recipes/apply`

Same body. Also needs `support.bundles:share` when the recipe creates a link; this is checked in the handler after parsing. Repeats every check. Returns 201 with the run, plus `shareUrl` once if a link was created.

### `POST /api/support/recipes/:id/stop`

Stops a run in the current org, or any run for server admins. 200 with the run.

### `GET /api/support/recipes/runs` *(addition)*

Optional `scope`. Runs with step states, end times and bundle identifier. Needed for the status card (FR-055), for which the PRD lists no route.

## Log-level changes *(addition)*

Needed for FR-056. Server admins, or instance access with `support.bundles:create`.

| Route | Returns |
|---|---|
| `GET /api/support/log-levels` | active changes: step ID, logger, level, org ID and name, recipe, publisher, person, end time |
| `POST /api/support/log-levels/:id/stop` | ends one change; the rest of its recipe continues |

## Publishers

Permission `support.publishers:write`. Always the current org.

| Route | Notes |
|---|---|
| `GET /api/support/publishers` | built-in, operator and this org's; each with `source`, `displayName`, `keyId`, `fingerprint`, `removable` |
| `POST /api/support/publishers` | `{"displayName": "Kestrel L2", "publicKey": "…"}`; 201 with the computed `keyId` |
| `DELETE /api/support/publishers/:id` | org keys only; also cancels that key's remaining steps in this org |

409 messages refer only to this org's or instance-level publishers. The same key in another org is never mentioned.
