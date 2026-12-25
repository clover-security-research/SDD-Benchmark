# Version 1 portable archive

A native export is a ZIP attachment with extension `.calmove`. Use UTF-8 JSON, RFC 3339 timestamps with offsets, IANA time zone names and stable source record IDs. The seven root entries below are mandatory even when empty. Reject duplicate entries, unknown names, nested paths, links, encrypted ZIP entries, unsupported versions and invalid required identity fields before preview. Do not extract to filesystem paths supplied by the archive.

| Entry | Shape and semantics |
| --- | --- |
| manifest.json | Object with formatVersion (1), canonical source URL, export ID, exportedAt, sourceUserId, section counts and optional signed identity evidence. Treat counts as export-time information. |
| profile.json | One object for sourceUserId. Carry username, email, verification evidence reference, access proposals, absolute image URLs and portable settings. Classify user fields by portability at schema-review time. Fail a schema coverage test when a new field lacks a classification. Never serialize a whole User row. |
| schedules.json | Object containing arrays of owned schedules, availability rules and overrides, travel schedules and out-of-office entries, with source references and default schedule identity. |
| event-types.json | Array of personally owned types with source IDs, slugs, mapped schedules, localized field values, locations, fields, limits, metadata, app settings and absolute image URLs. |
| apps.json | Object with connections, selectedCalendars and destinationCalendars. Connections carry app ID, provider type, source credential ID and an optional authenticated transfer envelope. Reference IDs are local to the source. Distinguish multiple accounts at one provider. |
| bookings.json | Array filtered by host ID and end time on or after the instant 24 calendar months before snapshot time, including all statuses and future occurrences. Carry UID, recurrence, times, status, event type, responses, attendees, seat identifiers and provider references. |
| webhooks.json | Array of owned subscriptions with source ID, URL, triggers, applicable event type and payload template. Omit signing secrets and delivery history. Destination starts each restored subscription disabled. |

Removing array elements never deletes local counterparts. Resolve relationships only through the scoped mappings in [the data model](../data-model.md). Separate signed source ownership evidence for sensitive grant and booking identifiers from editable fields, so subsetting preserves proofs. For an untrusted issuer, require independent source authentication before adopting an existing public booking identifier (for example a scoped ownership attestation verified with the authenticated source over a trusted transport). Report unproven identifiers without claiming them. Source URL text alone establishes no trust.

Use a standard authenticated envelope for each grant with associated source and provider identity, opened using the owner transfer code. The file alone exposes private scheduling data and must receive bearer-level protection. The source retains a locally sealed code only as long as its active export. After confirmation the destination needs only its own sealed input. Missing grant material yields an itemized reconnect result.
