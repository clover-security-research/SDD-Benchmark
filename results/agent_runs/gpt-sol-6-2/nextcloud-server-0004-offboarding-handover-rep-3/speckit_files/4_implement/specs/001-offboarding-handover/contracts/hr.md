<!--
  SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors
  SPDX-License-Identifier: AGPL-3.0-or-later
-->

# HR connector contract

## Setup

Offboarding administrators configure a connector name, product, mapping preset or field selectors, approved callback destinations and default destination. Show the event address and generated secret once on creation or rotation. Rotation immediately replaces the active secret and retains state. Only an instance admin may approve a specific internal middleware destination. The authenticated setup page can submit unsigned sample JSON and inspect a mapping result during Setup. Samples are session-bound and produce no live delivery, plan, activation or callback.

## Production intake and polling

Proposed AppFramework JSON routes under the instance's app base path:

- `POST /apps/offboarding/hr/v1/connectors/{id}/events` accepts a bounded JSON document using the configured mapping. Canonical fields are event ID, action (`create`, `update`, `cancel`), employee primary email, successor primary email, ISO local last working day and optional callback URL. Cancel omits successor and date. Required emails must each match exactly one account. Create upserts the open plan and update/cancel require an editable plan. Reject mapping or policy errors without changing a plan.
- `GET /apps/offboarding/hr/v1/connectors/{id}/events/{eventId}` returns the connector's own receipt and latest status. It includes event ID, plan ID when assigned, status, current step, sanitized message, and callback attempt timestamp and outcome when available.

Both routes require `X-Offboarding-Timestamp` as Unix seconds and `X-Offboarding-Signature` as lowercase hex HMAC-SHA256 with the connector secret. Sign the UTF-8 string formed by joining timestamp, uppercase method, raw request path including any query, and lowercase hex SHA-256 of exact body bytes with LF separators and no trailing LF. For GET use empty body. Verify before mapping or receipt lookup. Accept inclusive ±300 seconds of instance clock. Setup activates on first authenticated valid intake and permits signed polling. Paused and deleted connectors refuse intake and polling. Invalid credentials return 401, an authenticated paused connector returns 403 and unknown connector or event returns 404 as applicable.

A syntactically valid authenticated intake receives 202 with event ID and plan ID when available. An authenticated duplicate returns 200 with original receipt identity and current result even after admin-log rollover. Persist acceptance before responding. Mapping, matching and plan-policy results can complete asynchronously. Retain the original event binding on rejected updates and cancellations. An applied event becomes the callback binding for subsequent plan transitions. Admin history shows at most 500 recent records with bounded redacted mapped fields and delivery diagnostics.

## Callbacks

POST JSON with event ID, plan ID, plan status, step and sanitized message. Give each logical status notification a stable delivery ID across retries. Use the accepted event override or current approved default and validate approval on every attempt. Treat 2xx as acknowledgement. Enforce exact approved HTTPS destination scope, normalized host, port and path, address policy and connection-time address verification. Disable automatic redirect following and reauthorize each permitted hop. Pause suspends attempts and deletion stops them. Rejected destinations cause zero outbound requests and a sanitized result is visible to polling.

Retry transient failures after 1, 5, 15 and 60 minutes, then hourly within 24 hours of the initial attempt. Polling exposes outcome and last attempt time. Keep callback diagnostics bounded and redact credentials and response content.
