# Contract: Move Bundle Format v1 (`.calmove`)

**Owner**: `packages/features/account-move/bundle/` (Zod schemas are the source of truth; this document mirrors them)
**Consumers**: export builder (Cal.diy), importer (Cal.diy), Cal.com converter, humans editing bundles by hand

## Container

- A ZIP archive (deflate or store). The file extension is `.calmove` and the media type `application/zip`.
- **Exactly** these flat entry names are allowed; any other entry rejects the archive:
  `manifest.json` (required), `profile.json`, `schedules.json`, `event-types.json`, `apps.json`, `bookings.json`, `webhooks.json`. All sections except the manifest are optional (hand-edited bundles; FR-006, FR-021).
- No directories, no path separators, no `..`, no ZIP encryption, no nested archives, and at most 16 entries.
- Per-entry decompressed size must be ≤ 64 MB, and total decompressed size ≤ `ACCOUNT_MOVE_MAX_BUNDLE_MB`. Both limits are checked while streaming.
- All files are UTF-8 JSON. `bookings.json` may be large; the reader parses it with a streaming JSON array parser, so memory use is bounded per item.

## `manifest.json`

```json
{
  "formatVersion": 1,
  "kind": "cal.diy/account-move",
  "sourceInstance": "https://cal.old-clinic.example",
  "exportedAt": "2027-01-20T09:12:44.000Z",
  "sourceUserId": "1234",
  "generator": { "name": "cal.diy", "version": "6.4.0" },
  "counts": { "schedules": 2, "eventTypes": 7, "apps": 3, "bookings": 1840, "webhooks": 1 }
}
```

- An unknown `formatVersion` rejects the archive with the error `unsupported_format_version`.
- `generator.name` is `"cal.com-converter"` for bundles made by the Cal.com import.

## `profile.json`

```json
{
  "name": "Dr. Ana Ruiz", "email": "ana@clinic.example", "username": "ana",
  "bio": "…", "timeZone": "Europe/Madrid", "weekStart": "Monday", "timeFormat": 24, "locale": "es",
  "theme": null, "appTheme": "dark", "brandColor": "#1e40af", "darkBrandColor": "#93c5fd",
  "hideBranding": false, "allowDynamicBooking": true, "allowSEOIndexing": true,
  "receiveMonthlyDigestEmail": true, "requiresBookerEmailVerification": false,
  "defaultScheduleSourceId": "88",
  "avatarUrl": "https://cal.old-clinic.example/api/avatar/5c1d….png",
  "bannerUrl": null,
  "bookingPage": { "defaultBookerLayouts": null },
  "source": { "role": "ADMIN", "locked": false }
}
```

- `source` is **informational**. It is shown only in the Admin import preview and never applied automatically (FR-042).
- Image addresses are absolute. The exporter turns relative `/api/avatar/…` paths into absolute ones using the old instance's `WEBAPP_URL`.
- Any field not listed here is ignored on import. Known privileged names (see data-model §3) are reported in `ignoredFields`.

## `schedules.json`

```json
{ "items": [ {
    "sourceId": "88", "name": "Clinic hours", "timeZone": "Europe/Madrid",
    "availability": [ { "days": [1,2,3,4,5], "startTime": "09:00", "endTime": "17:00" },
                      { "date": "2027-02-14", "startTime": "10:00", "endTime": "12:00" } ]
  } ],
  "travelSchedules": [ { "timeZone": "America/New_York", "startDate": "2027-03-01", "endDate": "2027-03-10", "prevTimeZone": "Europe/Madrid" } ],
  "outOfOffice": [ { "start": "2027-04-01T00:00:00Z", "end": "2027-04-08T00:00:00Z", "notes": "Holiday", "showNotePublicly": false } ]
}
```

Times are wall-clock `HH:mm` in the schedule's time zone. A `date` entry is a date override.

## `event-types.json`

```json
{ "items": [ {
    "sourceId": "501", "slug": "consultation", "title": "Consultation", "description": "…",
    "length": 30, "hidden": false, "position": 0,
    "locations": [ { "type": "integrations:zoom" } ],
    "bookingFields": [ /* existing eventTypeBookingFields schema */ ],
    "scheduleSourceId": "88",
    "requiresConfirmation": false, "minimumBookingNotice": 120, "beforeEventBuffer": 0, "afterEventBuffer": 10,
    "periodType": "ROLLING", "periodDays": 30, "periodCountCalendarDays": true,
    "bookingLimits": null, "durationLimits": null, "seatsPerTimeSlot": null,
    "recurringEvent": null, "eventName": null, "successRedirectUrl": null, "slotInterval": null,
    "metadata": { "apps": { "stripe": { "enabled": true, "price": 5000, "currency": "eur", "credentialSourceId": "77" } } },
    "imageUrls": { "ogImage": null },
    "translations": [ { "field": "TITLE", "sourceLocale": "en", "targetLocale": "es", "translatedText": "Consulta" } ]
  } ] }
```

- The exporter emits only event types owned personally by the user (FR-010).
- `metadata.apps.*.credentialSourceId` is re-pointed on import to the credential re-created from `apps.json` with that `sourceId`. If no such credential exists, the per-app setting is dropped and a warning is added (FR-024).
- Event-type fields reuse the existing `EventTypeMetaDataSchema`, `eventTypeBookingFields`, `eventTypeLocations` and `intervalLimitsType` Zod schemas from `@calcom/prisma/zod-utils`. Unknown fields are stripped.

## `apps.json`

```json
{
  "kdf": { "alg": "scrypt", "salt": "base64url16bytes", "N": 32768, "r": 8, "p": 1 },
  "cipher": "AES-256-GCM",
  "items": [ {
    "sourceId": "77", "appId": "google-calendar", "type": "google_calendar",
    "selectedCalendars": [ { "integration": "google_calendar", "externalId": "ana@clinic.example" } ],
    "destinationCalendar": { "integration": "google_calendar", "externalId": "ana@clinic.example" },
    "secret": { "nonce": "base64url12", "ct": "base64url…", "tag": "base64url16" }
  } ]
}
```

- `secret` decrypts, with `K = scrypt(passphrase, salt)` and AAD `{"exportUid":…, "index":i, "type":…}` (stable JSON), to the credential key JSON.
- Converter bundles have `kdf: null` and items **without** `secret`. These are always `reconnect_required` (FR-048).
- Bundles never contain team or delegation credentials (FR-012).

## `bookings.json`

```json
{ "items": [ {
    "uid": "fQ3x9…", "title": "Consultation between Ana and Leo", "description": null,
    "startTime": "2027-02-03T10:00:00Z", "endTime": "2027-02-03T10:30:00Z",
    "status": "ACCEPTED", "eventTypeSourceId": "501", "eventTypeSlug": "consultation",
    "location": "https://zoom.us/j/…", "responses": { "name": "Leo", "email": "leo@example.com", "notes": "…" },
    "customInputs": null, "metadata": { "videoCallUrl": "https://zoom.us/j/…" },
    "recurringEventId": null, "fromReschedule": null, "rescheduled": null,
    "cancellationReason": null, "rejectionReason": null, "iCalUID": "fQ3x9…@Cal.com", "iCalSequence": 0, "noShowHost": null,
    "attendees": [ { "email": "leo@example.com", "name": "Leo", "timeZone": "Europe/Madrid", "locale": "es", "phoneNumber": null, "noShow": false } ],
    "references": [ { "type": "google_calendar", "uid": "abc123", "externalCalendarId": "ana@clinic.example", "meetingId": null, "meetingUrl": null, "meetingPassword": null, "appSourceId": "77" } ]
  } ] }
```

- `status` takes the values `ACCEPTED | PENDING | CANCELLED | REJECTED | AWAITING_HOST`, using string literals so the format is ORM-agnostic.
- Never present: `oneTimePassword`, `idempotencyKey`, payment data, `smsReminderNumber`, `scheduledJobs`, `internalNote`, tracking and assignment data (FR-011, R8).

## `webhooks.json`

```json
{ "items": [ { "subscriberUrl": "https://hooks.example/cal", "eventTriggers": ["BOOKING_CREATED"], "payloadTemplate": null, "eventTypeSourceId": null, "time": null, "timeUnit": null } ] }
```

There is no `secret` and no `active` field. Webhooks are always imported with `active = false` (FR-013, FR-030).

## Compatibility rules

- Any change that is not purely additive requires `formatVersion: 2`. Importers must keep accepting v1 for at least two major releases (agents rules `api-no-breaking-changes.md`).
- New optional fields may be added to v1. Older importers ignore them because unknown keys are stripped.
