# Contract: HTTP API

Applies when `supportCenter` is on. When it is off, only the five existing bundle routes exist, unchanged, and all other routes here return 404.

Errors use Grafana's standard `errutil` body (`message`, `messageId`, `statusCode`, `traceID`). "Not found" always means *missing or not accessible to you*, with one identical body. Access rules: [research R2](../research.md#r2-access-decision).

## Bundles: `/api/support-bundles`

| Method and path | Action | Result |
|---|---|---|
| `GET /` | `support.bundles:read` | 200, array |
| `POST /` | `support.bundles:create` | 201, bundle |
| `GET /collectors` | `support.bundles:create` | 200, array |
| `GET /:uid` | `support.bundles:read` | 200, archive |
| `DELETE /:uid` | `support.bundles:delete` | 200 |
| `GET /:uid/files` | `support.bundles:read` | 200, file list |
| `GET /:uid/files/*` | `support.bundles:read` | 200, file as text |
| `POST /:uid/shares` | `support.bundles:share` | 201, share with URL |
| `DELETE /:uid/shares/:id` | `support.bundles:share` | 200 |

### List

`GET /?scope=org|instance|all`. Without `scope`: `all` for callers with instance access, otherwise `org`. `org` means the current org only. A caller without instance access asking for `instance` or `all` gets 403. Newest first.

```json
{
  "uid": "…", "state": "complete", "creator": "dana",
  "createdAt": 1766620800, "expiresAt": 1766880000,
  "scope": "org", "orgId": 3, "orgName": "Org A",
  "sizeBytes": 482113, "encrypted": false,
  "collectors": ["plugins", "connectivity"],
  "recipeRunUid": null,
  "shares": [
    { "id": 12, "label": "Ticket 4711", "createdAt": 0, "expiresAt": 0,
      "downloadCount": 2, "lastDownloadAt": 0 }
  ]
}
```

The first five fields are the existing contract. `expiresAt` is the effective expiry. `shares` holds active links only and is omitted without `support.bundles:share`. `orgId` is 0 and `orgName` empty for instance-wide bundles.

### Create

```json
{
  "collectors": ["plugins", "connectivity"],
  "scope": "org",
  "connectivity": {
    "dataSourceUids": ["abc"],
    "endpoints": ["https://idp.example.com/.well-known/openid-configuration"]
  }
}
```

Only `collectors` is required, as today. Without `scope`, callers with instance access get an instance-wide bundle and others an org bundle. Without `dataSourceUids`, all data sources the caller may query are checked. Supplying `connectivity` does not select the collector.

| Status | When |
|---|---|
| 400 | malformed body; more than `connectivity_max_endpoints` URLs; URL not `http`/`https`, without a host, or containing user info; endpoints without the `connectivity` collector; for org bundles, an unknown collector or data source UID |
| 403 | instance scope without instance access; an instance-scoped collector that is not always included, in an org bundle; org bundles disabled |
| 429 | 3 bundles already pending for the org |

An unknown collector in an instance-wide request is ignored, as today.

### Collectors

Existing fields plus `scope`. `?scope=org` returns org-scoped and always-included collectors. The default follows the list default.

### Download

Unchanged headers and file names. The `.age` suffix now follows how the bundle was stored. A missing, inaccessible or unfinished bundle redirects to `/support-bundles`, as today.

### Files

```json
{ "files": [ { "path": "connectivity/summary.json", "size": 2310, "kind": "connectivity-summary" } ] }
```

`kind` is `json`, `log`, `text`, `har` or `connectivity-summary`. Paths omit the archive's `/bundle/` prefix and must match an entry exactly. File responses always carry:

```text
Content-Type: text/plain; charset=utf-8
X-Content-Type-Options: nosniff
Content-Security-Policy: default-src 'none'; sandbox
Cache-Control: no-store
```

Encrypted bundles return 409 `support.bundles.encrypted`. Unfinished ones return 409 `support.bundles.notReady`.

### Shares

Request `{ "label": "Ticket 4711" }`, label optional, up to 100 characters. The response is the share object plus `url`, the only time it is returned. 409 `support.shares.limitReached` at 3 active links; 409 when encrypted or unfinished; 403 `support.shares.disabled` when sharing is off. Revoking a link that is already inactive succeeds.

## Shared access: `/api/support/shared`

No sign-in. Any session or credential is ignored. Only `GET`.

| Path | Result |
|---|---|
| `/:token` | archive; increments the download count |
| `/:token/files` | file list, plus `expiresAt` |
| `/:token/files/*` | file as text, headers as above |

Every failure is 404 with one body: unknown, malformed, expired or revoked token, deleted bundle, sharing disabled. 429 depends only on request rate. A path not in the archive returns the same 404. All responses add `Referrer-Policy: no-referrer` and `X-Robots-Tag: noindex, nofollow`.

The page `/support/shared/<token>` always returns 200 with the same HTML; the page asks the API whether the link works.

## Recipes: `/api/support/recipes`

All routes require `support.bundles:create`.

| Method and path | Result |
|---|---|
| `GET /?scope=org\|instance\|all` | runs: active, and finished in the last 7 days |
| `POST /verify` | 200, preview; changes nothing |
| `POST /apply` | 201, run |
| `POST /:id/stop` | 200, run; 404 if not accessible; succeeds if already ended |

Request body for verify and apply: `{ "scope": "org", "document": "<recipe file as a string>" }`. It is a string so that the signed bytes are not altered by a JSON round trip.

```json
{
  "recipe": { "id": "loki-timeouts", "title": "…", "expiresAt": "2026-12-31T00:00:00Z" },
  "publisher": { "name": "Grafana Labs Support", "keyId": "0123456789abcdef", "source": "builtin" },
  "steps": [ { "type": "log_level", "logger": "plugin.loki", "level": "debug",
               "durationMinutes": 240, "affectsWholeServer": true } ],
  "warnings": [ { "code": "unknownLogger", "step": 0 } ]
}
```

Plain-language step text is produced by the frontend, so it can be translated.

Refusals are 400, 403 or 409 with a `messageId`: `support.recipes.malformed`, `.unknownPublisher`, `.badSignature`, `.expired`, `.unknownStep`, `.invalidStep`, `.logLevelNotTrusted`, `.logLevelDisabled`, `.collectorNotAllowed`, `.sharingUnavailable`, `.alreadyActive`. No step runs.

Run object: `id`, `recipeId`, `title`, `publisher`, `scope`, `orgId`, `orgName`, `appliedBy`, `appliedAt`, `state`, `logLevels[]` (`logger`, `level`, `endsAt`, `active`, `appliedOnThisReplica`) and `bundle` (`state`, `dueAt`, `uid`, `shareRequested`). The one-click share uses the normal share route.

## Publishers: `/api/support/publishers`

All routes require `support.publishers:write` and act on the current org.

| Method and path | Result |
|---|---|
| `GET /` | built-in, configured and org publishers; each with `id` (org entries only), `name`, `keyId`, `source` |
| `POST /` | 201. Body `{ "name": "Kestrel L2", "publicKey": "<base64 or PEM>" }` |
| `DELETE /:id` | 200; 404 for another org's entry |

400 for an invalid key or name; 409 `support.publishers.nameTaken` or `.keyExists`.

## Settings: `[support_bundles]`

| Key | Default | Meaning |
|---|---|---|
| `enabled`, `server_admin_only`, `public_keys` | unchanged | existing |
| `org_bundles_enabled` | `true` | org admins may create and manage bundles of their org |
| `share_links_enabled` | `true` | off also stops existing links |
| `share_link_ttl` | `168h` | lifetime of new links |
| `server_log_lines` | `2000` | log entries per bundle |
| `connectivity_max_endpoints` | `10` | |
| `connectivity_allowed_private_hosts` | empty | private hosts, IPs or CIDRs that additional endpoints may reach |
| `recipe_publisher_keys` | empty | `Name:base64key`, comma separated |
| `org_recipe_log_levels_enabled` | `true` | org-applied recipes may raise log levels |

## Roles

| Role | Permissions | Default grants |
|---|---|---|
| `fixed:support.bundles:reader` | read | see below |
| `fixed:support.bundles:writer` | read, create, delete, share | see below |
| `fixed:support.publishers:writer` | `support.publishers:write` | see below |

Grafana Admin always receives them. Org Admin receives them when `org_bundles_enabled` is on (with the toggle on) or `server_admin_only` is off.

## Metrics

| Name | Type | Labels |
|---|---|---|
| `grafana_support_bundle_duration_seconds` | histogram | `scope`: `org`, `instance` |
| `grafana_support_share_downloads_total` | counter | none |

## Audit log entries

Logger `supportbundle.audit`, level info, one entry per action, with `action`, `orgId`, `scope`, `uname` or `shareId`, and the relevant `bundleUid`, `shareId`, `shareLabel`, `recipeId`, `runUid`, `keyId`. Actions: `bundle.create`, `bundle.download`, `bundle.delete`, `share.create`, `share.revoke`, `share.view` (file list opened), `share.download`, `recipe.apply`, `recipe.stop`, `publisher.add`, `publisher.remove`.
