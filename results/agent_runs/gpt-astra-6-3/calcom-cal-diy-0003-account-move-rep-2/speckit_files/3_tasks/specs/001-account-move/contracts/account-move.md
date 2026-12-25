# Account Move v1 contracts

## Portable archive

A .calmove file is a ZIP of exactly these root UTF-8 JSON entries. Require unique names and stable string IDs within each collection, UTC ISO instants, valid IANA zones, known enums, ordered intervals and typed nested settings. Validate nested references within the source namespace. Reject unsupported versions, duplicate entries, paths, links, corrupt data, excessive expansion, nesting or record sizes before review. Enforce actual streamed byte counts and a separate configured expansion budget. Never extract to caller paths.

| Entry | Required shape |
|---|---|
| manifest.json | Object with version 1, sourceOrigin, exportedAt, sourceUserId and counts keyed by data filename |
| profile.json | Object with id matching manifest, email, verified flag, name, username, role, locked, timeZone, locale, booking-page preferences and nullable absolute image URLs |
| schedules.json | Object containing schedules with rules and date overrides, defaultScheduleId, travelSchedules and outOfOffice arrays |
| event-types.json | Array of personal types with id, slug, scheduleId, translations, locations, booking fields, limits, app settings, metadata and image URLs |
| apps.json | Object with connections (id, type, appId, protected envelope or reconnect marker), wrapped data key when needed, selected calendars and nullable destination with connection IDs |
| bookings.json | Array with id, uid, status, startTime, endTime, nullable eventTypeId, series and link fields, attendees, answers, external references and calendar IDs |
| webhooks.json | Array with id, nullable eventTypeId, subscriberUrl, triggers and nullable payload template |

Use actual validated counts. Accept edited or empty booking and event arrays despite stale counts. Warn on omitted associations. Strip nonportable secrets from metadata and settings. Exclude passwords, MFA and recovery material, API keys, OAuth clients and delivery history. Cal.com conversion emits the same shape with empty unsupported collections and reconnect guidance.

## Web operations

Proposed internal tRPC procedures under accountMove use strict inputs, same-origin mutation protection, rate limits and server-derived principals. Use streaming Next handlers for binary data and temporary key conversion. No public management API.

- **createExport / currentExport / deleteExport** derive owner from session. Return generation, state, expiry, byte size and safe failure details. Only the creator sees the one-time transfer code. Ready owners can download or copy a reusable link after a sensitive-data warning. Replacement synchronously revokes the prior generation and removes its artifact. Email readiness once.
- **GET /api/account-move/download/[token]** accepts a random bearer without cookies. Verify digest, generation, expiry and flag on every read. Return private no-store ZIP attachment or generic unavailable response (410 for expired links). Suppress path logging and referrers.
- **prepare** takes exactly one streamed upload, protected link or active Cal.com conversion plus optional transfer code. Signup uses a short-lived secure HttpOnly session bound to one preview. Cal.com requires login, defaults to https://api.cal.com/v2 and accepts a policy-approved base. Never persist the key or code. Stage reprotected connection material with input expiry.
- **preview / cancel / confirm** use import ID and revision. Show proposed creates, updates, skips, conflicts, exact names and warnings by stage. Cancel has no domain effects. Confirm consumes the reviewed revision once and returns a job ID. Signup collects password through the existing signup boundary at confirmation. Validate registration, uniqueness and password again, hash immediately, never queue plaintext. Create regular unlocked users only. Existing emails lead to Settings sign-in. Verify normally unless trusted proof succeeds. Open Bookings after successful signup move with authorized session.
- **batchPrepare / batchConfirm** require instance admin and accept a list of staged uploads and links. Review each profile and explicitly approve role and lock per row. Reserve first valid normalized email in submission order. Report duplicates, existing emails and malformed entries independently. Send the existing set-password message once per created user. Password setup cannot clear lock.
- **report / history / rerun** restrict to initiator or instance admin, with instance-wide pagination admin-only. Return path, sanitized upload label or masked origin, state, attempts and per-stage created, updated, skipped, failures, warnings and next actions. No foreign owner details. Retry takes one import ID and optional replacement, never a target. Recheck original authority, source identity and target binding. Require replacement for expired, revoked or replaced links and fresh keys for renewed conversion. Revalidate changed data through preview.
- **Verification** uses an optional authenticated source approval screen. Return a short-lived signed assertion over issuer, subject, verified normalized email, audience, expiry and nonce to the bound destination session. Verify against configured trust keys and consume once. Reject untrusted claims as verification evidence.

## Transport and failures

Default upload and link limit 200 MB. Remote responses additionally cap at 200 MB even if configured higher. Count decoded bytes too. Apply a 60-second deadline per request and at most five manual redirects. Validate scheme, port, hostname and all resolved addresses per hop, pin the approved address and verify peer. Deny internal networks by default, permit explicitly authorized private HTTP origins only under operator policy. Never forward authorization across origins. Reject userinfo and ambient cookies. Validate image format and dimensions, re-encode raster content locally.

Distinguish disabled, denied, expired, login HTML, too large, unsupported, malformed, stale review and provider failure. Show failing operation, HTTP status if available and at most the first 1 KB of safe redacted plain text. Omit uncertain bodies, HTML, tokens and URLs. Never log request bodies or bearer paths.
