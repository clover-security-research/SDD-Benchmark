# Contract: Move Bundle Format

**Feature**: [../spec.md](../spec.md) | **Plan**: [../plan.md](../plan.md) | **Data model**: [../data-model.md](../data-model.md)

This is the file format that a bundle export writes and an import reads. It is the only interface between instances of different versions, so it is versioned per file. Bundles are not public API (FR-057).

## Container

- A zip archive (a single file, `.cdbundle.zip` extension is not required; the file name is `account-move-<username>-<YYYYMMDD>.zip`).
- Entries are relative paths only. Absolute paths, `..` segments, backslashes that resolve outside the root, and symbolic-link entries are refused (FR-012).
- Limits enforced by the reader before parsing: compressed size ≤ configured max (default 200 MB, FR-054); decompressed size ≤ 1 GB; compression ratio ≤ 100:1 per entry; entries ≤ 10,000.

## Layout

```text
manifest.json          required
profile.json           required  (profile fields, no secrets)
schedules.json         optional  (schedules with availability, overrides, travel, out-of-office)
event-types.json       optional  (event types with locations, booking fields, limits, per-app settings, translations, image references)
apps.json              optional  (installed apps, credentials, selected and destination calendars)
bookings.json          optional  (bookings the user organizes, attendees, answers, references)
webhooks.json          optional  (webhook subscriptions)
images/<name>          optional  (image bytes referenced by event-types.json and profile.json)
```

A missing optional file skips its step and writes a `SKIPPED` step row with a warning (spec edge case). `manifest.json` lists the counts per file; the reader checks them against the parsed arrays (mismatch is a validation failure).

## Common rules

- Every JSON file has `"schemaVersion": <int>`. The reader supports the current and previous major versions; an unknown newer version refuses that file only.
- Identifiers from the source instance (`id`, `uid`, `slug` where noted) are strings in the JSON. They are used only for matching inside the bundle (FR-017).
- Timestamps are ISO 8601 in UTC (`Z`).
- Fields the reader does not know are kept in `unknownFields` for the report and are otherwise ignored (FR-014).
- **Never present**: password hashes, two-factor secrets, backup codes (FR-003). If a bundle contains them, they are dropped and listed under `unknownFields` with the reason `"forbidden"`.

## manifest.json

```json
{
  "schemaVersion": 1,
  "format": "cal-diy-move-bundle",
  "exportedAt": "2026-12-24T10:00:00Z",
  "source": { "instanceHost": "old.example.org", "product": "cal-diy" },
  "exportedBy": { "username": "alex", "email": "alex@example.org" },
  "counts": { "profile": 1, "schedules": 2, "eventTypes": 5, "apps": 3, "bookings": 120, "webhooks": 1, "images": 2 }
}
```

`exportedBy.email` is informational. Sign-up and admin imports use `profile.json` for the account email.

## profile.json

```json
{
  "schemaVersion": 1,
  "name": "Alex Example",
  "email": "alex@example.org",
  "emailVerified": true,
  "username": "alex",
  "timeZone": "Europe/London",
  "locale": "en",
  "brandColor": "#111111",
  "bookerLayout": "month_view",
  "role": "ADMIN",
  "locked": false,
  "avatarImage": "images/avatar-1.png",
  "bannerImage": null
}
```

- `emailVerified` is informational and is never trusted on sign-up (FR-036).
- `role` and `locked` are used only by admin import (FR-040). Sign-up ignores them (FR-037).
- Booking-page settings (`bookerLayout`, `brandColor` and similar) follow the profile rules (FR-016, FR-018).

## schedules.json

```json
{
  "schemaVersion": 1,
  "schedules": [
    {
      "id": "s1",
      "name": "Working hours",
      "timeZone": "Europe/London",
      "availability": [ { "days": [1,2,3,4,5], "startTime": "09:00", "endTime": "17:00" } ],
      "dateOverrides": [ { "date": "2027-01-01", "startTime": null, "endTime": null } ],
      "isDefault": true
    }
  ],
  "travelSchedules": [ { "timeZone": "America/New_York", "startDate": "2027-03-01", "endDate": "2027-03-08" } ],
  "outOfOffice": [ { "start": "2027-04-01T00:00:00Z", "end": "2027-04-05T00:00:00Z", "reason": null } ]
}
```

## event-types.json

```json
{
  "schemaVersion": 1,
  "eventTypes": [
    {
      "id": "e1",
      "slug": "30min",
      "title": "30 minute call",
      "description": "...",
      "lengthInMinutes": 30,
      "scheduleId": "s1",
      "locations": [ { "type": "integrations:daily" } ],
      "bookingFields": [ { "name": "notes", "type": "textarea", "required": false } ],
      "limits": { "beforeBufferTime": 0, "afterBufferTime": 0, "minimumBookingNotice": 120 },
      "appSettings": { "stripe": { "price": 1000, "currency": "gbp" } },
      "translations": { "de": { "title": "..." } },
      "imageRef": "images/e1-cover.png",
      "hidden": false
    }
  ]
}
```

Rules: `slug` is unique in the bundle (FR-019). `scheduleId` must reference a schedule in the same bundle or be null (the import uses the default schedule then). `appSettings` only for apps that are enabled on the target (FR-028).

## apps.json

```json
{
  "schemaVersion": 1,
  "apps": [
    {
      "id": "a1",
      "appSlug": "google-calendar",
      "category": "calendar",
      "credentials": [ { "id": "c1", "key": { "...": "app-specific, plaintext in bundle" }, "invalid": false } ],
      "selectedCalendars": [ { "credentialId": "c1", "externalId": "primary", "integration": "google_calendar" } ],
      "destinationCalendar": { "credentialId": "c1", "externalId": "primary", "integration": "google_calendar" }
    }
  ]
}
```

Security: `credentials[].key` is a secret. It is decrypted from the source instance at export and re-encrypted at import. It is never written to a report, log or response other than the owner's own settings (FR-027, FR-055). The bundle file itself is stored encrypted at rest on the source instance. See research.md section 8 for the open risk.

## bookings.json

```json
{
  "schemaVersion": 1,
  "bookings": [
    {
      "id": "b1",
      "uid": "9f2c1a7e-...-bookinguid",
      "title": "Intro call",
      "status": "accepted",
      "startTime": "2027-01-10T10:00:00Z",
      "endTime": "2027-01-10T10:30:00Z",
      "eventTypeSlug": "30min",
      "location": "https://daily.example/...",
      "responses": { "name": "Sam", "email": "sam@example.org", "notes": "..." },
      "attendees": [ { "name": "Sam", "email": "sam@example.org", "timeZone": "Europe/London" } ],
      "references": [ { "type": "daily_video", "uid": "...", "meetingId": "...", "credentialId": "c1" } ],
      "cancellationReason": null,
      "metadata": {}
    }
  ]
}
```

Scope: only bookings the exporting user organizes; past and cancelled bookings older than 24 months are excluded (spec FR-002, edge cases). `uid` is the match key (FR-022). `eventTypeSlug` matches event types in the bundle; a missing slug leaves the booking without an event type and writes a warning.

## webhooks.json

```json
{
  "schemaVersion": 1,
  "webhooks": [
    { "id": "w1", "subscriberUrl": "https://old.example.org/hook", "eventTriggers": ["BOOKING_CREATED"], "active": true, "secret": null }
  ]
}
```

Import always writes `active = false` (FR-021). `secret` is not imported (it is a credential); it is listed as `unknownFields` with reason `"credential-not-imported"` if present.

## Images

`images/<name>` are the bytes of images referenced from JSON (`avatarImage`, `bannerImage`, `imageRef`). On export, each image is copied into the bundle from the source storage. On import, a bundle image is stored on the target and the reference is rewritten to the target URL (FR-029). A referenced file that is missing from the zip yields a warning and an empty field (spec edge case). A bundle may instead carry an absolute `https://` URL: the importer then downloads it through `SafeFetch`, applies FR-030 on failure, and never leaves an old-instance URL in the imported account (FR-029).

## Errors the reader returns

Each error names the file and the reason, for example `schedules.json: schemaVersion 3 is newer than supported (1)`. The import is refused before any write when `manifest.json` is missing, the zip is corrupt, a path is unsafe, a limit is exceeded, or a required file fails validation (FR-012).
