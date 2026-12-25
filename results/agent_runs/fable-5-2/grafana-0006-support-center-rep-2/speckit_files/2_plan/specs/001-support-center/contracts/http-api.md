# Contract: HTTP API (signed-in)

All routes below need a signed-in user. JSON in and out unless stated. Routes marked **new** answer
404 when the `supportCenter` toggle is off or `[support_bundles] enabled = false`.

**Uniform refusal**: for any route with `:uid`, "does not exist", "belongs to another org" and
"instance-wide without entitlement" give the same response: `404 {"message": "Not found"}`.
The legacy download route keeps its current behaviour for all three (redirect to
`/support-bundles`).

**Places**

| Place | Prefix | Scope of everything under it | Extra gate |
|-------|--------|------------------------------|-----------|
| Org | `/api/support` (new) | `org`, the session's current org | `org_bundles_enabled` |
| Instance | `/api/admin/support` (new) and `/api/support-bundles` (existing) | `instance`; single-bundle routes also reach org bundles | Instance entitlement (research R3) |

No request field selects scope or org.

## Bundles

| Method and path | Permission | Notes |
|-----------------|------------|-------|
| `GET /api/support/bundles` (new) | `support.bundles:read` | Current org's bundles, newest first |
| `POST /api/support/bundles` (new) | `support.bundles:create` | Creates an org bundle |
| `GET /api/support/bundles/collectors` (new) | `support.bundles:create` | Org-scoped collectors only, plus always-included ones marked as such |
| `GET /api/support/bundles/:uid` (new) | `support.bundles:read` | Bundle with manifest |
| `GET /api/support/bundles/:uid/files?name=` (new) | `support.bundles:read` | One file as inert text |
| `GET /api/support/bundles/:uid/download` (new) | `support.bundles:read` | Archive |
| `DELETE /api/support/bundles/:uid` (new) | `support.bundles:delete` | |
| `GET /api/support-bundles` | `support.bundles:read` + entitlement | All bundles (instance-wide and every org's) |
| `POST /api/support-bundles` | `support.bundles:create` + entitlement | Instance-wide bundle. Request format unchanged |
| `GET /api/support-bundles/collectors` | `support.bundles:create` + entitlement | All collectors |
| `GET /api/support-bundles/:uid` | `support.bundles:read` | Download. Served to anyone entitled to that bundle (own org, or instance entitlement) |
| `DELETE /api/support-bundles/:uid` | `support.bundles:delete` + entitlement | |
| `GET /api/admin/support/bundles/:uid` (new) | as org route + entitlement | Bundle with manifest |
| `GET /api/admin/support/bundles/:uid/files?name=` (new) | as org route + entitlement | |

### Create request

```json
{
  "collectors": ["plugins", "folder-stats", "connectivity"],
  "connectivity": {
    "datasourceUIDs": ["P1809F7CD0C75ACF3"],
    "extraEndpoints": ["https://idp.example.com/.well-known/openid-configuration"]
  }
}
```

- `collectors`: optional. Omitted → the defaults for the place. The existing instance route keeps
  accepting exactly `{"collectors": [...]}`.
- `connectivity`: optional; ignored unless the connectivity collector is selected.
  `datasourceUIDs` omitted → every data source of the org the creator can read.

| Status | When |
|--------|------|
| `201` | Bundle created in state `pending`; body is a Bundle |
| `400` | Unknown collector; instance-scoped collector in an org bundle; data source not in the bundle's org; more extra endpoints than the maximum; endpoint not `http`/`https` or malformed. The message names the problem |
| `403` | Missing permission |
| `429` | Org already has the maximum number of bundles in progress |

### Bundle

```json
{
  "uid": "0b1e…",
  "state": "complete",
  "stateReason": "",
  "creator": "dana",
  "createdAt": 1798200000,
  "expiresAt": 1798459200,
  "orgId": 3,
  "scope": "org",
  "collectors": ["basic", "plugins", "folder-stats", "connectivity"],
  "sizeBytes": 184320,
  "encrypted": false,
  "recipeRunUid": "",
  "activeLinks": 1,
  "files": [
    { "name": "connectivity/summary.json", "size": 2210, "kind": "connectivity-summary", "collector": "connectivity" }
  ],
  "failedCollectors": []
}
```

`uid`, `state`, `creator`, `createdAt`, `expiresAt` are the fields existing scripts read; the rest
is added (FR-005). `files` and `failedCollectors` appear only on the single-bundle routes and are
absent for encrypted bundles.

### File

`GET …/files?name=<exact manifest name>`

- `200`, `Content-Type: text/plain; charset=utf-8`, `X-Content-Type-Options: nosniff`,
  `Content-Disposition: attachment; filename="…"`,
  `Content-Security-Policy: default-src 'none'; sandbox`, `Cache-Control: no-store`.
- `404` when the name is not in the manifest, the bundle is not `complete`, or it is encrypted.
- `413` when the file is over the viewer limit (download the archive instead).

## Share links

| Method and path | Permission | Notes |
|-----------------|------------|-------|
| `GET /api/support/bundles/:uid/links` (new) | `support.bundles:read` | |
| `POST /api/support/bundles/:uid/links` (new) | `support.bundles:share` | |
| `DELETE /api/support/bundles/:uid/links/:linkUid` (new) | `support.bundles:share` | Revoke; takes effect at once |

The same three exist under `/api/admin/support/bundles/:uid/links` with entitlement.

Create request: `{ "label": "Grafana Labs ticket 418223" }` (optional, ≤ 100 characters).

Create response, `201`, the only time the link is returned:

```json
{
  "uid": "lnk_…",
  "label": "Grafana Labs ticket 418223",
  "createdAt": 1798200000,
  "expiresAt": 1798804800,
  "url": "https://grafana.example.com/support/share#gsb_…"
}
```

List item: `{ uid, label, createdBy, createdAt, expiresAt, revokedAt, downloadCount, lastDownloadAt }`.
No field from which the link could be rebuilt.

| Status | When |
|--------|------|
| `400` | Bundle not `complete`; label too long |
| `403` | Missing permission, or share links switched off |
| `409` | Bundle already has 3 active links |

## Trusted publishers (org place only)

| Method and path | Permission | Notes |
|-----------------|------------|-------|
| `GET /api/support/publishers` (new) | `support.bundles:read` | Built-in, instance and this org's entries, each with `type` |
| `POST /api/support/publishers` (new) | `support.publishers:write` | |
| `DELETE /api/support/publishers/:uid` (new) | `support.publishers:write` | Only this org's entries |

`GET /api/admin/support/publishers` (new, entitlement) lists built-in and instance publishers.

Add request: `{ "displayName": "Kestrel L2", "publicKey": "<base64 Ed25519 public key>" }`

Publisher: `{ uid, displayName, keyId, fingerprint, type: "builtin" | "instance" | "org", addedBy, createdAt, readOnly }`

| Status | When |
|--------|------|
| `400` | Key not a well-formed Ed25519 public key; name empty, too long or mixed-script |
| `409` | Key already added in this org; key is a built-in or instance publisher; name is the same as or imitates a built-in or instance publisher |

## Recipes

| Method and path | Permission | Notes |
|-----------------|------------|-------|
| `POST /api/support/recipes/verify` (new) | `support.bundles:create` | Changes nothing |
| `POST /api/support/recipes/apply` (new) | `support.bundles:create` | Runs the full verification again |
| `GET /api/support/recipes/runs` (new) | `support.bundles:read` | Current org's runs |
| `GET /api/support/recipes/runs/:uid` (new) | `support.bundles:read` | |
| `POST /api/support/recipes/runs/:uid/stop` (new) | `support.bundles:create` | Restores levels, cancels pending steps |

The same five exist under `/api/admin/support/recipes` with entitlement, for instance-level runs.
A server admin may stop any run through the admin route.

Request body for `verify` and `apply`: the recipe envelope, see [recipe-format.md](./recipe-format.md).

Verify response, `200`:

```json
{
  "verified": true,
  "recipe": { "id": "gl-418223-a", "title": "Loki ingestion debug", "expiresAt": 1798900000 },
  "publisher": { "displayName": "Grafana Labs Support", "type": "builtin", "keyId": "9f2c4e1ab07d33e5" },
  "steps": [
    { "index": 0, "type": "logging", "summary": "Set logger \"tsdb.loki\" to debug for 4 hours, then restore it" },
    { "index": 1, "type": "bundle", "summary": "Create a support bundle for this organization in 4 hours", "share": true }
  ],
  "notices": ["When the bundle is ready you will be offered a link that works without sign-in."]
}
```

`summary` and `notices` are produced by the server from the verified payload, in plain language.

Refusals, for `verify` and `apply` alike, `422` with `{ "code", "message" }`; nothing is changed:

| `code` | When |
|--------|------|
| `recipe.malformed` | Envelope or payload cannot be decoded; unknown field; unknown step type |
| `recipe.signature` | No candidate publisher's key verifies the signature |
| `recipe.unknownPublisher` | No trusted publisher in this context has that key identifier |
| `recipe.expired` | Past `expiresAt` |
| `recipe.limits` | More than 20 steps; duration or delay above 1,440 minutes; other value out of range |
| `recipe.loggingNeedsInstancePublisher` | Logging step signed by an org-added publisher |
| `recipe.loggingNeedsServerAdmin` | Logging step, org admin, instance diagnostics for org admins is off |
| `recipe.collectorScope` | Instance-scoped collector in a recipe applied in an org |
| `recipe.endpoint` | An endpoint step fails request validation |
| `recipe.alreadyActive` | (`apply` only, `409`) The same recipe is active in this org or at instance level |

Run: `{ uid, recipeId, recipeTitle, publisher: {displayName, type}, appliedBy, appliedAt, state, steps: [{index, type, summary, state, reason, dueAt, endsAt}], bundleUid, bundleState, canShare }`.
`canShare` is true when the bundle step asked for sharing, the bundle is complete, share links are
on and the caller holds the share permission.

## Frontend settings

`config.supportBundlesEnabled` stays. Added to the boot data: `supportCenter: { orgBundlesEnabled,
shareLinksEnabled, maxExtraEndpoints, instanceDiagnosticsForOrgAdmins, encrypted }`. The feature
toggle reaches the frontend through the generated toggle types.
