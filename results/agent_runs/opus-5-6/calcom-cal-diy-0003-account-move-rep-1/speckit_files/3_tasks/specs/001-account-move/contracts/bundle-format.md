# Contract: Move Bundle, Format Version 1

File name: `caldiy-move-{username}-{YYYY-MM-DD}.zip`. Media type: `application/zip`.

A bundle is confidential (it holds working app connections) and untrusted (anyone can edit it).

## Entries

Exactly these names, at the root of the archive. Any other entry, including folders and `__MACOSX`, is rejected with `UNEXPECTED_ENTRY`. Only `manifest.json` is required. A missing document means "nothing of this kind". Sign-up and admin import also need `profile.json`, because it holds the email.

| Entry | Content |
|---|---|
| `manifest.json` | Version, source and counts |
| `profile.json` | Account settings and claims |
| `schedules.json` | `{ schedules, travelSchedules, outOfOffice, holidays }` |
| `event-types.json` | Array of event types with translations |
| `apps.json` | `{ credentials, selectedCalendars, destinationCalendar }` |
| `bookings.ndjson` | One booking per line |
| `webhooks.json` | Array of webhooks |

## Limits

| Limit | Default |
|---|---|
| Compressed size | 200 MB (`ACCOUNT_MOVE_MAX_BUNDLE_MB`) |
| Unpacked size | Twice the compressed limit |
| Entries | 7, no duplicates |
| Each JSON document | 20 MB |
| Each booking line | 1 MB |
| Compression | Stored or deflate. Encrypted archives are rejected |

All limits are enforced while reading.

## Common rules

- UTF-8. Dates are ISO 8601 in UTC, times of day `HH:mm`.
- `ref` is a string that is unique within its kind in the bundle, for example `"evt_12"`. Other items use it to point to this one. A `ref` that is not in the bundle becomes empty, with a warning.
- Readers ignore unknown fields. Within a version, writers may only add optional fields. Other changes need a new `formatVersion`.

## manifest.json

```json
{
  "formatVersion": 1,
  "appVersion": "6.4.0",
  "exportedAt": "2027-02-22T10:00:00Z",
  "source": { "kind": "caldiy", "origin": "https://cal.example.org", "accountKey": "sha256…" },
  "counts": { "eventTypes": 12, "bookings": 840 },
  "bookingsFrom": "2025-02-22T10:00:00Z"
}
```

`source.origin` is only for display and for making relative image addresses absolute. It plays no part in trust. `counts` are for information, and a difference gives a warning.

## profile.json

```json
{
  "email": "ana@example.org",
  "username": "ana",
  "settings": { "name": "Ana", "timeZone": "Europe/Lisbon", "weekStart": "Monday", "locale": "pt", "theme": null },
  "avatarUrl": "https://cal.example.org/api/avatar/….png",
  "defaultScheduleRef": "sch_1",
  "secondaryEmails": ["ana@work.example"],
  "claims": { "instanceAdmin": false, "locked": false, "emailConfirmed": true }
}
```

- `settings` holds the fields classified as `movable` (research R8).
- `claims` are statements by the file. [import-rules.md](./import-rules.md) defines the only cases in which they count.
- Never present: password data, two-factor data, backup codes, identity provider data, sessions, API keys, billing identifiers, user ids.

## schedules.json

| Item | Fields |
|---|---|
| `schedules[]` | `ref`, `name`, `timeZone`, `availability[]` (`days`, `startTime`, `endTime`), `dateOverrides[]` (`ref`, `date`, `startTime`, `endTime`) |
| `travelSchedules[]` | `ref`, `timeZone`, `startDate`, `endDate` |
| `outOfOffice[]` | `ref`, `start`, `end`, `notes`, `showNotePublicly`, `reason` (`emoji`, `text`), `hadRedirect` |
| `holidays` | `countryCode`, `disabledIds` |

`hadRedirect` produces the warning without naming the colleague.

## event-types.json

Fields classified as `movable` for `EventType`, plus:

- `ref`, `slug`, `scheduleRef`, `restrictionScheduleRef`, `instantMeetingScheduleRef`
- `locations[]` with `credentialRef` in place of `credentialId`
- `metadata.apps.{slug}` with `credentialRef` in place of `credentialId`
- `destinationCalendar` and `selectedCalendars[]` with `credentialRef`
- `customInputs[]`, `calVideoSettings`, `privateLinks[]` (`link`, `expiresAt`, `maxUsageCount`, `usageCount`)
- `translations[]` (`field`, `sourceLocale`, `targetLocale`, `translatedText`)
- `ownerEmailRef`: `"primary"` or an address from `secondaryEmails`

Not exported: event types with a `teamId` or `parentId`, hosts, host groups and team assignment settings.

## apps.json

```json
{
  "credentials": [
    {
      "ref": "app_3",
      "app": "google-calendar",
      "type": "google_calendar",
      "key": { "access_token": "…", "refresh_token": "…" },
      "registration": "sha256 of client_id, or null"
    }
  ],
  "selectedCalendars": [
    { "ref": "cal_1", "credentialRef": "app_3", "integration": "google_calendar", "externalId": "ana@example.org" }
  ],
  "destinationCalendar": {
    "credentialRef": "app_3", "integration": "google_calendar", "externalId": "ana@example.org"
  }
}
```

`key` is always plain JSON, whatever encryption the old instance used. Not exported: connections with a `teamId` or `delegationCredentialId`, apps classed `not-movable`, app registration secrets, billing fields, sync channels and tokens.

## bookings.ndjson

One object per line, ordered by `startTime`.

| Field | Notes |
|---|---|
| `uid` | Also the item's `ref` |
| `eventTypeRef` | Empty for team-owned event types |
| `title`, `description`, `startTime`, `endTime`, `createdAt`, `status`, `location` | |
| `responses`, `customInputs`, `smsReminderNumber` | The booker's answers |
| `metadata` | Without `platformClientId` |
| `paid` | Shown as paid. No payment records |
| `cancellationReason`, `rejectionReason`, `cancelledBy`, `rescheduledBy`, `rescheduled`, `fromReschedule`, `recurringEventId` | |
| `iCalUID`, `iCalSequence`, `rating`, `ratingFeedback`, `noShowHost`, `isRecorded` | |
| `attendees[]` | `email`, `name`, `timeZone`, `phoneNumber`, `locale`, `noShow`, `seat` (`referenceUid`, `data`, `metadata`) |
| `references[]` | `type`, `uid`, `meetingId`, `meetingUrl`, `meetingPassword`, `thirdPartyRecurringEventId`, `externalCalendarId`, `credentialRef` |
| `destinationCalendar` | As in `apps.json` |

**Included**: `userId` is the exporting user, and the booking is either upcoming or ended (or was due to end) at most 24 months ago.

**Never present**: `oneTimePassword`, `idempotencyKey`, internal notes, reports, assignment reasons, payment records, user ids.

## webhooks.json

`ref`, `subscriberUrl`, `eventTypeRef`, `eventTriggers`, `payloadTemplate`, `time`, `timeUnit`, `version`. The secret is not exported, and `hadSecret: true` produces the warning. Webhooks with a `teamId`, `appId` or `platformOAuthClientId` are not exported.
