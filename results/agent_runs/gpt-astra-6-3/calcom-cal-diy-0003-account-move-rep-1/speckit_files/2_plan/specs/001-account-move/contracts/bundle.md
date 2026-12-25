# Version 1 transfer contract

One .calmove ZIP has exactly these root documents in UTF-8 JSON. Use versioned Zod schemas shared by writer and reader, explicit source IDs, ISO timestamps with offsets and IANA time zones.

| Document | Shape and scope |
| --- | --- |
| manifest.json | Object with version 1, sourceInstance, exportedAt, exporterId, exportId and counts by data filename |
| profile.json | Single owned profile with name, email, username, verification status and optional issuer proof, role, lock, locale, time zone, booking preferences, portable settings and absolute photo/banner URLs |
| schedules.json | Object with schedules, availability rules, date overrides, travel schedules and out-of-office arrays |
| event-types.json | Personal types array with slug, schedule ID, translations, locations, booking fields, limits, metadata, app settings and absolute image URLs |
| apps.json | Owned installations array with type, app and credential IDs, authenticated transfer envelope, selected calendars and destination calendar bindings |
| bookings.json | Hosted bookings array from export time minus 24 calendar months onward, all statuses including upcoming, unconfirmed, cancelled and recurring, UID, management identifiers, times, status, type ID, attendees, responses, linked answers and references |
| webhooks.json | Owned subscriptions array with ID, optional type ID, destination, triggers and payload template |

Read a consistent snapshot using owner predicates on every section and Booking.userId for hosts. Scope answer joins to that set. Never export passwords, MFA material, recovery codes, account API keys, OAuth clients, raw grants, team credentials or delivery history. Sanitize nested metadata. Export leaves source scheduling records unchanged.

Reject duplicate paths, traversal, extra entries, corrupt CRC, encrypted archives, oversized compressed or expanded totals, unsupported versions, duplicate JSON keys or ambiguous IDs and invalid relationships with a section code. Count profile as one and schedule groups by total rows. Permit lower event-type and booking counts down to zero. Warn and skip dependent bindings lacking a retained parent. Never promote an orphaned event webhook to account scope. See [transfer decisions](../research.md).
