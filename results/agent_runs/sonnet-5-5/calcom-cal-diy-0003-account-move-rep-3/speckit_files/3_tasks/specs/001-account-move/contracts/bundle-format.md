# Contract: `.calmove` bundle format (version 1)

A zip archive containing **only** these entries (any other entry rejects the archive, FR-010). Any subset may be present (FR-012) except `manifest.json`, which is required.

| Entry | Content |
|-------|---------|
| `manifest.json` | `{ formatVersion: 1, sourceInstanceUrl, exportedAt, counts: { eventTypes, schedules, bookings, apps, webhooks } }` |
| `profile.json` | Stored user record as a whole (open object), minus `password`, 2FA secret, backup codes. Image fields (`avatarUrl`, `bannerUrl`) are absolute URLs on the source instance |
| `schedules.json` | `[{ id, name, timeZone, availability[], dateOverrides[], travelSchedules[], outOfOffice[] }]` |
| `event-types.json` | `[{ id, slug, ...settings, imageUrl?, translations[]?, scheduleId? }]` — user's own only |
| `apps.json` | `[{ appSlug, type, key, selectedCalendars[], destinationCalendar? }]` — `key` is plaintext credential JSON (bundle is a secret) |
| `bookings.json` | `[{ uid, status, startTime, endTime, title, eventTypeSlug?, attendees[], responses, references[], recurringEventId?, ... }]` — bookings hosted by the user, ≤ 24 months back |
| `webhooks.json` | `[{ subscriberUrl, eventTriggers[], payloadTemplate?, ... }]` |

## Rules
- All `id` values are source-instance identifiers used only to cross-reference entries inside the bundle; the importer never writes them (FR-013).
- Unknown top-level fields in structured parts are stripped with a warning; unknown profile keys that are not `User` columns are dropped with a warning.
- Limits (configurable via `ACCOUNT_MOVE_MAX_BUNDLE_MB`, default 200): compressed size, expanded size, ≤ 16 entries, expansion ratio ≤ 100×.
- `formatVersion` other than `1` or an unreadable archive is refused before any change.
- Forward compatibility: new optional fields may be added in version 1; breaking changes bump `formatVersion`.
