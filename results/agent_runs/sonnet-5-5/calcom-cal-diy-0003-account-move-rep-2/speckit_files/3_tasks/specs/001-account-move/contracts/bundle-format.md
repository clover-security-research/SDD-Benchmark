# Contract: `.calmove` bundle format, version 1

Zip archive; flat file names only, any subset accepted on import; anything else ignored. Unsafe paths (absolute, `..`, backslashes, symlinks) → bundle rejected.

| File | Content |
|------|---------|
| `manifest.json` | `{ formatVersion: 1, sourceInstanceUrl, exportedAt, exportingUserId, counts: { <file>: n } }` — version ≠ 1 → rejected |
| `profile.json` | User scalar fields (minus secrets, see research R5) incl. name, username, email, timeZone, locale, booking-page/branding settings, image URLs |
| `schedules.json` | schedules, availability rules, date overrides, travel schedules, out-of-office entries |
| `event-types.json` | event types: locations, booking fields, limits, metadata (per-app settings), image URLs, optional translations |
| `apps.json` | credentials (encrypted with source key), selected calendars, destination calendar. Absent for Cal.com imports |
| `bookings.json` | hosted bookings ≤24 months back (all statuses) with attendees, answers, references, `uid` |
| `webhooks.json` | subscriptions (imported disabled) |

Limits: bundle ≤ `ACCOUNT_MOVE_MAX_BUNDLE_MB`; decompressed total and entry count bounded; each file validated by strict Zod schema; all IDs are source-instance IDs and are remapped, never trusted.
