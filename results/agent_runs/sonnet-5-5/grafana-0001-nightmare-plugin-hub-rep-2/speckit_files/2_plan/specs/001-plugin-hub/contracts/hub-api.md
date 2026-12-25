# Contracts: Plugin Hub

All routes are mounted only when `pluginHub` is enabled and licensed (otherwise 404). They are account-scoped by the caller's identity, and the account is never taken from request input. Base path: `/api/plugin-hub`.

## HTTP API

| Method & path | Permission | Purpose |
|---|---|---|
| `GET /entries` | org member | List catalog (public + private, labeled by `origin`, `signatureLevel`) |
| `GET /entries/{pluginId}/{version}` | org member | Detail; template non-secret settings in full, secrets as `{name,isSet}` |
| `POST /entries` | `plugins.hub:submit` | Submit signed build; 422 with `reason` on invalid |
| `GET /entries/{pluginId}/{version}/review` | `plugins.hub:curate` | Manifest summary, file list, permissions, diff vs last approved |
| `POST /entries/{pluginId}/{version}/approve` | `plugins.hub:curate` | 403 if caller is the submitter; 409 if already approved |
| `POST /entries/{pluginId}/{version}/revoke` | `plugins.hub:curate` | Blocks installs/updates; flags stacks |
| `PUT /entries/{pluginId}/{version}/template` | `plugins.hub:submit` | Creates a reviewable change; secrets are write-only |
| `POST /installs` | `plugins.hub:install` | Body `{pluginId, version, applyTemplate: bool, onExistingDataSource: skip\|create}`; server-side fetch; 409 when a datasource exists and no choice is given |
| `GET /installs` | org member | Installation state, flags, available updates |
| `PUT/DELETE /pins/{pluginId}` | `plugins.hub:install` (stack) | Stack pin |
| `PUT/DELETE /account/pins/{pluginId}` | `plugins.hub:admin` | Account-wide pin |
| `GET/POST/DELETE /account/keys` | `plugins.hub:admin` | List, add, rotate, revoke account keys (public material only) |
| `GET/POST/DELETE /account/sources` | `plugins.hub:admin` | Registered artifact hosts |
| `PUT /settings/auto-provision` | `plugins.hub:install` | Opt in/out for the stack (audited) |

**Error contract**: `{message, reason}`. Messages never contain secret values or internal addresses beyond the rejected host name.

**Response invariants (tested)**: no response contains template secret values; no cross-account identifiers; `signatureLevel` and `origin` are always present.

## Internal Go contracts

```text
signature.LevelKeySet.Verify(manifest, level, installOrigin) error
  - public/commercial/community → upstream key set only
  - private/private-glob → account keyring only, key not revoked, installOrigin ∈ signed rootUrls

artifact.Fetcher.Fetch(ctx, accountID, entry, ref) (io.ReadCloser, error)
  - resolves the allowed source from entry origin, never from the declared URL alone
  - rejects loopback/link-local/metadata/private IPs at connect time, re-checks redirects, caps size/time

provision.Installer.Install(ctx, req) error      // verify-then-swap; previous state intact on error
provision.Limiter.Acquire(ctx, accountID) (release func(), err error) // FIFO, per account
catalog.Service.Approve(ctx, actor, entryRef) error // conditional update; actor != submitter
audit.Recorder.Record(ctx, audit.Event)             // Event has no secret-bearing fields
```
