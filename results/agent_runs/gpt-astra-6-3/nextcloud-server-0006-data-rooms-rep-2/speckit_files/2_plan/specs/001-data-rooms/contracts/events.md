<!--
SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors
SPDX-License-Identifier: AGPL-3.0-or-later
-->

# Activity, audit and outbound HTTP

Commit events with successful operations. Bind document and page reads to a view ID and snapshot attribution at read time. Publish only to current deal accounts through OCP Activity with membership rechecked on display. Room Activity and CSV use identical filters and stable time/ID order. CSV columns are event ID, UTC time, type, actor, group, visitor email, document, number, page and visible milliseconds. Quote fields and neutralize spreadsheet formulas. Page views and duration updates remain local.

POST application/json to the single configured HTTP(S) URL. Example document event follows.

```json
{"id":"evt_17","type":"document.view","room":"room_2","time":"2027-02-04T12:00:00Z","group":"A","email":"jana@example.org","number":"4.2.7"}
```

Types are sign_in, nda.accept, document.view, download and room.close. Omit inapplicable fields. Include NDA revision for acceptance and manual/deadline cause for closure. With a secret set X-Data-Room-Signature to sha256= followed by lowercase hex HMAC-SHA256 over exact UTF-8 body bytes. Keep event ID and bytes stable across retries. Consumers deduplicate by ID.

Validate URL on save and again on every test and delivery. Reject credentials, redirects and unapproved addresses, enforce TLS verification and connection-time egress policy. Sample uses synthetic fields and test=true with the same signing rules. Return status and at most 4 KiB plain text escaped for display or a sanitized transport error. Never log secrets or response bodies.

Lease due rows atomically. Send immediately in background, retry transport failures and non-2xx at +5, +15 and +30 minutes from first attempt. Record terminal failure after four attempts. Run workers at least once per minute. Never replay to a changed endpoint.

Emit administrative audit with actor, UTC time, subject and action for defaults, room creation/deletion/open/close, group creation/deletion, grant edits, invitations/removals with inviter, and endpoint changes with redacted address. Distinguish scheduled system actor from manual UID.

For a reporting window count room creations, distinct verified visitors per room and fraction of rooms with a configured webhook at snapshot. Measure selection to first stamped image decode with browser monotonic time once per view. Report median and nearest-rank p95 in milliseconds, sample count and failures separately. Keep aggregate metrics local and exclude previews.
