# Contract: Sharer, Job Owner, Administrator and CLI Interface

**Audience**: authenticated Jenkins users. **Credential**: the normal Jenkins session or API token, with the usual crumb for POST (except where stated). These routes never accept an anonymous caller for changes (research.md Decision 5).

## Permission summary

| Action | Who may do it |
|--------|---------------|
| See the Share action and the live links of a build | Users with Run/Share on the build (FR-001, FR-035) |
| Create a link, share again | Users with Run/Share on the build, authenticated (FR-001, FR-007) |
| Extend a link | Its creator, while they still have Run/Share on the build (FR-006, spec edge case) |
| Revoke a link | Its creator (FR-038); a user with Job/Configure on the job (FR-038, FR-036); an administrator (FR-038) |
| Open the job's Shared links tab | Job owners, that is users with Job/Configure (FR-036) |
| Open the administration page | Overall/Administer only (FR-037, US4 scenario 4) |
| Change feature settings, maximum lifetime, section availability | Overall/Administer (FR-047) |
| Turn sharing off for a job or folder | Job/Configure on the job or folder (FR-046) |

Anonymous users can open links but cannot create, extend, share again or revoke them, even when Job/Read is granted to anonymous (research.md Decision 5). Requests from anonymous users for these actions are refused with 403.

Permission checks happen on the server for each request. Hiding a button is never the only control (US5 scenario 5, US8 scenario 3).

## Build page

| Method | Path | Permission | Purpose |
|--------|------|------------|---------|
| GET | `<build URL>/share-links/` | Run/Share | Dialog and list of live links on this build: label, sections, sharer, expiry, downloads used (FR-035). Greys out sections that do not apply to the build with a one-line explanation (FR-004). |
| POST | `<build URL>/share-links/create` | Run/Share | Create a link (FR-002, FR-003). Body fields below. Returns 201 with the link URL and the Copy control payload (FR-003). |
| POST | `<build URL>/share-links/<id>/extend` | creator with Run/Share, or Job/Configure, or Overall/Administer | Move expiry later, up to the maximum counted from today (FR-006, FR-049). |
| POST | `<build URL>/share-links/<id>/revoke` | creator, or Job/Configure, or Overall/Administer | Revoke (FR-038, FR-039). Records who revoked and when. |
| POST | `<build URL>/share-links/<id>/deliver` | Run/Share | Send by email or chat (FR-028, FR-029, FR-032). |
| POST | `<build URL>/share-links/webhook/test` | Run/Share | Send test message to a webhook and return the service's status and body unchanged (FR-030, SC-008). |
| GET | `<build URL>/share-links/recent-destinations` | Run/Share, own user only | The user's five most recent webhook URLs (FR-031, FR-054). |

### Create request fields

| Field | Required | Rules |
|-------|----------|-------|
| `label` | yes | Non-blank, up to 200 characters (data-model.md). |
| `sections` | yes | Any of `CONSOLE`, `TESTS`, `ARTIFACTS`, `RELATED_BUILDS`, `RERUN`. Summary is always included. Each must be allowed controller-wide and must apply to the build. A section that does not apply is refused with an error naming it (FR-005, spec Assumptions). |
| `lifetimeDays` or `expiresAt` | yes | One of 1, 7, 14, 30 days, or a custom expiry date. Must not exceed the maximum from creation (FR-002, FR-049). |
| `downloadLimit` | no | One of 1, 3, 5, 10. Only with `ARTIFACTS`. Default unlimited (FR-020). |
| `delivery` | no | `none` (default), `email` with `recipients`, `chat` with `webhookUrl` and `service`, and `sendWhenFinished` for running builds (FR-032). |

### Create response (success)

```json
{
  "id": "string (256-bit, URL-safe)",
  "url": "<root URL>/share/<id>/",
  "label": "string",
  "sections": ["CONSOLE", "ARTIFACTS"],
  "expiresAt": "ISO-8601 or null when kept forever",
  "downloadLimit": 3,
  "delivery": { "status": "NONE | WAITING | PENDING | SENT | FAILED", "message": "string" }
}
```

### Create errors

| Condition | Status | Body |
|-----------|--------|------|
| Not authenticated, or no Run/Share | 403 | Standard Jenkins denial. The Share action is not offered (US1 scenario 3). |
| Feature off | 403 | Feature is turned off by an administrator. |
| Section not applicable to the build | 400 | Error naming the section (FR-005). |
| Section off controller-wide | 400 | Error naming the section. |
| Lifetime above maximum | 400 | Error stating the maximum (FR-049). |
| Mail not configured (email delivery) | 200 with `delivery.status` = `FAILED` and message "Mail is not configured on this controller." | Dialog says so; never reports success (FR-028). |

## Job

| Method | Path | Permission | Purpose |
|--------|------|------------|---------|
| GET | `<job URL>/shared-links/` | Job/Configure | "Shared links" tab: all live links for the job, with label, sharer, sections, expiry, downloads used, and a Revoke action on each (FR-036, US8 scenario 4). |
| POST | `<job URL>/shared-links/<id>/revoke` | Job/Configure | Revoke a link for this job (FR-038). |
| Job configuration | (existing job config form) | Job/Configure | Sharing on or off for the job (FR-046). |

Folder sharing is set in the folder configuration, with the same meaning for every job under it (FR-046).

## Administration

| Method | Path | Permission | Purpose |
|--------|------|------------|---------|
| GET | `/manage/share-links/` | Overall/Administer | List every link on the controller, filter by job, sharer and expiry (FR-037). |
| POST | `/manage/share-links/revoke` | Overall/Administer | Bulk revoke the selected link IDs (FR-037, US4 scenario 3). |
| Global configuration section | (existing global config form) | Overall/Administer | Enable or disable the feature; maximum lifetime 1 to 180 days, default 30 (FR-047); per-section availability, all on by default (FR-047); Run/Share implied by Job/Read on or off (FR-045). |

## Command-line interface

Two CLI commands, following the core CLI command model. Both accept the same fields as the dialog (FR-005) and use the same permission checks as the REST routes.

### `create-share-link`

```text
java -jar jenkins-cli.jar -s <url> create-share-link JOB NUMBER \
  --label "Vendor drop" \
  --sections CONSOLE,ARTIFACTS \
  --lifetime-days 7 \
  --download-limit 3
```

- Standard output: the link URL on one line, followed by `expiresAt` on the next line.
- Exit code 0 on success; non-zero with the reason on stderr for refusals (FR-005, errors name the section).
- Delivery options (`--email`, `--webhook-url`, `--service`, `--send-when-finished`) follow the same rules as the create request.

### `revoke-share-link`

```text
java -jar jenkins-cli.jar -s <url> revoke-share-link LINK-ID
```

- Same permission as the REST revoke route.
- Exit code 0 when revoked, 1 when the link is not found or the user may not revoke it.

## Audit and logging

Every create, extend, revoke and delivery writes an INFO log line with link ID, job, build, sharer and sections, and publishes a `ShareLinkEvent` (FR-055). Views and downloads are counted per link and logged at FINE (FR-056).
