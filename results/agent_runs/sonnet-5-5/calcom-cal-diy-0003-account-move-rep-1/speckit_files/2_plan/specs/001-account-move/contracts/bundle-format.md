# Contract: `.calmove` Bundle Format (version 1)

A zip archive containing **only** these entries at the archive root (no directories, no other names):

| Entry | Required | Zod schema (in `packages/features/account-move/bundle/schemas/`) |
|---|---|---|
| `manifest.json` | yes | `manifestSchema` |
| `profile.json` | no | `profileSchema` |
| `schedules.json` | no | `schedulesSchema` |
| `event-types.json` | no | `eventTypesSchema` |
| `apps.json` | no | `appsSchema` |
| `bookings.json` | no | `bookingsSchema` |
| `webhooks.json` | no | `webhooksSchema` |

## manifest.json
```json
{ "formatVersion": 1, "sourceInstanceUrl": "https://cal.example.com", "exportedAt": "ISO-8601",
  "exportingUserId": 42, "counts": { "schedules": 2, "eventTypes": 40, "apps": 3, "bookings": 1200, "webhooks": 1 } }
```
`formatVersion` other than `1` → rejected. `counts` is informational; the importer trusts actual array lengths.

## Exclusions (MUST NOT appear; verified by test SC-005)
`password`, `UserPassword`, `twoFactorSecret`, `backupCodes`, API keys, OAuth clients, webhook delivery history, other users' bookings/event types/answers, team/org event types.

## Per-file notes
- **profile**: stored user record minus the exclusions; image fields are absolute URLs. On import only allowlisted fields apply (FR-008).
- **schedules**: schedule, `availability` rules, date overrides, travel schedules, out-of-office entries.
- **event-types**: personally owned only; locations, booking fields, limits, metadata (incl. per-app settings), image URLs, old `id`.
- **apps**: `{ sourceCredentialId, type, appId, key, selectedCalendars[], destinationCalendar? }`. `key` is plaintext JSON inside the (at-rest encrypted) bundle; never surfaced in UI/logs.
- **bookings**: hosted only, with `uid`, times, status, attendees, `responses`, `references`, old `eventTypeId`. `userId` present is **ignored** on import.
- **webhooks**: `subscriberUrl`, `eventTriggers`, `payloadTemplate`; imported disabled.

## Tolerance rules
Unknown top-level or nested fields → ignored with warning; missing fields → defaults; any array may be empty or absent.
