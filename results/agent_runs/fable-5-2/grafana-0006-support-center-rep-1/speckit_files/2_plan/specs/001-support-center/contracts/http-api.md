# Contract: HTTP API

**Feature**: [../spec.md](../spec.md) | **Data model**: [../data-model.md](../data-model.md) | **Permissions**: [rbac.md](./rbac.md)

All routes except the legacy group exist only when the `supportCenter` toggle is on and `[support_bundles] enabled = true`. JSON in, JSON out, unless stated. Request bodies are decoded strictly: an unknown field is a 400.

## Rules that apply to every authenticated route

1. The route's action permission is checked by `ac.Middleware`.
2. **Instance surface** routes also require `canAccessInstance(requester)`; without it the answer is 403.
3. **Org surface** routes use the session's current org and require `org_bundles_enabled`. No request field selects an org or a scope.
4. Any route with `:uid` of a bundle calls `authorizeBundle`. Every refusal, and an unknown UID, is `404 {"message": "Support bundle not found"}`. The same holds for share links and recipe runs addressed through an org surface.
5. Errors use Grafana's standard `{"message": "..."}` body.

## Objects

**Bundle**

```json
{
  "uid": "b6c2…",
  "state": "pending | complete | error | timeout",
  "scope": "org | instance",
  "orgId": 4,
  "creator": "dana",
  "createdAt": 1798156800,
  "expiresAt": 1798416000,
  "sizeBytes": 48211,
  "encrypted": false,
  "collectors": ["basic", "server-log", "connectivity"],
  "builtBy": "grafana-1",
  "recipeRunUid": "",
  "retainedForShare": false,
  "activeShareLinks": 1
}
```

`uid`, `state`, `creator`, `createdAt`, `expiresAt` are the existing fields with unchanged meaning (FR-006). `orgId` is `0` for instance scope. `orgName` is added on the instance list only.

**Collector**: existing fields (`uid`, `displayName`, `description`, `includedByDefault`, `default`) plus `"scope": "org | instance"`.

**ShareLink** (never contains the token or its hash)

```json
{ "uid": "l1…", "label": "ticket 48213", "createdBy": "dana", "createdAt": 0, "expiresAt": 0,
  "revokedAt": null, "downloadCount": 2, "lastDownloadAt": 0, "active": true }
```

**FileEntry**: `{ "name": "connectivity/prometheus-main.json", "size": 9120, "kind": "text | log | json | connectivity-record | connectivity-summary" }`

## Legacy routes (instance surface, kept)

| Method and path | Permission | Behaviour with the toggle on |
|-----------------|-----------|------------------------------|
| `GET /api/support-bundles` | `support.bundles:read` + instance access | All bundles, newest first, as `Bundle[]` |
| `POST /api/support-bundles` | `support.bundles:create` + instance access | Body `{"collectors": [...]}`, optional `datasourceUids`, `endpoints`. Creates an instance-wide bundle. 201 `Bundle` |
| `GET /api/support-bundles/collectors` | `support.bundles:create` + instance access | All enabled collectors |
| `GET /api/support-bundles/:uid` | `support.bundles:read` + rule 4 | Archive download, for any bundle the caller is authorised for. `Content-Type: application/tar+gzip`, attachment `<uid>.tar.gz` or `.tar.gz.age` |
| `DELETE /api/support-bundles/:uid` | `support.bundles:delete` + rule 4 | Deletes the bundle, its data and its links. 409 while `pending` |

With the toggle off these behave exactly as today.

## Org surface

| Method and path | Permission | Request → response |
|-----------------|-----------|--------------------|
| `GET /api/support-center/org/bundles` | `support.bundles:read` | → `Bundle[]` of the current org, newest first |
| `POST /api/support-center/org/bundles` | `support.bundles:create` | `CreateBundle` → 201 `Bundle` with `scope: "org"` |
| `GET /api/support-center/org/collectors` | `support.bundles:create` | → collectors accepted in an org bundle |
| `GET /api/support-center/org/datasources` | `support.bundles:create` | → `[{uid, name, type}]` of the current org, for the picker |
| `POST /api/support-center/org/recipes/verify` | `support.bundles:create` | recipe document → `RecipePreview` |
| `POST /api/support-center/org/recipes/apply` | `support.bundles:create` | recipe document → 201 `RecipeRun` |
| `GET /api/support-center/org/recipes/runs` | `support.bundles:read` | → `RecipeRun[]` of the current org |
| `POST /api/support-center/org/recipes/runs/:runUid/stop` | `support.bundles:create` | → `RecipeRun` |
| `POST /api/support-center/org/recipes/runs/:runUid/share-link` | `support.bundles:share` | `{"label": ""}` → 201 `ShareLinkCreated` (Reveal link) |
| `GET /api/support-center/org/publishers` | `support.publishers:write` or `support.bundles:create` | → `Publisher[]`: built-in and configured (read-only) and this org's |
| `POST /api/support-center/org/publishers` | `support.publishers:write` | `{"displayName", "publicKey"}` → 201 `Publisher` |
| `DELETE /api/support-center/org/publishers/:publisherUid` | `support.publishers:write` | Removes a publisher of the current org; 404 otherwise |

## Instance surface (new)

All require instance access.

| Method and path | Permission | Request → response |
|-----------------|-----------|--------------------|
| `GET /api/support-center/instance/bundles` | `support.bundles:read` | → `Bundle[]` of all scopes with `orgName` |
| `POST /api/support-center/instance/bundles` | `support.bundles:create` | `CreateBundle` → 201 `Bundle` with `scope: "instance"` |
| `GET /api/support-center/instance/collectors` | `support.bundles:create` | → all enabled collectors |
| `POST /api/support-center/instance/recipes/verify` | `support.bundles:create` | recipe document → `RecipePreview` |
| `POST /api/support-center/instance/recipes/apply` | `support.bundles:create` | recipe document → 201 `RecipeRun` |
| `GET /api/support-center/instance/recipes/runs` | `support.bundles:read` | → instance-scope runs |
| `POST /api/support-center/instance/recipes/runs/:runUid/stop` | `support.bundles:create` | → `RecipeRun` |
| `POST /api/support-center/instance/recipes/runs/:runUid/share-link` | `support.bundles:share` | → 201 `ShareLinkCreated` |
| `GET /api/support-center/instance/publishers` | `support.bundles:create` | → built-in and configured publishers, read-only |

**CreateBundle**

```json
{
  "collectors": ["connectivity"],
  "datasourceUids": ["P1809F7CD0C75ACF3"],
  "endpoints": ["https://proxy.corp.example:3128/", "https://idp.example/.well-known/openid-configuration"]
}
```

- `collectors`: optional. Always-included collectors are added by the server. An unknown, disabled or out-of-scope UID → `400` and nothing is created (FR-011).
- `datasourceUids`: optional; empty means all data sources of the org. A UID not in the org → `400`.
- `endpoints`: optional; at most `max_additional_endpoints`; each http or https, at most 2,048 characters. Violations → `400`. A destination denied by host rule → `400 "endpoint not allowed by policy"`, with no further detail.
- Build limit reached → `429 "Another support bundle is being built. Try again when it has finished."`

## Bundle sub-resources (both surfaces, rule 4)

| Method and path | Permission | Response |
|-----------------|-----------|----------|
| `GET /api/support-center/bundles/:uid` | `support.bundles:read` | `Bundle` |
| `GET /api/support-center/bundles/:uid/files` | `support.bundles:read` | `{"files": FileEntry[], "omitted": [{name, reason}]}`; `409` if not complete or encrypted, with a reason |
| `GET /api/support-center/bundles/:uid/file?name=<name>` | `support.bundles:read` | The file as inert text (headers below). `404` unless `name` equals a `FileEntry.name` exactly |
| `GET /api/support-center/bundles/:uid/share-links` | `support.bundles:read` | `ShareLink[]` |
| `POST /api/support-center/bundles/:uid/share-links` | `support.bundles:share` | `{"label": ""}` → 201 `ShareLinkCreated` |
| `DELETE /api/support-center/bundles/:uid/share-links/:linkUid` | `support.bundles:share` | Revokes. `404` unless the link belongs to this bundle |

**ShareLinkCreated** (the only response that ever carries the token)

```json
{ "link": { "…ShareLink" }, "url": "https://grafana.example/support/share#gsbl_3q2-7w…", "token": "gsbl_3q2-7w…" }
```

Share-link creation errors: `409` when the bundle is pending, failed or encrypted; `409 "This bundle already has 3 active share links. Revoke one to create another."`; `403` when share links are disabled.

**File content headers** (also used by the public file route)

```text
Content-Type: text/plain; charset=utf-8
X-Content-Type-Options: nosniff
Content-Disposition: attachment; filename="<sanitised name>"
Content-Security-Policy: default-src 'none'; sandbox
Cache-Control: no-store
```

## Recipes

**RecipePreview** (`200` when the recipe is accepted)

```json
{
  "recipeId": "…", "title": "…", "description": "…", "expiresAt": 0,
  "publisher": { "keyId": "…", "displayName": "Grafana Labs Support", "origin": "builtin | instance | org" },
  "steps": [
    { "type": "log_level", "logger": "tsdb.prometheus", "level": "debug", "durationMinutes": 240,
      "serverWide": true, "loggerKnown": true },
    { "type": "endpoint", "url": "https://idp.example/…" },
    { "type": "collector", "collector": "connectivity" },
    { "type": "bundle", "delayMinutes": 30, "share": true, "createsPublicLink": true }
  ]
}
```

A refused recipe is `422 {"message": "...", "reason": "<code>"}` with one of: `too_large`, `malformed`, `unsupported_format`, `untrusted_publisher`, `invalid_signature`, `expired`, `missing_expiry`, `too_many_steps`, `unknown_step`, `value_out_of_range`, `log_level_requires_instance_publisher`, `log_level_disabled_for_orgs`, `collector_not_allowed`, `endpoint_not_allowed`, `recipes_disabled`. `apply` returns the same refusals after running the same verification on the submitted document; in addition `409 "This recipe is already running here."`

`untrusted_publisher` is returned for an unknown key and for a key trusted only by another org or only at another level, with no difference in the response.

**RecipeRun**

```json
{
  "uid": "…", "recipeId": "…", "title": "…", "scope": "org", "orgId": 4,
  "publisher": { "displayName": "…", "origin": "instance" },
  "appliedBy": "dana", "appliedAt": 0, "state": "active | completed | stopped",
  "logLevels": [ { "logger": "tsdb.prometheus", "level": "debug", "expiresAt": 0, "state": "active | ended | stopped" } ],
  "bundle": { "state": "none | pending | running | done | skipped | cancelled | failed", "dueAt": 0,
              "bundleUid": "", "reason": "" },
  "share": "none | requested | available | revealed | unavailable"
}
```

**Publisher**: `{ "uid": "", "keyId": "…", "displayName": "…", "origin": "builtin | instance | org", "readOnly": true, "createdAt": 0 }`. Add errors: `400` invalid key or name; `409 "This key is already trusted by the instance."`; `409` duplicate key in this org; `400 "This name is reserved."` for an imitating name; `409` when the org has 20 publishers.

## Public share routes (no session)

Served with `reqNoAuth`. They never read or set a session, and resolve nothing but the link's bundle.

| Method and path | Token | Response |
|-----------------|-------|----------|
| `GET /support/share` | none (the fragment stays in the browser) | The application shell for the share page |
| `GET /api/public/support-share/files` | header `X-Grafana-Support-Share-Token` | `{"bundle": {"createdAt", "expiresAt", "sizeBytes"}, "files": FileEntry[], "omitted": [...], "linkExpiresAt": 0}` |
| `GET /api/public/support-share/file?name=<name>` | header | The file as inert text, headers as above |
| `POST /api/public/support-share/download` | form field `token` | The archive, attachment `support-bundle.tar.gz`; increments the download count |

Rules:

- The bundle UID, org, creator and link label are not returned.
- Every refusal (unknown, malformed, expired or revoked token, bundle deleted, bundle not shareable, share links disabled) is `404 {"message": "This link is not valid."}` with identical headers and no detail.
- Rate limit per client address, applied before the token is looked up: `429 {"message": "Too many requests."}`.
- Response headers on all four routes: `Cache-Control: no-store`, `Referrer-Policy: no-referrer`, `X-Robots-Tag: noindex, nofollow, noarchive`. The page additionally sends a content security policy limited to the instance's own origin and its configured asset host, and is rendered without analytics, tracking or plugin preload scripts.
- With the toggle off, or `share_links_enabled = false`, the API routes answer the same generic 404 and the page route is not registered.

## Status code summary

| Code | Meaning here |
|------|--------------|
| 400 | Invalid body, unknown field, collector or data source not allowed, invalid endpoint, invalid publisher |
| 403 | Missing action permission, no instance access on an instance route, feature part disabled |
| 404 | Unknown or unauthorised bundle, link, run or publisher; invalid share token |
| 409 | Wrong state (pending, encrypted), link limit, duplicate, recipe already running |
| 422 | Recipe refused |
| 429 | Build limit, share rate limit |
