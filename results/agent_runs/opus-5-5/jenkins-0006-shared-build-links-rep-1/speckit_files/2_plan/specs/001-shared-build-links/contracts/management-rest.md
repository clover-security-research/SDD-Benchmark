# Contract: Management REST endpoints (authenticated)

All endpoints use normal Jenkins authentication (session + crumb, or API token with Basic auth,
FR-006/FR-052). Every mutating endpoint is `@RequirePOST`. Errors are `400` with
`{"status":"error","message":"<localised reason>"}` for validation failures, and `403` for permission
failures (standard `AccessDeniedException3` handling). The build-scoped endpoints live on `ShareAction`
(URL name `share`) attached to every `Run`.

## Create — `POST <job URL>/<number>/share/create`

Requires `Run.SHARE` on the run, and the feature enabled and sharing allowed (FR-001).

Request (JSON `application/json` or the form-submitted `json` field):

```json
{
  "label": "Acme CM – Dec firmware",             // required, 1–200 chars
  "sections": ["console", "tests"],               // subset of console|tests|artifacts|related|rerun
  "days": 7,                                      // 1..maxLifetimeDays, or
  "expiresOn": "2027-01-05",                      // ISO date (end of day, controller TZ); exactly one of days/expiresOn
  "downloadLimit": 3,                             // optional; only with "artifacts"
  "delivery": [
    { "channel": "webhook", "url": "https://hooks.slack.com/…", "format": "slack", "whenFinished": false },
    { "channel": "email", "to": ["vendor@example.com"], "whenFinished": true }   // only when the Mailer channel is installed
  ]
}
```

Validation (all failures → 400 naming the field, no link created, US8-3):
missing label; unknown section; section disabled controller-wide; section not applicable to the build;
section not permitted for the requester (RERUN needs `Item.BUILD`, ARTIFACTS needs `Run.ARTIFACTS`);
lifetime > max or ≤ 0; `downloadLimit` without artifacts; `whenFinished` on a finished build;
webhook destination not allowed (FR-044); unknown delivery channel.

Response `201`:

```json
{ "ref": "3fa9c1e07b2d", "url": "https://res.example.com/share/<id>/", "expiresAt": "2026-12-20T10:00:00Z",
  "deliveries": [ { "channel": "webhook", "destination": "hooks.slack.com/…", "status": "SENT" } ] }
```

## Dialog helpers on `ShareAction`

| Method | Path | Permission | Purpose |
|---|---|---|---|
| GET | `share/dialog` | `Run.SHARE` | Dialog fragment: sections with applicability + one-line reason/explanation (FR-003), lifetimes, delivery channels available. |
| GET | `share/recentDestinations` | `Run.SHARE` | Current user's last 5 webhook URLs (FR-046). `Cache-Control: no-store`. |
| POST | `share/sendTest` | `Run.SHARE` + crumb | Body `{"url":…,"format":…}` → `{"allowed":true,"status":200,"body":"<≤2 KB plain text>"}` or `{"allowed":false,"message":"Destination not allowed"}` (FR-044/045). |
| GET | `share/` (index) | `Run.SHARE` | Build's live links list (FR-048). |
| GET | `share/api/json` | `Run.SHARE` | `{"links":[{ref,label,sections,sharer,expiresAt,downloadLimit,downloadsUsed,viewCount,deliveries:[{channel,destination(hint),status,lastError}],url?}]}`. `url` is present only for the link's sharer, `Item.CONFIGURE` holders, and administrators. |

## Per-link actions — `POST <run>/share/link/<ref>/<action>`

| Action | Allowed for | Body | Effect |
|---|---|---|---|
| `revoke` | sharer, `Item.CONFIGURE` on job, `Jenkins.ADMINISTER` | — | Sets revoked/revokedBy/revokedAt; invalidates cache entries; next holder request → 410 (FR-051). |
| `extend` | sharer **while holding `Run.SHARE`** (FR-007); also `Item.CONFIGURE`/admin | `{"days":n}` or `{"expiresOn":…}` | New `expiresAt ≤ today + max`; LIVE links only. |
| `shareAgain` | any `Run.SHARE` holder who can see the link | same body as `create` (sections default to the source link's) | New independent link (FR-008); returns as `create`. |
| `url` | sharer, `Item.CONFIGURE`, admin | GET | `{"url":…}` (Copy button). |

Unknown `ref` → 404. Not permitted → 403 (US3-4).

## Job tab — `GET <job URL>/shareLinks/`

`Item.CONFIGURE`. Lists live links for all builds of the job, with revoke (FR-049). `api/json` is the same
shape as the build list, with an added `build` number.

## Administration — `/manage/shareLinks/`

`Jenkins.ADMINISTER`.

| Method | Path | Purpose |
|---|---|---|
| GET | `` | Settings form + controller-wide list. Query: `job=<substring>`, `sharer=<user id>`, `expiresWithinDays=<n>`, `state=live|gone`, paging `start`/`size`. |
| POST | `configure` | Save `ShareLinksConfiguration` (FR-055). Lowering `maxLifetimeDays` clamps existing links (FR-022). |
| POST | `revoke` | Body `{"refs":["…","…"]}` → `{"revoked":n}` (bulk, FR-050). |
| GET | `api/json` | Same list as the page, honouring filters. |

## Job configuration

`ShareLinksJobProperty` appears in the job config form as the checkbox **Don't allow sharing builds of this
job**. It is saved through the normal `configSubmit` (`Item.CONFIGURE`), and is also settable via `config.xml`
and Job DSL/JCasC (FR-056).
