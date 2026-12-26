# Contract: HTTP API

Applies when `supportCenter` is on. With it off, only today's `/api/support-bundles` behaviour exists and every other address here returns 404.

**Common rules**
- "Owner check" is the rule in [research.md](../research.md) R3 and applies to every address with an identifier. A refused or missing item always gives `404 {"message": "Not found"}`.
- Lacking the action altogether gives the usual 403 before any lookup.
- `scope` is `org` (the caller's current org) or `instance`. It is authorized, never trusted.
- Errors: `400` invalid input, `403` scope or collector not allowed, `409` conflicting state, `429` rate limit.

## Bundles

| Method and path | Action | Notes |
|---|---|---|
| `GET /api/support-bundles?scope=` | `support.bundles:read` | `org`: current org only. `instance`: all bundles the caller may access. Omitted: `instance` if entitled, otherwise `org` |
| `POST /api/support-bundles` | `support.bundles:create` | See below. `201` |
| `GET /api/support-bundles/collectors?scope=` | `support.bundles:create` | `org` returns `org` collectors and the always-included ones |
| `GET /api/support-bundles/:uid` | `support.bundles:read` | Archive download, address unchanged |
| `DELETE /api/support-bundles/:uid` | `support.bundles:delete` | `409` while pending |
| `GET /api/support-bundles/:uid/files` | `support.bundles:read` | File index. `409` if encrypted, not complete or created before the feature |
| `GET /api/support-bundles/:uid/files/*` | `support.bundles:read` | One file, inert headers (below) |

For compatibility the download address keeps redirecting to the bundle list, instead of returning 404, for missing, inaccessible and unfinished bundles alike.

### Create request

```json
{
  "scope": "org",
  "collectors": ["plugins", "folder-stats", "connectivity"],
  "connectivity": {
    "datasourceUids": ["abc123"],
    "endpoints": ["https://idp.example.com/.well-known/openid-configuration"]
  }
}
```

- Only `collectors` is required, as today.
- `scope` omitted: instance-wide for entitled callers, otherwise org-scoped. The UI always sends it.
- `datasourceUids` omitted: all data sources the user may query. An unknown or inaccessible UID gives `400` without saying which case applies.
- An `instance` collector in an org request, other than the always-included ones, gives `403`. Unknown collectors give `400`.
- A fourth pending bundle in an org gives `409`.

### Bundle object

```json
{
  "uid": "…", "state": "complete", "creator": "dana",
  "createdAt": 1798250000, "expiresAt": 1798509200,
  "orgId": 7, "scope": "org", "size": 184220,
  "encrypted": false, "viewable": true, "recipeRunUid": null,
  "shares": [
    { "uid": "…", "label": "Ticket 4211", "createdAt": 1798250100, "expiresAt": 1798854900,
      "downloadCount": 2, "lastDownloadAt": 1798260000, "active": true }
  ]
}
```

`expiresAt` is the effective expiry. Archive content is never part of this object.

## Share links (signed in)

| Method and path | Action | Notes |
|---|---|---|
| `POST /api/support-bundles/:uid/shares` | `support.bundles:share` | Body `{"label": "…"}`. `201 {"uid", "url", "expiresAt"}`; `url` is returned only here |
| `DELETE /api/support-bundles/:uid/shares/:shareUid` | `support.bundles:share` | Revokes. Idempotent. The link must belong to that bundle |

`409` for the fourth active link and for unfinished, encrypted or pre-feature bundles. `403` when sharing is disabled.

## Share links (anonymous)

| Method and path | Response |
|---|---|
| `GET /support/shared/<token>` | The page. Same HTML for every token |
| `GET /api/support/shared/<token>` | `{"createdAt", "size", "files": [{path, size, kind}]}` |
| `GET /api/support/shared/<token>/files/*` | One file, inert headers |
| `GET /api/support/shared/<token>/download` | Archive; counts as a download |

- No session is needed and an existing one is ignored.
- Unknown, malformed, expired, revoked and disabled links: identical `404 {"message": "This link is not valid"}`.
- No org, creator, label or link expiry is returned.
- All responses: `Cache-Control: no-store`, `Referrer-Policy: no-referrer`, `X-Robots-Tag: noindex, nofollow, noarchive`.

**Inert headers** on every file response, signed in or not: `Content-Type: text/plain; charset=utf-8`, `X-Content-Type-Options: nosniff`, `Content-Security-Policy: default-src 'none'; sandbox`. File paths are matched against the stored index, never against a file system.

## Recipes

| Method and path | Action | Notes |
|---|---|---|
| `POST /api/support-recipes/verify` | `support.bundles:create` | Body `{"scope", "document"}`. Changes nothing |
| `POST /api/support-recipes/apply` | `support.bundles:create`, plus `support.bundles:share` if a step shares | Same body; all checks repeated. `201` with the run |
| `GET /api/support-recipes/runs?scope=` | `support.bundles:read` | |
| `GET /api/support-recipes/runs/:uid` | `support.bundles:read` | |
| `POST /api/support-recipes/runs/:uid/stop` | `support.bundles:create` | Idempotent |
| `POST /api/support-recipes/runs/:uid/reveal-link` | `support.bundles:share` | `201 {"url", "expiresAt"}` once; then `409` |

`document` is the recipe file as a **string**, so that duplicate members reach the server unchanged.

Verify response:

```json
{
  "valid": true,
  "publisher": { "name": "Grafana Labs Support", "type": "builtin", "keyId": "0123456789abcdef" },
  "title": "OAuth login loop", "expiresAt": "2027-01-10T00:00:00Z",
  "steps": [ { "type": "log_level", "logger": "oauth.generic_oauth", "level": "debug", "durationMinutes": 240 } ],
  "warnings": [ { "code": "unknown_logger", "step": 0 } ]
}
```

An unacceptable recipe gives `200` with `valid: false` and `reason` from verify, and `400` with the same reason from apply. Reasons: `malformed`, `expired`, `missing_expiry`, `invalid_signature`, `untrusted_publisher`, `unknown_step`, `limit_exceeded`, `endpoint_not_allowed`, `collector_not_allowed`, `lowers_log_level`, `missing_bundle_step`.

Run object: `uid`, `state`, `title`, `publisher`, `appliedBy`, `appliedAt`, `scope`, `levels[{logger, level, endsAt}]`, `levelsActiveOnThisReplica`, `bundle{state, dueAt, uid, error}`, `shareState`. `levelsActiveOnThisReplica` is false after a restart, so the card can say that logging already returned to normal there.

## Publishers

| Method and path | Action | Notes |
|---|---|---|
| `GET /api/support-publishers` | `support.publishers:write` | Built-in, instance and current-org publishers |
| `POST /api/support-publishers` | `support.publishers:write` | `{"name", "publicKey"}`. `409` on key or name conflict |
| `DELETE /api/support-publishers/:keyId` | `support.publishers:write` | Current org only; built-in and instance give 404 |

## Roles

| Fixed role | Actions | Granted to (`org_bundles_enabled = true`) |
|---|---|---|
| `fixed:support.bundles:reader` | `support.bundles:read` | Admin, Grafana Admin |
| `fixed:support.bundles:writer` | `support.bundles:read`, `:create`, `:delete`, `:share` | Admin, Grafana Admin |
| `fixed:support.publishers:writer` (new) | `support.publishers:write` | Admin, Grafana Admin |

With `org_bundles_enabled = false`, bundle grants follow `server_admin_only` as today, and publishers and org-scoped requests are unavailable.
