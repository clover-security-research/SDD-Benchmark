# Contract: Plugin Hub REST API

Base path: `/api/plugin-hub`. **Provisional**: the PRD's own routes were not available ([research, item 1](../research.md#needs-confirmation)).

## Common rules

- When the Hub is unavailable (toggle or entitlement), every route returns `404`.
- All routes require a signed-in, non-anonymous user. "Permission" is evaluated in the global organization.
- The account always comes from the server. Requests containing `accountUid`, `status`, `submittedBy`, `reviewedBy` or `signatureType` have those fields ignored.
- Another account's object and a missing object return the same `404`.
- On a `member`, catalog changes return `409 managed_by_hub` with the hub's address.
- Lists accept `page` and `limit` (maximum 100).
- Errors use Grafana's `errutil` format with a stable `messageId`, `plugin-hub.<code>`.

## Instance

| Method and path | Permission | Purpose |
|---|---|---|
| `GET /instance` | Membership | How this instance takes part: `{ "mode": "member", "joined": true, "airGapped": false, "hubUrl": "…", "accountName": "…", "stackUid": "…", "stackName": "…" }`. The hub's address and the names are only sent to holders of a Hub permission. Works before a member has joined, when every other route returns `409 not_joined` |

This route was added during implementation, because the UI needs the mode to know which actions to offer.

## Catalog

| Method and path | Permission | Purpose |
|---|---|---|
| `GET /entries` | Membership | Search. Filters: `q`, `source`, `type`, `status`, `installed` |
| `GET /entries/:uid` | Membership; see visibility | Detail |
| `GET /entries/:uid/review` | `plugins.catalog:curate`, or submitter of the entry | Files, assets, permissions, template and diff |
| `POST /submissions` | `plugins.catalog:submit` + human | Start a submission; returns `202` |
| `GET /submissions/:uid` | Submitter only | Progress or refusal reason |
| `POST /entries/:uid/approve` | `plugins.catalog:curate` + human, not the submitter | `{ "reviewDigest": "…" }` |
| `POST /entries/:uid/reject` | `plugins.catalog:curate` + human | `{ "reason": "…" }` |
| `POST /entries/:uid/revoke` | `plugins.catalog:curate` + human | `{ "reason": "…", "stopRunning": false }` |
| `GET /entries/:uid/rollout` | `plugins.catalog:curate` | Status on each stack |
| `GET /public` | Membership | Public listing with approval state; `{ "available": false, "items": [] }` if unreachable or disabled |

### Visibility of an entry

| Caller | Entries visible | Artifact location | Template |
|---|---|---|---|
| Member without Hub permissions | Approved | No | `hasTemplate` only |
| `submit` | Approved, plus own in any state | Own | Own: settings and secret names |
| `install` | All states | Yes | Settings and secret names |
| `curate` | All states | Yes | Settings and secret names |

### Submission request

```json
{
  "source": "private",
  "url": "https://artifacts.example.com/acme-db-1.2.0.zip",
  "template": {
    "name": "Acme DB",
    "url": "https://db.example.com",
    "basicAuthUser": "",
    "jsonData": { "database": "ops" },
    "secureJsonData": { "apiKey": "…" },
    "reuseSecretsFrom": ""
  }
}
```

For public plugins, send `{ "source": "public", "pluginId": "…", "version": "…" }`. `reuseSecretsFrom` names an earlier entry of the same plugin; it fails with `template_changed` unless every other setting is identical.

### Review response (extract)

```json
{
  "entry": { "uid": "…", "pluginId": "acme-db", "version": "1.2.0", "status": "submitted" },
  "reviewDigest": "sha256:…",
  "unsignedOnSubmission": false,
  "signer": { "keyId": "…", "fingerprint": "…", "name": "Acme" },
  "files": [{ "path": "module.js", "size": 1234, "sha256": "…" }],
  "assets": [],
  "permissions": [{ "action": "datasources:read", "scope": "datasources:*", "isNew": true }],
  "template": { "url": "…", "jsonData": {}, "secretFields": ["apiKey"] },
  "warnings": [],
  "diff": {
    "against": { "version": "1.1.0", "status": "approved" },
    "filesAdded": [], "filesRemoved": [], "filesChanged": ["module.js"],
    "templateChanged": ["url"]
  }
}
```

No endpoint in this contract returns a secret value, encrypted or not. Only the [stack-only sync routes](./stack-sync.md) release them.

Members never receive submitted or rejected entries, so those are visible only on the hub.

## This stack

These routes affect only the instance that serves them. Supplying a `stackUid` other than its own returns `403 wrong_stack`.

| Method and path | Permission | Purpose |
|---|---|---|
| `GET /installations` | `plugins:install` | Hub plugins on this stack |
| `GET /installations/:pluginId` | `plugins:install` | State, versions, available update, revocation warning |
| `PUT /installations/:pluginId` | `plugins:install` | Install or change version; returns `202` |
| `DELETE /installations/:pluginId` | `plugins:install` | Remove |
| `POST /installations/:pluginId/pin` | `plugins:install` | `{ "entryUid": "…" }`; an approved entry |
| `DELETE /installations/:pluginId/pin` | `plugins:install` | Unpin |
| `POST /entries/:uid/prefetch` | `plugins:install` | Verify and cache an approved archive; returns `202` |
| `GET`, `PUT /stack/auto-provision` | `plugins:install` | `{ "enabled": true, "orgId": 1 }` |

```json
{
  "entryUid": "…",
  "expectedGeneration": 4,
  "templateOrgId": 1,
  "replaceManual": false,
  "acknowledgeAccess": true
}
```

- `acknowledgeAccess` must be true; the UI sets it from the confirmation that states what the plugin can access.
- `templateOrgId` is required if the entry has a template, unless the template was already applied. The caller also needs `datasources:create` in that organization. The same rule applies to `orgId` when opting in.
- A stale `expectedGeneration` returns `409 conflict`.

## Account administration

All require `plugins.catalog:admin`.

| Method and path | Purpose |
|---|---|
| `GET /keys` | List; private parts are never included |
| `POST /keys/generate` | Create a key pair held by the Hub |
| `POST /keys` | Register a public key, optionally with a private key (write-only) |
| `POST /keys/:uid/signing` | Make this the signing key |
| `POST /keys/:uid/retire` | Stop accepting new plugins signed with it |
| `GET /keys/:uid/impact` | Plugins and stacks that would stop; returns `impactDigest` |
| `POST /keys/:uid/revoke` | Requires the current `impactDigest` |
| `GET`, `POST /sources`; `PUT`, `DELETE /sources/:uid` | Trusted hosts and artifact store; credentials are write-only |
| `GET`, `POST /internal-plugins`; `DELETE /internal-plugins/:pluginId` | Internal list |
| `GET`, `POST /stacks`; `PATCH`, `DELETE /stacks/:uid` | Stack registry (`hub` mode) |
| `POST /stacks/:uid/token` | Replace the credential; shown once |
| `GET`, `PUT /settings` | Fetch concurrency and address patterns |
| `GET /audit` | Audit history |

## Error codes

| Code | HTTP | Meaning |
|---|---|---|
| `self_approval` | 403 | Reviewer submitted the entry |
| `human_required` | 403 | Service account or API key used |
| `already_decided` | 409 | Another curator acted first |
| `review_changed` | 409 | `reviewDigest` does not match |
| `duplicate_version` | 409 | Plugin and version already exist in some state |
| `no_signing_key` | 409 | Unsigned entry and no signing key |
| `not_approved` | 409 | Entry cannot be installed |
| `manual_install_exists` | 409 | Needs `replaceManual` |
| `core_plugin` | 403 | Built-in plugin |
| `forbidden` | 403 | Permission missing |
| `wrong_stack` | 403 | `stackUid` names another stack |
| `not_found`, `unavailable` | 404 | Unknown resource, or the Hub is unavailable |
| `bad_request`, `request_too_large` | 400 | Malformed or oversized body |
| `reason_required`, `acknowledge_access`, `template_org_required` | 400 | A required confirmation or choice is missing |
| `invalid_key`, `invalid_template`, `template_changed`, `invalid_address_pattern` | 400 | Refused input |
| `conflict` | 409 | The resource changed; reload |
| `key_collision`, `key_state`, `impact_changed` | 409 | The key can't be added or changed this way |
| `managed_by_hub`, `managed_by_config`, `managed_externally`, `installs_disabled`, `not_joined` | 409 | Changes have to happen elsewhere, or aren't possible yet |
| `source_change` | 409 | The installed plugin comes from a different source |
| `fetch_slots_busy` | 429 | All of the account's fetch slots are in use |

These codes appear on submissions and installations as `errorCode`: `host_not_allowed`, `address_refused`, `credentials_in_url`, `fetch_failed`, `limit_exceeded`, `unsafe_archive`, `unsigned`, `signature_invalid`, `untrusted_key`, `wrong_signature_type`, `content_mismatch`, `asset_checksum_missing`, `plugin_id_conflict`, `invalid_version`, `invalid_plugin`, `address_not_covered`, `incompatible`, `dependency_missing`, `revoked`, `start_failed`, `hub_unreachable`, `interrupted`, `template_failed`, `internal`.
