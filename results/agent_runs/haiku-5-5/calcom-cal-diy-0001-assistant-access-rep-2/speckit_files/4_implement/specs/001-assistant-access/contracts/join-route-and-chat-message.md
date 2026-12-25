# Contract: Public join route and outbound chat message

Two external interfaces: the invitation link that people open in a browser, and the JSON or chat-formatted message sent to a team chat's incoming webhook.

---

## 1. Join route

**Route**: `GET /assistants/join/<token>` (`apps/web/app/assistants/join/[token]/page.tsx`)

**Behaviour**

| Visitor | Result | Spec |
|---------|--------|------|
| Signed out | Redirect to the existing sign-in page with `callbackUrl=/assistants/join/<token>`. Sign-up is offered from the same page. | FR-003 |
| Signed in, token valid and pending | Shows the principal's name and the access level, with an Accept button. Accept calls `assistants.acceptByToken`. | FR-002 |
| Signed in, token unknown, expired, cancelled or already used | Generic page: "This link is not valid or has expired." No detail about which case applies. | FR-007, Edge Cases |
| Signed in, already an active assistant of this principal | "You already have access to this calendar." | Edge Cases |

**Headers**: `Referrer-Policy: no-referrer` on this route, because the token is a credential in the URL. Also ensure the token is not logged. The access log and analytics must not record the path segment.

**Token format**: 32 random bytes, base64url, 43 characters. Validated with a regex before any database lookup.

---

## 2. Chat message

Sent by `ChatDeliveryService` as an HTTP `POST` with `Content-Type: application/json`, using the per-channel formatter. The content is the same for every channel. Only the envelope differs.

### Logical content (FR-047, FR-048)

| Field | Source | Notes |
|-------|--------|-------|
| `title` | "New booking request" / "Booking cancelled" / "Booking rescheduled" | Localised with `t()` for the instance default language. |
| `principalName` | `User.name` (principal) | FR-047. |
| `eventTypeTitle` | `EventType.title` | |
| `startLocal` | Booking start, formatted in the principal's `User.timeZone` | Times are in the principal's time zone (Assumptions). Uses the repository's existing time-zone formatting helper, not raw `Date.toString()`. No new dependency is added (plan.md, Constitution Check). The exact helper is confirmed in tasks. |
| `attendee` | `{ name, email }` of the primary attendee | FR-047. |
| `answers` | Booking-question answers marked "show in notifications" | FR-047. Omitted if none are marked. |
| `links.accept` | Existing "New booking request" accept URL for the principal | FR-048. Same token, expiry and single-use rules (Assumptions). Shown only while the booking is `PENDING`. |
| `links.decline` | Existing decline URL | FR-048. Same rules as accept. Shown only while `PENDING`. |
| `links.reschedule` | Booking's existing manage page | FR-048. Always shown. |
| `links.cancel` | Booking's existing manage page (cancel action) | FR-048. Always shown. |

### Channel envelopes

| `channelKind` | Envelope |
|---------------|----------|
| `SLACK` | `{ "text": "<fallback>", "blocks": [ … section, actions with url buttons … ] }` |
| `GOOGLE_CHAT` | `{ "text": "<fallback>", "cardsV2": [ … ] }` |
| `MICROSOFT_TEAMS` | Adaptive Card `{ "type": "message", "attachments": [ { "contentType": "application/vnd.microsoft.card.adaptive", "content": { … } } ] }` |
| `MATTERMOST` | `{ "text": "<markdown>", "attachments": [ … actions … ] }` (Mattermost accepts Slack-compatible payloads) |
| `ROCKET_CHAT` | `{ "text": "<markdown>", "attachments": [ … ] }` |
| `ZULIP` | `{ "content": "<markdown>" }` (Zulip incoming webhook) |
| `GENERIC_JSON` | The logical content as plain JSON, no envelope. |

Every envelope includes a plain-text `fallback` containing the same links, so a client that cannot render blocks still shows the actions (SC-006 spirit; Story 5).

### Delivery rules

- Method: `POST`. Redirects: followed manually, up to 5 hops, per R10. 307 and 308 keep the body. 301, 302 and 303 re-send as POST.
- Timeout: 10 seconds per attempt.
- Success: any 2xx. Non-2xx codes other than 408 and 429 are permanent failures. 408, 429, 5xx, timeouts and network errors are retried per R11.
- The response body is stored truncated to 500 characters, with the destination URL removed (FR-043; see `data-model.md`, `AssistantChatDeliveryRecord`).
- The message is posted once per assistant configured for that channel (Edge Cases, `#reception` scenario). Deliveries are independent.

### Stale request rule (Edge Cases)

If the booking is no longer `PENDING` when the delivery runs, the message is still posted but the Accept and Decline links are removed. The message says "This request was already handled."

### Sample message (FR-043)

Posts the same envelope with `eventKind = SAMPLE`, a placeholder principal name, and no booking links. Runs synchronously and returns the status, latency and truncated response body to the caller.
