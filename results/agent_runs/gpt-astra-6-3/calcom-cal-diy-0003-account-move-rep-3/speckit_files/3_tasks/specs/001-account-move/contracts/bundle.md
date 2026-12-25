# Version 1 .calmove contract

ZIP with exactly these root entries, UTF-8 JSON, one object each for manifest and profile, arrays elsewhere. Require unique source IDs within each kind, opaque string representations, ISO UTC instants, valid IANA zones and typed provider metadata. Validate with shared Zod schemas. Reject duplicate names, paths, links, encrypted ZIP entries, unknown versions, invalid CRC, malformed or excessive expansion before preview. Stream to bounded staging with a configurable 200 MB default for both received and total expanded bytes. Never extract to user paths.

| File | Payload |
|---|---|
| manifest.json | version 1, exportId, sourceInstance, exportedAt, sourceUserId, counts keyed by payload filename, optional signed verification evidence |
| profile.json | id, name, email, verification state, username, role, lock, time zone, locale, absolute photo and banner URLs, all classified portable settings including booking-page preferences |
| schedules.json | Discriminated schedule, travel and absence records with availability rules, overrides and default selection |
| event-types.json | Personal id, slug, scheduleId, translations, locations, questions, limits, app settings, metadata and absolute image URLs |
| apps.json | id, type, provider account identity, protected envelope (key version, nonce, ciphertext, tag), selected and destination calendars or explicit reconnect reason |
| bookings.json | id, uid, optional eventTypeId, series and link identifiers, status, start/end, attendees, answers, external references and source connection IDs |
| webhooks.json | id, optional eventTypeId, subscriber URL, triggers and payload template |

Export a consistent snapshot filtered by owner at every relation. Booking.userId must equal exporter and startTime must be at or after exportedAt minus 24 UTC calendar months inclusive, with no future cap or status exclusions. Strip foreign event details, sign-in material, webhook secrets, API keys and delegated/team credentials. Validate nested metadata against portable fields.

Count actual rows. Accept empty or edited subsets of events and bookings independent of manifest counts. Flag other count mismatches as invalid. Never infer deletion from omission. Missing event links warn and detach. Drop unsafe dependent references with a warning. Evidence covers identity separately from list contents. Treat every field as untrusted even with valid evidence.
