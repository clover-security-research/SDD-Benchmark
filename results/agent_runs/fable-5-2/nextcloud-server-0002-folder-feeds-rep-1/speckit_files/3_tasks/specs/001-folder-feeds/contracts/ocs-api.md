# Contract: OCS API for links, feeds and settings

Used by the Files web interface and available to other clients. Base path: `/ocs/v2.php/apps/files/api/v1`. Standard OCS envelope and headers (`OCS-APIRequest: true`). Routes are declared with `#[ApiRoute]` and documented in `apps/files/openapi.json` (types in `OCA\Files\ResponseDefinitions`).

## Rules common to all endpoints below

- A signed-in, enabled account is required. No endpoint is a public page; public share visitors are refused (FR-025).
- For endpoints addressing a feed by id, the folder is taken from the stored feed. If the feed does not exist **or** the caller is not currently a folder member of that folder, the answer is the same `404` with the same message (FR-022, FR-024). For endpoints taking `folderId`, a folder the caller cannot upload to answers `404` as well.
- When *Allow add from link* is off every endpoint except admin settings answers `403` `feature_disabled`; when only *Allow feeds* is off, the feed endpoints do.
- Saved sign-in values, signing secrets and one-off sign-in values are never part of any response (FR-013, FR-033).
- Validation failures answer `400` with `{ "error": <code>, "field": <name> }`; `error` comes from the fixed failure categories in [data-model.md](../data-model.md) plus `invalid_value`.

## Types

```text
Auth (request only)   { kind: "none"|"basic"|"token", user?: string, secret?: string, allowInsecureAuth?: boolean }

Schedule              { type: "hourly"|"daily"|"weekly"|"trigger", time?: "HH:MM", weekday?: 0..6, timezone?: string }

Feed                  { id: int, folderId: int, fileId: int|null, displayName: string,
                        sourceUrl: string, sourceHost: string, fileName: string,
                        schedule: Schedule, nextRunAt: int|null,
                        responsible: { uid: string, displayName: string },
                        authKind: "none"|"basic"|"token", hasSigningSecret: boolean,
                        triggerUrl: string|null,
                        paused: boolean, pauseReason: "manual"|"failures"|"person_left"|null,
                        lastRun: { at: int, result: string, failure: string|null, size: int|null }|null,
                        running: boolean }

PendingLink           { id: int, folderId: int, fileName: string|null, sourceHost: string,
                        status: "queued"|"running", bytesReceived: int|null, bytesTotal: int|null }

AddressCheck          { allowed: boolean, reason: string|null, suggestedName: string|null,
                        internal: boolean, encrypted: boolean, feedsAllowed: boolean }

Settings              { allowLink: boolean, allowFeeds: boolean, internalHosts: string[],
                        maxFileSize: int, dailyBudget: int, minInterval: int }
```

## Add from link

| Method and path | Request | Success | Notes |
|---|---|---|---|
| `POST /links/check` | `{ folderId, url }` | `200` `AddressCheck` | Parses and resolves only; nothing is fetched. `reason` is `invalid_address` or `address_not_allowed`. Rate-limited per user (30 per minute) (FR-043). `feedsAllowed` reflects the folder kind and switches (FR-020). |
| `POST /links` | `{ folderId, url, name?, auth? }` | `202` `PendingLink` | Queues the download for the caller. `400` on FR-002/FR-003/FR-016/FR-039 violations. |
| `GET /links?folderId=` | — | `200` `PendingLink[]` | Only the caller's own pending links (FR-007). |

## Feeds

| Method and path | Request | Success | Notes |
|---|---|---|---|
| `GET /feeds?folderId=` | — | `200` `Feed[]` | Feeds of exactly that folder. |
| `POST /feeds` | `{ folderId, displayName, url, name?, schedule, auth?, signingSecret? }` | `201` `Feed` | Refused (`400` `feeds_not_allowed_here`) in Team folders, external storage and end-to-end encrypted folders (FR-020). Caller becomes responsible. First run is queued. |
| `GET /feeds/{id}` | — | `200` `Feed` | |
| `PUT /feeds/{id}` | any of `{ displayName, url, name, schedule, auth, signingSecret }` | `200` `Feed` + `authDiscarded: boolean` | `auth` omitted = keep, which is honoured only when the site is unchanged; otherwise sign-in is discarded and `authDiscarded` is `true` (FR-014). `signingSecret: ""` removes it. Changing `url` makes the caller responsible. Changing `name` renames the feed's own file; `400` `name_conflict` if another item has that name (FR-011). |
| `DELETE /feeds/{id}` | — | `200` | Deletes the feed, not its file. |
| `POST /feeds/{id}/pause` | — | `200` `Feed` | |
| `POST /feeds/{id}/resume` | — | `200` `Feed` | Caller becomes responsible; failure count reset (FR-045). |
| `POST /feeds/{id}/run` | — | `202` `Feed` | Charged to the caller (FR-037). `409` `paused` for a paused feed. |
| `POST /feeds/{id}/trigger-url` | — | `200` `Feed` | Regenerates the trigger URL; `400` if the feed is not *When triggered* (FR-035). |

## Admin settings

| Method and path | Request | Success | Notes |
|---|---|---|---|
| `GET /feeds-settings` | — | `200` `Settings` | Administrators only. |
| `PUT /feeds-settings` | any subset of `Settings` | `200` `Settings` | Administrators only, password confirmation required. Ranges per FR-049; internal host entries are validated (`host`, `*.suffix`, optional `:port`; no IP addresses, schemes or paths). Every change is written to the audit log (FR-047). |

## Capabilities

`OCA\Files\Capabilities` adds, under `files`:

```text
"add_from_link": { "enabled": boolean, "feeds": boolean, "max_file_size": int, "min_interval": int }
```

The web interface uses it to decide whether to offer *Add from link* and *Keep this up to date*. It carries no host list.
