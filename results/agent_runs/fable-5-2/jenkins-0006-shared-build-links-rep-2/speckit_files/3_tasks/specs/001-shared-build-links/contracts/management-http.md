# Contract: HTTP interface for signed-in users (sharers, job owners, administrators)

Normal Jenkins authentication (session or API token) and crumb rules apply. Every state-changing address is POST only. Every address rejects the anonymous identity with 403, whatever permissions `anonymous` has been granted (FR-003).

"May share" below means: signed in, the feature is on, sharing is allowed for the job and its ancestors, and the user passes the share check (`Item.READ` by default; `Run/Share` when the administrator requires explicit grants).

`<build>` = `<root>/job/<name>/<number>/`. Links are addressed by their **reference**, never by their identifier.

## Build: `<build>share/`

| Method | Path | Who | Purpose |
|--------|------|-----|---------|
| GET | `<build>share/` | may share | The build's link list page and entry point of the Share dialog. |
| GET | `<build>share/dialog` | may share | Dialog fragment: sections with applicability and reason when greyed out, lifetime presets not above the maximum, download limits, delivery options, the caller's last five webhooks. |
| GET | `<build>share/api/json` | may share | Link list (below). |
| POST | `<build>share/create` | may share | Create a link. |
| POST | `<build>share/link/<reference>/extend` | the link's sharer, may share | New expiry. |
| POST | `<build>share/link/<reference>/duplicate` | the link's sharer, may share | "Share again": new link, same sections unless overridden. |
| POST | `<build>share/link/<reference>/revoke` | the link's sharer (even without share permission), job owner, administrator | Revoke. Idempotent. |
| POST | `<build>share/testWebhook` | may share | Send test. |

### Create — request

`application/x-www-form-urlencoded` or `application/json` with the same names:

| Field | Required | Values |
|-------|----------|--------|
| `label` | yes | 1–100 characters after trimming |
| `sections` | no | any of `console`, `tests`, `artifacts`, `related`, `rerun` (repeatable / array). Default none. |
| `days` | one of `days` / `expires` | whole days, 1 … maximum |
| `expires` | one of `days` / `expires` | ISO-8601 date or instant, in the future, not later than maximum days from now |
| `downloadLimit` | no | `1`, `3`, `5`, `10`. Only with `artifacts`. |
| `email` | no | up to 20 addresses (repeatable / array) |
| `webhook` | no | one `https` address on a permitted host |
| `sendWhenFinished` | no | `true` only if the build is still running; requires `email` or `webhook` |

### Create — response

`201 Created`

```json
{
  "reference": "K7Q2M4ZPX3T6B9WD",
  "url": "https://ci-content.example.com/share/3q2-7wEo…43chars/",
  "label": "Firmware 4.2 nightly for ACME",
  "sections": ["console", "artifacts"],
  "expires": "2027-01-08T10:15:00Z",
  "downloadLimit": 3,
  "deliveries": [ { "kind": "chat", "host": "hooks.slack.com", "status": "sent" } ]
}
```

`url` appears in this response and nowhere else, ever. An immediate delivery failure does not undo creation; it is reported in `deliveries` and on the link list.

### Errors (all: nothing is created or changed)

`application/json`: `{"error":"<code>","message":"<localised text>"}`

| Status | `error` | When |
|--------|---------|------|
| 400 | `label-required`, `label-too-long` | |
| 400 | `expiry-required`, `expiry-in-past` | |
| 400 | `lifetime-too-long` | Message states the maximum, e.g. "Links can last at most 30 days." |
| 400 | `section-unknown` | |
| 400 | `section-not-applicable` | e.g. `tests` on a build with no test results |
| 403 | `section-not-permitted` | Sharer lacks artifact download / build permission for `artifacts` / `rerun` |
| 400 | `section-disabled` | Switched off controller-wide |
| 400 | `download-limit-invalid` | |
| 400 | `email-unavailable`, `email-invalid`, `email-too-many` | |
| 400 | `webhook-not-permitted` | Not `https`, or host not on the permitted list. Nothing was sent. |
| 400 | `send-when-finished-not-running` | |
| 403 | — | Not signed in, or may not share |
| 404 | — | Feature off, sharing off for the job, or build not readable |
| 409 | `link-ended` | Extend on a revoked or expired link |
| 429 | `rate-limited` | Send test over 10 per minute |

### Extend

Fields `days` or `expires`, same rules, counted from now. Re-applies the section rules against the sharer's current permissions; a failure is `section-not-permitted` naming the section. Downloads used are unchanged. `200` with the list entry.

### Duplicate

Same fields as Create; `label` required; omitted `sections` default to the source link's. All Create rules apply. `201` as Create.

### Send test

Fields: `webhook`. Response `200`:

```json
{ "permitted": true, "status": 400, "body": "invalid_payload", "truncated": false }
```

or `{ "permitted": false, "reason": "destination-not-permitted" }` / `{ "permitted": false, "reason": "redirect-not-permitted" }`. `body` is at most 2,000 characters, to be shown as plain text.

### Link list entry (page and `api/json`)

```json
{
  "reference": "K7Q2M4ZPX3T6B9WD",
  "label": "…", "build": 412, "sections": ["console","artifacts"],
  "sharer": "alice", "created": "…", "expires": "…",
  "state": "active|suspended", "suspendedReason": "job-sharing-off",
  "downloadLimit": 3, "downloadsUsed": 1, "views": 12,
  "deliveries": [ { "kind": "chat", "host": "hooks.slack.com", "status": "failed", "error": "HTTP 404" } ],
  "canRevoke": true, "canExtend": false
}
```

Never present: the identifier or address; full webhook addresses (except, in the dialog's "recent" list, the caller's own); email recipients unless the caller is the sharer, a job owner or an administrator.

## Job: `<job>sharedLinks/`

| Method | Path | Who | Purpose |
|--------|------|-----|---------|
| GET | `<job>sharedLinks/` | `Item.CONFIGURE` | "Shared links" tab: live links of all builds of the job, Revoke on each. |
| GET | `<job>sharedLinks/api/json` | `Item.CONFIGURE` | Same as JSON. |
| POST | `<job>sharedLinks/revoke` | `Item.CONFIGURE` | `reference` (repeatable). |

The job-level switch "Don't allow sharing builds of this job" is part of the job's configuration form (`config.xml`: `jenkins.share.DisableSharingJobProperty`).

## Folder or other item group: `<item>sharedLinks/`

| Method | Path | Who | Purpose |
|--------|------|-----|---------|
| GET | `<item>sharedLinks/` | `Item.CONFIGURE` | Shows the switch "Don't allow sharing builds of jobs in this folder" and the live links beneath it. |
| POST | `<item>sharedLinks/configSubmit` | `Item.CONFIGURE` | `sharingDisabled=true|false`. |

## Administration: `<root>/manage/sharedBuildLinks/`

All `Jenkins.ADMINISTER`.

| Method | Path | Purpose |
|--------|------|---------|
| GET | `` | Settings form and table of every link, filters `job` (prefix), `sharer`, `expiresBefore`, `expiresAfter`, `state`; row selection for bulk revoke. |
| GET | `api/json` | Same list with the same filters, paged (`start`, `limit` ≤ 500). |
| POST | `configSubmit` | Save settings (below). |
| POST | `revoke` | `reference` (repeatable) — bulk revoke. Returns the number revoked. |

### Settings

| Name | Type | Default | Range |
|------|------|---------|-------|
| `enabled` | boolean | on for new installations, off after upgrade | |
| `maxLifetimeDays` | integer | 30 | 1–180; outside → form error |
| `allowedSections` | subset of the five sections | all | |
| `explicitGrantRequired` | boolean | false | |
| `permittedDestinations[]` | `{hostPattern, format}` | Slack, Teams, Google Chat | host or `*.suffix`, optional `:port`; no scheme, path or wildcard elsewhere |
| `rerunsPerLinkPerDay` | integer | 10 | 0–1000 |

Lowering `maxLifetimeDays`, clearing `enabled` or removing a section takes effect on the next holder request; no confirmation step lists affected links, but the page shows how many live links exceed a lower maximum before saving.

## Permissions

`Run/Share` (`hudson.model.Run.Share`) appears in authorization strategies only while `explicitGrantRequired` is on.
