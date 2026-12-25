# Contract: Move Bundle Format, version 1

The bundle is the interface between two instances. The exporter writes it; the importer treats every byte as untrusted input from whoever submitted it (FR-016).

The Zod schemas in `packages/features/account-move/bundle/schema/` are the normative definition. Export output and import input are both parsed with them. Schemas are `strip` (unknown keys are dropped and counted as a warning), never `passthrough`.

## Container

- ZIP archive, deflate or stored entries, no encryption, no nested archives.
- Suggested file name: `cal-move-<username>-<yyyy-mm-dd>.zip`. Media type `application/zip`.
- Flat entries, UTF-8 JSON:

| Entry | Required | Content |
|---|---|---|
| `manifest.json` | yes | see below |
| `profile.json` | no | object |
| `schedules.json` | no | `{ schedules: [], travelSchedules: [], outOfOffice: [] }` |
| `event-types.json` | no | `{ eventTypes: [] }` |
| `apps.json` | no | `{ apps: [], selectedCalendars: [], destinationCalendar: {} \| null }` |
| `bookings.json` | no | `{ bookings: [] }` |
| `webhooks.json` | no | `{ webhooks: [] }` |

A missing optional entry means "nothing to import for this section" (FR-015). Removing items from an array is allowed. `manifest.counts` is informational; a mismatch with the actual content is a warning, not an error.

## Reader rules (reject the whole bundle)

- Not a ZIP, or `manifest.json` missing or unparsable.
- `formatVersion` is not `1` → "This bundle was made by a newer version" (nothing applied).
- Compressed size, or the running total of inflated bytes, exceeds the instance limit.
- More than 32 entries.
- Any entry name not matching `^[a-z0-9-]+\.json$` (path separators, `..`, absolute paths, other extensions), an encrypted entry, or a duplicate entry name.
- A known entry that is not valid JSON or fails its schema at the top level.
- An array over its item cap (see research R3).

## Reader rules (ignore and report)

- Well-formed entry names that are not in the table above.
- Unknown keys anywhere.
- A single item that fails its schema: that item is skipped and listed; the section continues.

## References

Items refer to each other only through `ref` strings (`^[A-Za-z0-9:_-]{1,64}$`), unique per section within a bundle. The exporter writes `<kind>:<source id>`. A `ref` has no meaning outside the bundle and is never interpreted as a database id.

## `manifest.json`

```json
{
  "formatVersion": 1,
  "generator": "cal.diy",
  "sourceInstance": "https://old.example",
  "exportedAt": "2027-01-12T09:30:00.000Z",
  "exportId": "0b9c…",
  "account": { "ref": "user:5d0e…" },
  "counts": { "schedules": 2, "eventTypes": 7, "apps": 3, "bookings": 412, "webhooks": 1 }
}
```

`sourceInstance` is used for display and for the entity map key. It is never used to decide where to send a request. `exportId` is the HKDF salt for sealed app connections.

## `profile.json`

Fields: `email`, `username`, `name`, `bio`, `timeZone`, `weekStart`, `timeFormat`, `locale`, `theme`, `appTheme`, `brandColor`, `darkBrandColor`, `allowDynamicBooking`, `allowSEOIndexing`, `receiveMonthlyDigestEmail`, `requiresBookerEmailVerification`, `bufferTime`, `defaultConferencingApp { appSlug, appLink? }`, `defaultBookerLayouts`, `defaultScheduleRef`, `images { avatar?: url, banner?: url }`, `adminImportHints { instanceAdmin: boolean, locked: boolean }`.

There is no field for a password, two-factor state, sign-in identity, email-confirmation state, or any id. If such keys are present they are unknown keys and are dropped. `adminImportHints` is read only by the admin-import preview (FR-044).

## `schedules.json`

- `schedules[]`: `ref`, `name`, `timeZone`, `availability[] { days: 0–6[], startTime "HH:mm", endTime "HH:mm", date?: "YYYY-MM-DD" }`.
- `travelSchedules[]`: `ref`, `timeZone`, `startDate`, `endDate?`, `prevTimeZone?`.
- `outOfOffice[]`: `ref`, `start`, `end`, `notes?`, `showNotePublicly`, `reason? { emoji, text }`, `updatedAt`.

## `event-types.json`

`eventTypes[]`: `ref`, `slug`, `title`, and the fields listed in [data-model.md](../data-model.md#eventtype-eventtypetranslation--event-typesjson); `scheduleRef?`; `locations[]` and `metadata.apps.<slug>` may carry `credentialRef` in place of a credential id; `destinationCalendar? { integration, externalId, credentialRef? }`; `selectedCalendars[]`; `translations[]`; `images[]` (reserved, URLs); `updatedAt`.

## `apps.json`

```json
{
  "apps": [
    {
      "ref": "credential:41",
      "appId": "google-calendar",
      "type": "google_calendar",
      "invalid": false,
      "sealed": { "alg": "A256GCM", "kdf": "HKDF-SHA256", "nonce": "…", "ciphertext": "…" }
    }
  ],
  "selectedCalendars": [{ "integration": "google_calendar", "externalId": "…", "credentialRef": "credential:41" }],
  "destinationCalendar": { "integration": "google_calendar", "externalId": "…", "primaryEmail": "…", "credentialRef": "credential:41" }
}
```

- `sealed.ciphertext` (base64url) decrypts, with the move key, to the JSON connection record. Key = HKDF-SHA256(move key, salt = `exportId`, info = `cal.diy/account-move/v1/app`). AAD = `1|<exportId>|<ref>|<type>`.
- Without the move key everything outside `sealed` is readable; `sealed` is not (FR-008).
- An app entry with no `sealed`, or one that fails authentication, is reported as "reconnect" (FR-026).
- The move key is never in the bundle or the bundle link.

## `bookings.json`

`bookings[]`: `uid`, `eventTypeSlug?`, `title`, `description?`, `startTime`, `endTime`, `location?`, `status` (`accepted` | `pending` | `cancelled` | `rejected` | `awaiting_host`), `paid`, `responses?`, `customInputs?`, `cancellationReason?`, `rejectionReason?`, `cancelledBy?`, `rescheduledBy?`, `rescheduled?`, `fromReschedule?`, `recurringEventId?`, `iCalUID?`, `iCalSequence`, `videoCallUrl?`, `noShowHost?`, `rating?`, `ratingFeedback?`, `createdAt`, `updatedAt`, `attendees[] { email, name, timeZone, phoneNumber?, locale?, noShow? }`, `seats[] { referenceUid, attendeeIndex, data? }`, `references[] { type, uid, meetingId?, meetingPassword?, meetingUrl?, thirdPartyRecurringEventId?, externalCalendarId?, credentialRef? }`.

`uid` and `referenceUid` are honoured only under the ownership rules in research R10.

## `webhooks.json`

`webhooks[]`: `ref`, `subscriberUrl`, `eventTriggers[]`, `payloadTemplate?`, `time?`, `timeUnit?`. No secret. Always imported disabled (FR-027).

## Compatibility

- A reader for version 1 rejects any other `formatVersion`.
- Additive, optional fields do not change the version (old readers drop them).
- Bundles produced by the Cal.com converter use the same format with `generator: "cal.com-converter"` and an empty `apps` array.
