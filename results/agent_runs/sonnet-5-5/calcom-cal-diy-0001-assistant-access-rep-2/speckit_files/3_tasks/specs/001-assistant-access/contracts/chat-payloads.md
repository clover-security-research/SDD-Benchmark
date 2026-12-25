# Contract: Chat destinations and message payloads

## Canonical notification model (internal)

```text
AssistantNotification {
  event: BOOKING_REQUESTED | BOOKING_CANCELLED | BOOKING_RESCHEDULED | SAMPLE
  principalName, eventTypeTitle,
  startTime, endTime, timeZone (principal's), formattedWhen (principal's TZ),
  attendee: { name, email },
  answers: [{ label, value }]          // only booking questions flagged "show in notifications"
  links: { reschedule, cancel }        // existing manage pages
  actions?: { accept, decline }        // only BOOKING_REQUESTED needing confirmation; confirm-page URLs
}
```

Strings are localized with the assistant's locale; times use the principal's time zone. Answers are truncated to 500 chars each, total message ≤ 3000 chars; no secrets, no tokens other than the single-use action URLs.

## Per-provider rendering (one formatter each in `packages/features/assistant-access/lib/chat/providers`)

| Kind | Body | Interactivity |
|---|---|---|
| `SLACK` | Block Kit: `section` fields + `actions` block with link buttons (Accept primary, Decline danger) | URL buttons only |
| `GOOGLE_CHAT` | Cards v2 with `buttonList` (`openLink`) | URL buttons |
| `MS_TEAMS` | Adaptive Card in the webhook envelope with `Action.OpenUrl` | URL actions |
| `MATTERMOST` | `{ text, attachments:[{ fields, actions? }] }` using Markdown links (link-style, no integration URL callbacks) | Markdown links |
| `ROCKET_CHAT` | Slack-compatible `{ text, attachments }` | Markdown links |
| `ZULIP` | Incoming webhook `{ content }` Markdown (Zulip webhook URL embeds bot key and stream) | Markdown links |
| `GENERIC_JSON` | `{ version: 1, event, principal, eventType, start, end, timeZone, attendee, answers, links, actions? }` | URLs in JSON |

Providers' interactive callbacks (Slack `interactivity`, Teams bot actions) are intentionally not used; all buttons are plain links so each click opens the confirm page (FR-034).

## Delivery behaviour

- Method `POST`, `Content-Type: application/json`, `User-Agent: Cal.diy-Assistant/1`, no cookies/auth headers, never forwarded across redirects.
- 5 s total timeout, ≤3 redirect hops (301/302/307/308); every hop re-validated (scheme, DNS, address class, allow-list); the connection is pinned to the validated address.
- Response body read up to 16 KiB then discarded; only status stored (samples return body live).
- Success = HTTP 2xx. Attempts at +0, +2 min, +10 min; after the third failure status `FAILED` with `lastHttpStatus`/scrubbed `lastError` (no URL).
- Fan-out: one message per ACTIVE delegation whose assistant enabled the event and has a destination; delivery tasks are independent.

## Address policy (FR-030)

| Class | Default | With admin allow-list |
|---|---|---|
| Public unicast | allowed | allowed |
| RFC1918, ULA `fc00::/7`, CGNAT | refused | allowed if hostname or resolved IP matches an entry |
| Loopback, link-local, unspecified, cloud metadata (`169.254.169.254`, `metadata.google.internal`, …), IPv4-mapped forms | refused | **refused** |
| Hostname on allow-list resolving to a refused class | refused | refused |

Plain `http://` is accepted only for allow-listed internal hosts.

## Sample message contract

Request: `viewer.assistants.sendSampleMessage({ delegationId })`. Posts a `SAMPLE` notification immediately (no retries). Response `{ httpStatus, body, truncated }`; transport/validation failures return `{ error: { code, message } }` with a human explanation (e.g. "Private network addresses are not permitted on this instance"). Visible only to the caller; rate-limited; body never logged or stored.
