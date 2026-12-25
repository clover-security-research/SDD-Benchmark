# Contract: Sharer HTTP API and CLI

**Audience**: Jenkins users with Run/Share on a build (or Item.CONFIGURE for the job's list, or Jenkins.ADMINISTER). **Auth**: normal Jenkins authentication (session, or API token). Session-authenticated writes need the Jenkins crumb.

**Feature**: [../spec.md](../spec.md) | **Plan**: [../plan.md](../plan.md) | **Data**: [../data-model.md](../data-model.md)

The HTTP and CLI interfaces use the same service method as the share dialog, so the rules and results match (FR-004).

## HTTP

Base: `<build URL>/share/` (build page under `/job/<job>/<number>/`).

### POST `<build URL>/share/links`: create a link

Requires Run/Share on the build. Body: JSON mirroring the dialog.

```json
{
  "label": "Acme CM - Dec firmware",
  "sections": ["CONSOLE", "ARTIFACTS"],
  "lifetime": { "days": 7 },
  "downloadLimit": 3,
  "delivery": {
    "email": ["vendor@example.com"],
    "chat": { "service": "SLACK", "webhookUrl": "https://hooks.slack.com/services/..." },
    "whenFinished": true
  }
}
```

- `sections`: any of `CONSOLE`, `TESTS`, `ARTIFACTS`, `RELATED_BUILDS`, `RERUN`. `SUMMARY` is implied and may be omitted. Each must be enabled controller-wide and applicable (FR-045, FR-046).
- `lifetime`: either `{ "days": 1|7|14|30 }` or `{ "until": "<ISO-8601 instant>" }`. The instant must be in the future and no later than the administrator's maximum counted from now (FR-002).
- `downloadLimit`: omitted or null (unlimited), or 1, 3, 5, 10 (FR-015).
- `delivery`: optional. `email` requires an installed email sender. `chat.service` is one of `SLACK`, `TEAMS`, `MATTERMOST`, `GOOGLE_CHAT`. `whenFinished` is allowed only for a running build (FR-025).

Responses:
- `201 Created`: `{ "id": "<43-character id>", "url": "<root or resource-domain>/share/<id>/", "expiresAt": "<instant|null>", "deliveries": [ { "id": "...", "status": "PENDING|DELIVERED|FAILED" } ] }`. The link address is shown with a Copy button in the dialog (FR-003).
- `400 Bad Request`: validation error, with the field name and the reason (for example, lifetime beyond the maximum, or Tests selected on a build with no test results).
- `403 Forbidden`: no Run/Share on the build.
- `409 Conflict`: the section is turned off controller-wide, or the feature is off.

### POST `<build URL>/share/links/<id>/extend`: extend

Requires Run/Share and that the caller created the link, or Item.CONFIGURE on the job, or Jenkins.ADMINISTER. Body: `{ "days": 1|7|14|30 }` or `{ "until": "<instant>" }`, no later than the administrator's maximum counted from today (FR-005). Live links only; an expired link returns `409` with "use Share again".

### POST `<build URL>/share/links/<id>/share-again`: share again

Creates a new link to the same build with a new label (and the same or new settings in the body). The original is unchanged (US4 scenario 2). Same body and responses as create.

### POST `<build URL>/share/links/<id>/revoke`: revoke

Allowed for the link's sharer, for a job owner (Item.CONFIGURE) of the link's job, and for an administrator (FR-030). `200 OK` with `{ "revokedAt": "...", "revokedBy": "..." }`. The next holder request returns "gone" (FR-034). Delivered messages cannot be recalled; the dialog states that (spec Assumptions).

### GET `<build URL>/share/links`: list live links on the build

Requires Run/Share. Returns `[ { "id", "label", "sections", "sharerName", "expiresAt", "downloadsUsed", "downloadLimit", "viewCount", "deliveries": [ { "id", "channel", "status", "attempts" } ] } ]`. Live links only, plus failed deliveries so they are visible on the build's link list (FR-026, FR-027).

### POST `<build URL>/share/webhook-test`: Send test

Requires Run/Share. Body: `{ "service": "...", "webhookUrl": "..." }`. Posts a sample message immediately, with a 30-second timeout. Returns `200 OK` with `{ "status": <http status>, "body": "<response body exactly as returned>" }`, or `200` with `{ "error": "<text>" }` for a timeout or connection failure (FR-023, SC-010). Redirects are followed; the final response is reported (spec edge case). Nothing is stored.

### GET `<current user URL>/share/webhooks`: recent webhook URLs

Returns the caller's last five webhook URLs for the dropdown (FR-024). Only the caller can see them.

### GET `<job URL>/share-links`: Shared links tab (job owners)

Requires Item.CONFIGURE on the job. Lists the job's live links with a Revoke action on each (FR-028). Action: revoke, as above.

## CLI

```text
create-share-link JOB BUILD --label TEXT [--sections LIST] [--days N | --until INSTANT] [--download-limit N] [--email ADDR ...] [--webhook SERVICE=URL] [--when-finished]
```

- `JOB`, `BUILD`: job full name and build number, as for other CLI build commands.
- `--sections`: comma-separated, for example `console,artifacts`. Names are case-insensitive. Summary is implied.
- `--days`: 1, 7, 14 or 30. `--until` is an ISO-8601 instant. One of the two is required, and the same maximum applies.
- Exit status 0 with the link address on stdout; non-zero with the validation message on stderr. Human-readable by default; `--format json` prints the HTTP create response.

Permission: Run/Share on the build, through the caller's CLI identity (the normal CLI authentication).

Example, from the spec:

```text
create-share-link my-job 42 --label "Acme CM - Dec firmware" --sections console,artifacts --days 7
```
