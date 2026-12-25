# Contract: Move bundle format, version 1

A move bundle is the interface between two instances. The exporter writes it; every importer must treat it as **untrusted input** — it is a plain file that its holder can edit.

## Container

- File extension `.calmove`, media type `application/octet-stream`.
- gzip-compressed POSIX `ustar` archive.
- Exactly these top-level regular files, each at most once, in any order:

| Entry | Content |
|-------|---------|
| `manifest.json` | object, see below |
| `profile.json` | object |
| `schedules.json` | object |
| `event-types.json` | array |
| `apps.json` | array |
| `bookings.json` | array |
| `webhooks.json` | array |

- UTF-8 JSON. Dates are ISO 8601 UTC strings.
- An exporter always writes all seven entries. An importer accepts any subset as long as `manifest.json` is present (FR-013).

## Importer obligations

1. Refuse the bundle as a whole when: it is not gzip/tar; `manifest.json` is missing; `formatVersion` is not `1`; any entry has another name, a directory component, or is not a regular file (links, devices, directories); a name repeats; compressed size, a single entry, or the expanded total exceeds the configured limits; a part fails schema validation at the top level.
2. Never write entries to a file system and never use entry names as paths.
3. Strip unknown JSON keys. Use the allow-lists in [research.md](../research.md) D7 and D8 for what is applied.
4. Treat every `sourceId` and every other identifier as a label that is meaningful only inside this bundle. The only identifier that is carried over is a booking `uid`, under the rule in research D9.
5. Never trust `manifest` counts, `sourceUserId` or `sourceUrl` for any decision other than display and scoping the record map.

## Parts

### manifest.json

```json
{
  "formatVersion": 1,
  "sourceUrl": "https://old.example.com",
  "exportedAt": "2027-01-10T09:00:00.000Z",
  "sourceUserId": "42",
  "generator": "cal.diy",
  "counts": { "schedules": 2, "eventTypes": 5, "apps": 3, "bookings": 120, "webhooks": 1 }
}
```

### profile.json

The stored user record of the exporter without `password`, `twoFactorSecret` and `backupCodes` (FR-005). `avatarUrl` and any other image field are absolute addresses. Importers read only the allow-listed fields; in particular `id`, `uuid`, `role`, `locked`, `emailVerified`, `identityProvider*`, `organizationId` and `metadata` are present in the file and are subject to the per-way-in policy.

### schedules.json

```json
{
  "defaultScheduleSourceId": "7",
  "schedules": [
    { "sourceId": "7", "name": "Working hours", "timeZone": "Europe/Amsterdam",
      "availability": [ { "days": [1,2,3,4,5], "startTime": "09:00", "endTime": "17:00", "date": null } ] }
  ],
  "travelSchedules": [ { "sourceId": "3", "timeZone": "Asia/Tokyo", "startDate": "…", "endDate": "…", "prevTimeZone": "…" } ],
  "outOfOffice": [ { "sourceId": "11", "start": "…", "end": "…", "notes": null, "showNotePublicly": false, "reasonLabel": "Vacation" } ]
}
```

Date overrides are availability entries with a `date`.

### event-types.json

Array of personal event types: `sourceId`, `slug`, `title`, `description`, `length`, `hidden`, `position`, `locations`, `bookingFields`, limits (`bookingLimits`, `durationLimits`, period fields, buffers, notice, seats), confirmation and rescheduling settings, `recurringEvent`, `metadata` (including per-app settings), `eventName`, `successRedirectUrl`, `price`, `currency`, colours, `scheduleSourceId`, `restrictionScheduleSourceId`, `destinationCalendar` (`integration`, `externalId`, `appSourceId`), `translations` (`field`, `sourceLocale`, `targetLocale`, `translatedText`), and image addresses where the source instance has them (absolute).

Not included: team or managed event types, hosts, hashed links, workflows.

### apps.json

Array of the exporter's own app connections:

```json
{
  "sourceId": "15", "appSlug": "google-calendar", "type": "google_calendar",
  "key": { "…": "connection secret, as stored" },
  "invalid": false,
  "selectedCalendars": [ { "integration": "google_calendar", "externalId": "me@example.com" } ],
  "isUserDestination": true,
  "destinationCalendar": { "integration": "google_calendar", "externalId": "me@example.com", "primaryEmail": "me@example.com" }
}
```

`key` is the only place connection secrets appear anywhere in the feature. Team-level, instance-level and delegation-based connections are not exported.

### bookings.json

Array of bookings hosted by the exporter, starting no earlier than 24 months before export: `uid`, `title`, `description`, `startTime`, `endTime`, `status`, `location`, `responses`, `customInputs`, `metadata`, `eventTypeSourceId` (or null), `recurringEventId`, `fromReschedule`, `rescheduled`, `cancellationReason`, `rejectionReason`, `cancelledBy`, `rescheduledBy`, `paid`, `iCalUID`, `iCalSequence`, `createdAt`, `attendees` (`name`, `email`, `timeZone`, `locale`, `phoneNumber`, `noShow`), `references` (`type`, `uid`, `meetingId`, `meetingPassword`, `meetingUrl`, `externalCalendarId`, `thirdPartyRecurringEventId`, `appSourceId`), `seats` (`referenceUid`, attendee index, `data`).

Not included: bookings the exporter only attends, payments, internal notes, audit data.

### webhooks.json

Array: `subscriberUrl`, `eventTriggers`, `payloadTemplate`, `eventTypeSourceId` (or null), `time`, `timeUnit`, `version`. No secret is exported. Importers create webhooks disabled.

## Versioning

`formatVersion` is an integer. Additive, optional fields do not change it. Any change that an existing importer could misread increments it; importers refuse versions they do not know.
