# Contract: Move Bundle Format, version 1

- Extension `.calmove`, media type `application/vnd.calcom.account-move+gzip`
- gzip (single member) of UTF-8 NDJSON: one JSON object per line, `\n` separated
- Dates are ISO 8601 in UTC; times of day are `HH:mm`; date overrides are `YYYY-MM-DD`

The Zod schemas in `packages/features/account-move/lib/bundle/schema.ts` are the executable version of this contract. Schemas strip unknown keys; unknown `section` values are ignored with a warning, so later minor additions stay readable.

## Lines

The manifest must be first. Other sections follow in the order below; the importer accepts any order, missing entries and missing sections.

```json
{"section":"manifest","data":{"formatVersion":1,"bundleId":"uuid","sourceUrl":"https://cal.example.com","sourceAccountId":"uuid","sourceUserId":42,"exportedAt":"2027-02-22T10:00:00.000Z","kdf":{"name":"HKDF-SHA256","salt":"base64"},"counts":{"schedules":2,"eventTypes":5,"apps":3,"bookings":812,"webhooks":1}}}
{"section":"profile","data":{"email":"kim@example.com","settings":{"name":"Kim","username":"kim","timeZone":"Europe/Berlin"},"claimsAdmin":false,"claimsLocked":false}}
{"section":"schedule","data":{"sourceId":"11","name":"Working hours","timeZone":"Europe/Berlin","availability":[{"days":[1,2,3],"startTime":"09:00","endTime":"17:00","date":null}]}}
```

| `section` | Data |
|---|---|
| `manifest` | As above. `counts` is informational and never enforced |
| `profile` | `email`, `settings` (portable keys only), `bannerUrl?` (reserved), `claimsAdmin`, `claimsLocked` |
| `schedule` | `sourceId`, name, time zone, availability |
| `travelSchedule`, `outOfOffice` | `sourceId`, dates, zones, notes, reason |
| `app` | `sourceId`, `appSlug`, `type`, `connection` (see below) or null, `selectedCalendars[]`, `isDestination`, `destinationCalendar?` |
| `eventType` | `sourceId`, settings, `scheduleSourceId?`, `calVideoSettings?`, `translations[]`, `customInputs[]`, `destinationCalendar?`, `selectedCalendars[]`, `imageUrls[]` (reserved) |
| `booking` | `uid`, status, times, title, responses, `paid`, `eventTypeSourceId?`, `eventTypeOmitted?`, `recurringEventId?`, `fromReschedule?`, `attendees[]` (each with optional `seat.referenceUid`), `references[]` |
| `webhook` | `sourceId`, `subscriberUrl`, `eventTriggers[]`, `payloadTemplate?`, `eventTypeSourceId?`, `time?`, `timeUnit?`, `version` |

Every reference to another item uses `…SourceId`. IDs embedded in event-type `locations` and app settings are rewritten to source IDs on export and mapped on import. An unresolved reference becomes null with a warning; it is never looked up on the new instance.

Images are `data:image/…;base64,` or absolute `http(s)` addresses.

## Connections

```json
{"alg":"A256GCM","nonce":"base64, 12 bytes","ciphertext":"base64","tag":"base64, 16 bytes"}
```

- Key: `HKDF-SHA256(code bytes, kdf.salt, "calmove/v1/connections")`, 32 bytes
- Associated data: `calmove/v1|{bundleId}|{sourceId}|{appSlug}`
- Plaintext: JSON of the decoded credential key
- Move code: 130 bits in Crockford base32, shown as groups of 4 or 5 characters. Case, spaces, hyphens and look-alike characters are normalised on input

A wrong code fails for all connections (`MOVE_CODE_WRONG`); a failure on one entry only is reported as damaged for that app. In both cases the rest can be imported.

## Never present

Passwords, two-factor data, SSO identifiers, billing data, webhook secrets, `oneTimePassword`, `idempotencyKey`, payment records, API keys, internal notes, anything owned by a team.

## Versions

An importer accepts every `formatVersion` up to its own and rejects higher ones with `UNSUPPORTED_VERSION`, naming the version needed. A breaking change increases the number and adds an upgrade function.
