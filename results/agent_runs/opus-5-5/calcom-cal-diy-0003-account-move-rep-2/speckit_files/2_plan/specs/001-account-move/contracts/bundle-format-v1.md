# Contract: Move Bundle Format v1

**Feature**: 001-account-move | **Consumers**: Cal.diy export, all import ways in, Cal.com converter, people who edit bundles by hand.

The Zod source of truth lives in `packages/features/account-move/bundle/schema/v1/*.ts`. This document is the human-readable contract. Every change to the format needs a new `formatVersion`.

## Container

- A ZIP archive (`.zip`, `application/zip`). The default file name is `cal-account-<username>-<YYYY-MM-DD>.zip`.
- Recognised entries are listed below. Each is UTF-8 JSON at the archive root. **Unknown entries are ignored and never inflated.** Every entry is optional except `manifest.json`.
- Limits, all set by `ACCOUNT_MOVE_MAX_BUNDLE_MB` (default 200):
  - packed size ≤ max;
  - total unpacked size ≤ max;
  - at most 1,000 entries;
  - no entry name may contain `..`, start with `/`, or contain a NUL byte.

| Entry | Section | Required |
|---|---|---|
| `manifest.json` | manifest | yes |
| `profile.json` | profile | no |
| `schedules.json` | schedules | no |
| `event-types.json` | event types | no |
| `apps.json` | apps | no |
| `bookings.json` | bookings | no |
| `webhooks.json` | webhooks | no |

All IDs inside a bundle are **old-instance IDs**. Importers use them only for cross-references inside the bundle and never as database IDs. The exceptions are `booking.uid` and `outOfOffice.uuid`, which are kept on purpose (FR-020).

Dates use ISO-8601 UTC strings. Times of day use `"HH:mm"`.

## manifest.json

```json
{
  "formatVersion": 1,
  "generator": "cal.diy/6.5.0",
  "source": { "kind": "caldiy", "instanceUrl": "https://cal.example.com" },
  "exportedAt": "2027-03-01T10:00:00.000Z",
  "oldUserId": 42,
  "counts": { "eventTypes": 12, "schedules": 2, "bookings": 1830, "apps": 4, "webhooks": 1, "outOfOffice": 3, "travelSchedules": 0 },
  "appsToReconnect": []
}
```

- `source.kind` is `"caldiy" | "calcom"`. For `calcom`, `instanceUrl` is the API base URL and `oldUserId` is the Cal.com user ID.
- `counts` is informational only. Importers recount.
- `appsToReconnect: string[]` (app slugs) is only set by the Cal.com converter.

## profile.json

These are the allowlisted fields only (research R11). Every field is optional.

```json
{
  "email": "ada@example.com",
  "name": "Ada", "username": "ada", "bio": "…",
  "timeZone": "Europe/Berlin", "locale": "de", "weekStart": "Monday", "timeFormat": 24,
  "theme": null, "appTheme": "dark", "brandColor": "#292929", "darkBrandColor": "#fafafa",
  "bufferTime": 0, "allowDynamicBooking": true, "allowSEOIndexing": true,
  "receiveMonthlyDigestEmail": true, "requiresBookerEmailVerification": false,
  "defaultScheduleId": 7,
  "defaultConferencingAppSlug": "daily-video",
  "avatarUrl": "https://cal.example.com/api/avatar/1b2c….png",
  "bannerUrl": null,
  "advisory": { "wasInstanceAdmin": false, "wasLocked": false }
}
```

- `advisory.*` is read **only** by admin import, and only as a suggestion that admin controls must confirm (FR-030). Every other way in ignores it.
- **Ignored on import even if present** (hand-edited bundles): `role`, `locked`, `emailVerified`, `verified`, `identityProvider`, `identityProviderId`, `password`, `twoFactorEnabled`, `twoFactorSecret`, `backupCodes`, `organizationId`, `metadata`, `hideBranding`, and any unknown key. Import parsing strips unknown keys.
- `email` is used only to create the account (sign-up, admin). *Import into my account* never changes the email.

## schedules.json

```json
{
  "schedules": [
    { "id": 7, "name": "Working hours", "timeZone": "Europe/Berlin",
      "availability": [
        { "days": [1,2,3,4,5], "startTime": "09:00", "endTime": "17:00" },
        { "date": "2027-03-10", "startTime": "10:00", "endTime": "12:00" }
      ] }
  ],
  "travelSchedules": [ { "id": 3, "timeZone": "America/New_York", "startDate": "…", "endDate": "…", "prevTimeZone": "Europe/Berlin" } ],
  "outOfOffice": [ { "uuid": "…", "start": "…", "end": "…", "notes": "…", "showNotePublicly": false, "reason": "🏝️ Vacation" } ]
}
```

- `availability[].date` present means a date override, and `days` is then ignored.
- `outOfOffice[].reason` is the reason text. On import it maps to an existing system reason with the same text. Otherwise it maps to null and adds a warning. Redirect-to-user (`toUserId`) is never exported.

## event-types.json

```json
{
  "eventTypes": [
    { "id": 101, "slug": "30min", "title": "30 min", "description": "…", "length": 30,
      "hidden": false, "position": 0, "locations": [ … ], "bookingFields": [ … ],
      "scheduleId": 7, "restrictionScheduleId": null,
      "metadata": { … }, "bookingLimits": { … }, "durationLimits": { … }, "recurringEvent": null,
      "requiresConfirmation": false, "minimumBookingNotice": 120, "beforeEventBuffer": 0, "afterEventBuffer": 0,
      "periodType": "UNLIMITED", "seatsPerTimeSlot": null, "price": 0, "currency": "usd",
      "slotInterval": null, "successRedirectUrl": null, "lockedTimeZone": null, "eventName": null,
      "eventTypeColor": null, "interfaceLanguage": null,
      "translations": [ { "field": "TITLE", "sourceLocale": "en", "targetLocale": "de", "translatedText": "30 Min" } ],
      "selectedCalendars": [ { "integration": "google_calendar", "externalId": "ada@example.com", "credentialId": 55 } ],
      "destinationCalendar": { "integration": "google_calendar", "externalId": "ada@example.com", "credentialId": 55, "primaryEmail": "ada@example.com" }
    }
  ]
}
```

The `eventTypes[]` scalar list matches `EventType` columns except the ones dropped in research R12. The Zod schema in code lists them exactly.

- **Ignored on import even if present**: `userId`, `owner`, `users`, `teamId`, `team`, `parentId`, `children`, `hosts`, `hostGroups`, `profileId`, `schedulingType`, `secondaryEmailId`, `customReplyToEmail`, `hashedLink`, `rrSegmentQueryValue`, and any unknown key.
- `scheduleId`, `restrictionScheduleId` and `credentialId` hold old IDs. They are remapped, or set to null with a warning.

## apps.json

```json
{
  "encryption": { "alg": "AES-256-GCM", "kdf": "scrypt", "kdfParams": { "N": 32768, "r": 8, "p": 1 },
                  "salt": "<base64>", "wrappedKey": "<base64 nonce|ct|tag>", "aad": "<exportUid>" },
  "apps": [
    { "id": 55, "type": "google_calendar", "appSlug": "google-calendar",
      "secret": "<base64 nonce|ct|tag of JSON key>",
      "selectedCalendars": [ { "integration": "google_calendar", "externalId": "ada@example.com" } ],
      "destinationCalendar": { "integration": "google_calendar", "externalId": "ada@example.com", "primaryEmail": "ada@example.com" },
      "invalid": false }
  ]
}
```

- `secret` decrypts with the bundle key `K` (AAD = `aad + ":" + index`) to the **plaintext** app key JSON. App-specific instance wrappers have already been removed (research R6).
- The move code is never present. Without it, `secret` cannot be read, and the importer reports these apps as "reconnect needed".
- `destinationCalendar` at the app level is the user's default destination calendar (at most one across all apps).

## bookings.json

```json
{
  "bookings": [
    { "uid": "8fJw…", "eventTypeId": 101, "title": "30 min between Ada and Bob", "description": null,
      "startTime": "…", "endTime": "…", "location": "integrations:daily", "status": "ACCEPTED",
      "responses": { … }, "customInputs": null, "metadata": { … },
      "recurringEventId": null, "fromReschedule": null, "rescheduled": false,
      "iCalUID": "…", "iCalSequence": 0, "paid": false, "noShowHost": false,
      "cancellationReason": null, "rejectionReason": null, "createdAt": "…",
      "attendees": [ { "email": "bob@example.com", "name": "Bob", "timeZone": "UTC", "locale": "en", "phoneNumber": null, "noShow": false } ],
      "references": [ { "type": "google_calendar", "uid": "…", "meetingId": null, "meetingUrl": null, "meetingPassword": null,
                        "externalCalendarId": "ada@example.com", "thirdPartyRecurringEventId": null, "credentialId": 55 } ] }
  ]
}
```

- `status` is one of `ACCEPTED | PENDING | CANCELLED | REJECTED | AWAITING_HOST`.
- `eventTypeId` and `references[].credentialId` are old IDs, resolved only within this import. When they cannot be resolved they become null, the reference stays, and a warning is added.
- **Ignored on import**: `userId`, `user`, `userPrimaryEmail`, `payment`, `destinationCalendarId`, `idempotencyKey`, `oneTimePassword`, `reassignById`, and any unknown key.

## webhooks.json

```json
{
  "webhooks": [
    { "subscriberUrl": "https://hooks.example.com/cal", "eventTriggers": ["BOOKING_CREATED"], "payloadTemplate": null,
      "time": null, "timeUnit": null, "eventTypeId": null }
  ]
}
```

- Webhooks are always created with `active = false` (FR-025). The webhook `secret` is never exported. The import report warns that a secret must be set.
- `eventTypeId` is an old ID. It is remapped through the event-type slug map; if that fails the webhook is skipped with a warning.
- The URL must pass the instance's webhook URL rule (`validateUrlForSSRFSync`), or it is skipped.

## Compatibility rules

- Readers must refuse any `formatVersion` other than `1`, with the code `bundle_unsupported_version`.
- Writers must not add new top-level entries or fields inside v1 that change meaning. Purely additive optional fields are allowed, and older readers drop them.
- Items that fail their schema are skipped individually and reported as `notImportable` (preview) or `skipped` with a warning (report).
