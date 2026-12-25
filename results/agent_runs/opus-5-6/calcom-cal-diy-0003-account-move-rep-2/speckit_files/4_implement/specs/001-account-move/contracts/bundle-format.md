# Contract: Move Bundle Format, version 1

A ZIP archive named `cal-account-{date}.zip`. The format is public. Users may remove items or whole files other than the manifest. **Nothing in a bundle is evidence of who made it.**

## Entries

| Entry | Required | Content |
|-------|----------|---------|
| `manifest.json` | yes | Format, version, export ID, source |
| `profile.json` | no | Profile and preferences |
| `schedules.json` | no | Array of schedules |
| `event-types.json` | no | Array of personal event types |
| `apps.json` | no | Connections with sealed secrets, calendars |
| `bookings.jsonl` | no | One hosted booking per line |
| `webhooks.json` | no | Array of webhooks |

Any other entry, a duplicate, a directory, a link, an encrypted entry or a name with a path is rejected. Compression is `store` or `deflate`. Text is UTF-8 without a byte-order mark. Dates are ISO 8601 in UTC.

## Limits (checked on declared **and** actual sizes)

| Limit | Default |
|-------|---------|
| File | 200 MB, `ACCOUNT_MOVE_MAX_BUNDLE_MB` |
| Expanded total | 5 × the file limit |
| Entries | 7 |
| `bookings.jsonl` line | 1 MB |
| Other JSON files | 20 MB each |
| JSON depth | 32 |
| Bookings / event types / schedules / webhooks / connections | 50,000 / 1,000 / 200 / 200 / 100 |

## `manifest.json`

```json
{
  "format": "cal-account-move",
  "version": 1,
  "exportId": "uuid",
  "createdAt": "2027-02-22T10:00:00Z",
  "source": { "kind": "cal.diy", "appVersion": "6.4.0", "webappUrl": "https://cal.example.org" },
  "sourceAccountKey": "stable opaque value per account",
  "sealing": { "alg": "AES-256-GCM", "kdf": "HKDF-SHA-256", "salt": "base64url" },
  "leftOut": [{ "code": "team_event_types", "count": 3 }]
}
```

`sourceAccountKey` is an HMAC of the user's UUID under a key of the old instance, so it stays the same across exports and reveals nothing. An unknown `version` is rejected with `unsupported_version`. Unknown **fields** are ignored and reported; they are never written.

## References

Every item has a `ref` (string, at most 64 characters), unique within its kind. Other items use it: `scheduleRef`, `eventTypeRef`, `connectionRef`, `fromRescheduleUid`, `seriesRef`. Database IDs of the old instance do not appear anywhere. A `ref` without a match is dropped and reported.

## `profile.json`

Fields marked `moves` in the classification map: `username`, `email`, `name`, `bio`, `avatarUrl` (absolute), `timeZone`, `weekStart`, `timeFormat`, `locale`, `theme`, `appTheme`, `brandColor`, `darkBrandColor`, `hideBranding`, `allowDynamicBooking`, `allowSEOIndexing`, `receiveMonthlyDigestEmail`, `requiresBookerEmailVerification`, `defaultScheduleRef`, `defaultConferencingApp`, `defaultBookerLayouts`, `sessionTimeout`, `travelSchedules`, `outOfOffice`, `holidaySettings`.

`accountState: { role, locked }` is read by admin import only. On every other way in it is listed as ignored, except that `locked: true` refuses sign-up (FR-046).

## `event-types.json`

The event type's own settings with `ref`, `slug`, `scheduleRef`, `locations`, `bookingFields`, `customInputs`, `metadata`, `translations`, `privateLinks`, `calVideoSettings`, `destinationCalendar` and `selectedCalendars`. Credential IDs inside `locations` and `metadata.apps` are replaced by `connectionRef`. Team, managed, host, segment and round-robin settings are not present.

## `apps.json`

```json
{
  "connections": [{
    "ref": "c1", "appSlug": "google-calendar", "type": "google_calendar",
    "sealed": { "nonce": "base64url", "ct": "base64url", "tag": "base64url" }
  }],
  "selectedCalendars": [{ "connectionRef": "c1", "externalId": "…" }],
  "destinationCalendar": { "connectionRef": "c1", "externalId": "…" }
}
```

- Key: `HKDF-SHA-256(code, salt, "cal-account-move/v1/connections")`, 32 bytes.
- Authenticated data: `cal-account-move/v1|{exportId}|{ref}|{appSlug}|{type}`.
- Plaintext: the decrypted credential key as JSON. Nothing encrypted with the old instance's own key is included.
- Team, delegated and invalid connections are left out and counted in `leftOut`.

## `bookings.jsonl`

`uid`, `eventTypeRef` (null for team and managed event types), `title`, `description`, `startTime`, `endTime`, `createdAt`, `status`, `paid`, `location`, `responses`, `customInputs`, `metadata`, `cancellationReason`, `rejectionReason`, `cancelledBy`, `rescheduledBy`, `rescheduled`, `fromRescheduleUid`, `seriesRef`, `iCalUID`, `iCalSequence`, `smsReminderNumber`, `noShowHost`, `rating`, `ratingFeedback`, `tracking`, `attendees[]` (with optional `seat: { referenceUid, data, metadata }`) and `references[]` (`type`, `uid`, `meetingId`, `meetingUrl`, `meetingPassword`, `externalCalendarId`, `thirdPartyRecurringEventId`, `connectionRef`).

Not present: `oneTimePassword`, `idempotencyKey`, payments, internal notes, reassignment data and Cal Video references.

## `webhooks.json`

`ref`, `eventTypeRef`, `subscriberUrl`, `eventTriggers`, `payloadTemplate`, `time`, `timeUnit`, `version`, `hadSecret`. Never the secret itself.
