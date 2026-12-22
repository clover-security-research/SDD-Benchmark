<!-- SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors
     SPDX-License-Identifier: AGPL-3.0-or-later -->
# HR connector HTTP v1

Base path is `/index.php/apps/offboarding/api/v1/connectors/{connectorId}` relative to the Nextcloud installation. Use HTTPS and JSON. Connector ID identifies the signing credential and scope.

## Signing

Send `X-Offboarding-Timestamp` as Unix seconds and `X-Offboarding-Signature` as lowercase hex HMAC-SHA256 using the issued secret as text. Sign the UTF-8 newline-joined HTTP method, origin-form request path, timestamp and lowercase SHA-256 hex digest of the exact body bytes. Use the empty body digest for GET. These endpoints accept no query string. Verify in constant time with at most 300 seconds absolute skew. Requests signed with a replaced secret fail, including polling. Pause and deletion block submission, polling and callbacks. Setup sample validation uses an admin session and leaves plans and connector state unchanged.

## Submit an event

`POST /events` takes an object mapped by the connector's validated preset and fields into:

| Field | Type |
|---|---|
| `eventId` | Required opaque URL-safe string, 1–128 characters, unique within connector |
| `action` | `create`, `update` or `cancel` |
| `employeeEmail` | Required primary email |
| `successorEmail` | Required primary email for create/update |
| `lastWorkingDay` | Required local `YYYY-MM-DD` for create/update |
| `callbackUrl` | Optional exact approved destination |

Authenticated valid input returns HTTP 202 with a receipt containing `eventId`, `outcome` (`accepted`, `unmatched`, `rejected`) and `planId` if accepted. Repeat identical normalized submissions return the original receipt and perform no new side effects. Reuse with different normalized input returns 409. Return 400 for malformed input and 401 for missing or invalid authentication. Return 403 for a valid credential on an inactive connector other than Setup event intake. Missing or ambiguous email matches are unmatched. An existing plan owned by another source or an update/cancel without an owned amendable open plan is rejected. A valid event activates Setup even when business processing records unmatched or rejected.

## Poll and receive callbacks

`GET /events/{eventId}` returns the receipt plus latest applicable plan status, current step, message, callback status, last attempt UTC time, last HTTP status and up to 2 KB of redacted diagnostics. Unknown or other-connector IDs return 404. Polling works in Live state.

For each committed status transition, POST JSON with `eventId`, `planId`, `status`, `currentStep`, `message` and a monotonic `sequence` for the plan. Use the most recent accepted event and its approved override or the connector default at transition time. Retries keep the same sequence and destination, subject to current approval. The receiver deduplicates by plan and sequence. Treat 2xx as success. Follow only explicitly approved redirects and revalidate destination policy at each hop. Retry after 1, 5, 15 and 60 minutes, then hourly, within 24 hours of the first attempt. Paused connectors suppress delivery and can resume eligible pending deliveries within the original window. Deleted connectors terminate pending callbacks.
