# Contract: Move Bundle Format v1

**Owner**: `packages/features/account-move/bundle/` | **Consumers**: Cal.diy exporters and importers (any version ≥ 6.4 with `account-move`), the Cal.com converter, and advanced users editing bundles by hand.

## Container

- A ZIP archive with Deflate or Stored entries. The suggested file name is `calmove-{username}-{yyyyMMdd}.calmove.zip`, with MIME type `application/zip`.
- Total archive size is at most `ACCOUNT_MOVE_MAX_BUNDLE_BYTES` (default 200 MB). The expanded total is at most 4× the cap. There are at most 10,000 entries, each JSON entry is at most 100 MB expanded, and each image is at most 10 MB.
- All JSON is UTF-8 without a BOM. Timestamps are ISO-8601 UTC strings. Ids are **source-instance ids encoded as strings**.

| Path | Required | Content |
|------|----------|---------|
| `manifest.json` | yes | Manifest (below) |
| `profile.json` | yes | Profile |
| `schedules.json` | no | Schedules, travel schedules and OOO entries |
| `event-types.json` | no | Event types |
| `apps.json` | no | Apps (secrets encrypted) |
| `bookings.json` | no | Bookings |
| `webhooks.json` | no | Webhooks (secrets encrypted) |
| `images/<name>.<png\|jpg\|jpeg\|gif\|webp>` | no | Image binaries referenced from the sections |

Importers accept **any subset** of the optional files and of the entries inside them (spec edge case "Edited bundle"). Unknown paths are ignored with an `unknown_file_ignored` warning. Unsafe paths (absolute, containing `..` or `\`, duplicated, or containing NUL) **reject** the whole bundle before anything changes.

## manifest.json

```jsonc
{
  "formatVersion": 1,                       // literal 1; anything else -> AccountMoveUnsupportedVersion
  "generator": "cal.diy@6.5.0",             // or "calcom-converter@1"
  "sourceInstanceUrl": "https://cal.example.com",
  "exportedAt": "2027-02-22T10:00:00.000Z",
  "exportUid": "clx…",
  "sourceUserId": "123",
  "counts": { "eventTypes": 12, "schedules": 2, "apps": 3, "bookings": 1840, "webhooks": 1, "images": 1 },
  "secrets": {                              // absent when no secrets are exported (e.g. Cal.com)
    "kdf": { "name": "scrypt", "N": 32768, "r": 8, "p": 1, "keyLength": 32, "salt": "<base64 16B>" },
    "cipher": "aes-256-gcm",
    "verifier": { "iv": "<base64 12B>", "ciphertext": "<base64>", "tag": "<base64 16B>" }
  }
}
```

`counts` is informational only. Importers count the actual entries and do not trust it.

## Encrypted secret envelope

```jsonc
{ "iv": "<base64 12B>", "ciphertext": "<base64>", "tag": "<base64 16B>" }
```

- The key is `scrypt(moveCode normalised: uppercase, hyphens stripped, salt, N, r, p, 32)`. Importers cap the KDF parameters at `N ≤ 2^17`, `r ≤ 8`, `p ≤ 1` so a crafted manifest cannot cause a CPU denial of service.
- The AAD is `calmove:v1:{exportUid}:{kind}:{sourceId}`, where `kind` is `credential`, `webhook` or `verifier`.
- The plaintext is UTF-8 JSON: `{ "key": <Credential.key JSON> }` for credentials and `{ "secret": "<string>" }` for webhooks. Decrypted credential keys are validated with the app's key schema when one exists. Otherwise the only check is that they are a JSON object of at most 64 KB.

## profile.json

```jsonc
{
  "portable": {                              // allowlist (research R10); everything else is stripped
    "name": "string|null (≤100)",
    "username": "string|null (slug, ≤64)",
    "bio": "string|null (≤2000)",
    "timeZone": "IANA tz",
    "locale": "string|null (≤10)",
    "weekStart": "Sunday|Monday|…",
    "timeFormat": "12|24|null",
    "theme": "string|null", "appTheme": "string|null",
    "brandColor": "#RRGGBB|null", "darkBrandColor": "#RRGGBB|null",
    "hideBranding": "boolean", "allowDynamicBooking": "boolean|null", "allowSEOIndexing": "boolean|null",
    "receiveMonthlyDigestEmail": "boolean|null", "requiresBookerEmailVerification": "boolean|null",
    "bufferTime": "int 0..1440",
    "defaultScheduleRef": "sourceId|null",
    "avatarImage": "images/avatar.png | https://… | null",
    "bannerImage": "reserved, optional; ignored in v1 when no target column"
  },
  "info": {                                  // never applied by self-service import; admin import shows role/locked as choices
    "email": "string (email)",
    "emailVerified": "boolean",              // NOT trusted (D2)
    "role": "USER|ADMIN",                    // applied only if importing admin ticks it (D3)
    "locked": "boolean",                     // admin import default (D10)
    "twoFactorEnabled": "boolean"            // report recommends re-enabling (D11)
  }
}
```

## schedules.json

```jsonc
{
  "schedules": [{ "sourceId": "7", "name": "≤100", "timeZone": "IANA|null",
                  "availability": [{ "days": [1,2,3], "startTime": "09:00", "endTime": "17:00", "date": "YYYY-MM-DD|null" }] }],
  "travelSchedules": [{ "sourceId": "3", "timeZone": "IANA", "startDate": "ISO", "endDate": "ISO|null", "prevTimeZone": "IANA|null" }],
  "outOfOffice": [{ "sourceId": "4", "uuid": "uuid", "start": "ISO", "end": "ISO", "notes": "≤500|null", "showNotePublicly": false }]
}
```

## event-types.json

```jsonc
{
  "eventTypes": [{
    "sourceId": "42",
    "slug": "intro-call", "title": "≤255", "description": "string|null",
    "length": 30, "hidden": false, "position": 0,
    "locations": [ /* event-type location objects, validated with existing eventTypeLocations schema */ ],
    "bookingFields": [ /* validated with existing eventTypeBookingFields schema */ ],
    "minimumBookingNotice": 120, "beforeEventBuffer": 0, "afterEventBuffer": 0,
    "periodType": "UNLIMITED|ROLLING|ROLLING_WINDOW|RANGE", "periodDays": null, "periodStartDate": null, "periodEndDate": null, "periodCountCalendarDays": null,
    "requiresConfirmation": false, "disableGuests": false, "hideCalendarNotes": false,
    "seatsPerTimeSlot": null, "slotInterval": null, "recurringEvent": null,
    "eventName": null, "successRedirectUrl": null, "lockTimeZoneToggleOnBookingPage": false,
    "bookingLimits": null, "durationLimits": null, "metadata": { /* only allowlisted keys: multipleDuration, … */ },
    "scheduleRef": "sourceId|null",
    "destinationCalendar": { "integration": "google_calendar", "externalId": "…", "credentialRef": "sourceId|null" } ,
    "availability": [ /* per-event-type availability rows */ ],
    "translations": [{ "field": "TITLE|DESCRIPTION", "sourceLocale": "en", "targetLocale": "de", "translatedText": "…" }],
    "images": "reserved, optional"
  }]
}
```

Team, parent/managed, hosts/users, workflows, payment-app metadata keys and webhooks-on-event-type are **not** part of the format. The exact field list is the `eventTypeBundleSchema` in code. Every field is optional except `sourceId`, `slug`, `title` and `length`. Missing fields take the target's defaults on create and leave the existing values alone on update.

## apps.json

```jsonc
{
  "apps": [{
    "sourceId": "88", "appId": "google-calendar", "type": "google_calendar", "invalid": false,
    "secret": { /* envelope, kind=credential */ } ,       // may be absent (reconnect needed)
    "selectedCalendars": [{ "integration": "google_calendar", "externalId": "primary@x" }],
    "userDestinationCalendar": { "integration": "google_calendar", "externalId": "…", "primaryEmail": "…|null" } // or null
  }]
}
```

Only credentials with `userId = owner`, `teamId = null` and `delegationCredentialId = null` are exported (FR-003, FR-026).

## bookings.json

```jsonc
{
  "bookings": [{
    "uid": "string (1..255)",               // preserved (FR-014)
    "eventTypeRef": "sourceId|null",
    "title": "≤500", "description": "string|null",
    "startTime": "ISO", "endTime": "ISO",
    "status": "ACCEPTED|PENDING|CANCELLED|REJECTED|AWAITING_HOST",
    "location": "string|null", "responses": { /* object ≤ 64 KB */ }, "customInputs": null,
    "metadata": { /* bookingMetadataSchema-validated, ≤ 16 KB */ },
    "recurringEventId": "string|null", "fromReschedule": "string|null", "rescheduled": "boolean|null",
    "cancellationReason": "string|null", "rejectionReason": "string|null",
    "iCalUID": "string|null", "iCalSequence": 0,
    "createdAt": "ISO",
    "destinationCalendar": { "integration": "…", "externalId": "…", "credentialRef": "sourceId|null" },
    "attendees": [{ "email": "…", "name": "…", "timeZone": "IANA", "locale": "en|null", "phoneNumber": "string|null", "noShow": false }],
    "references": [{ "type": "google_calendar", "uid": "…", "meetingId": null, "meetingUrl": null, "meetingPassword": null,
                     "externalCalendarId": null, "thirdPartyRecurringEventId": null, "credentialRef": "sourceId|null" }]
  }]
}
```

The exporter includes bookings where `Booking.userId = owner` and `startTime ≥ now − 24 months`, covering every status (FR-003, D8). Bookings where the user is only an attendee, a host on someone else's event, or a co-host are excluded.

## webhooks.json

```jsonc
{
  "webhooks": [{ "sourceId": "wh_1", "subscriberUrl": "https://…", "eventTriggers": ["BOOKING_CREATED"],
                 "payloadTemplate": "string|null", "eventTypeRef": "sourceId|null", "time": null, "timeUnit": null,
                 "version": "2021-10-20", "secret": { /* envelope, kind=webhook */ } }]
}
```

The source's `active` flag is intentionally not part of the format, because imports always create webhooks disabled (FR-017).

## Compatibility rules

- `formatVersion` changes only for breaking structural changes. Adding optional fields keeps v1.
- Readers ignore unknown fields (`.strip()`), which allows forward-compatible edits.
- Writers never emit fields outside these schemas. A unit test asserts that the export output parses with `.strict()` schemas.
