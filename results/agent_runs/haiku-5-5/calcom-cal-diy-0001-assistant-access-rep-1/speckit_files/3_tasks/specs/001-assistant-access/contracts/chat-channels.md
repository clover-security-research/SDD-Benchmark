# Contract: Chat channel delivery

**Scope**: Outbound messages from Cal.diy to an assistant's configured incoming-webhook URL. Covers FR-039 to FR-049 and the retry and status rules.

## Triggers

| Event | Source | Sent to | Gate |
|-------|--------|---------|------|
| `NEW_REQUEST` (booking requires confirmation) | Booking creation path | Each `ACTIVE` delegation with `notifyNewRequest = true` and a configured channel | Booking status is pending |
| `CANCELLED` | Booking cancellation | Each with `notifyCancellation = true` | Booking is cancelled |
| `RESCHEDULED` | Booking reschedule | Each with `notifyReschedule = true` | Booking is rescheduled |
| `SAMPLE` | `viewer.assistantChannel.sendSample` | The one channel | Caller is the assistant |

A removed (`REVOKED`, `LEFT`) or flag-off delegation produces no message (spec US7 scenario 3, FR-036). A request arriving while notifications are disabled still appears in the inbox (spec edge case).

## Message content (FR-046 to FR-048)

Every formatter receives the same logical model:

```ts
type ChatNotificationModel = {
  eventKind: "NEW_REQUEST" | "CANCELLED" | "RESCHEDULED" | "SAMPLE";
  principalName: string;
  eventTypeTitle: string;
  startLocal: string;            // formatted in the principal's time zone
  timezone: string;              // IANA name of the principal's time zone
  attendee: { name: string | null; email: string };
  bookingQuestionAnswers: { label: string; value: string }[]; // only fields marked "show in notifications"
  links: {
    accept?: string;             // NEW_REQUEST only; /api/verify-booking-token?action=accept&...
    decline?: string;            // NEW_REQUEST only; action=reject
    reschedule: string;          // existing booking reschedule page
    cancel: string;              // existing booking cancel page
  };
};
```

Accept and Decline links are the existing token links (R7). They are shown only when the booking is still pending. Reschedule and Cancel links always point to the existing booking pages.

## Wire format per channel

Every request is `POST <webhookUrl>`, `Content-Type: application/json`, body defined per type below. Timeout 10 s. Redirects followed up to 5 hops; a redirect to a non-HTTP(S) scheme fails the attempt.

| Type | Body | Notes |
|------|------|-------|
| `SLACK` | `{ "text": string }` with Slack mrkdwn; links as `<url|label>` | Incoming webhook. |
| `GOOGLE_CHAT` | `{ "text": string }` with links as `<url|label>` | Incoming webhook. |
| `MICROSOFT_TEAMS` | `{ "text": string }` with plain Markdown links | Teams incoming webhook (the chat product, not the removed Cal.diy Teams feature). |
| `MATTERMOST` | `{ "text": string }` with Markdown links | Incoming webhook. |
| `ROCKET_CHAT` | `{ "text": string }` with Markdown links | Incoming webhook. |
| `ZULIP` | Zulip incoming-webhook form: `{ "topic": string, "content": string }` | Topic defaults to the principal's name. Verify against Zulip docs in PR 5 (R11). |
| `GENERIC_JSON` | Fixed schema below | For custom endpoints. |

Generic JSON schema (documented to operators; version field allows evolution):

```json
{
  "version": 1,
  "event": "NEW_REQUEST",
  "principal": { "name": "Dr. Erik Lund" },
  "eventType": { "title": "Initial consultation" },
  "start": { "local": "2027-03-02T09:00:00+01:00", "timezone": "Europe/Berlin" },
  "attendee": { "name": "Ana Silva", "email": "ana@example.com" },
  "answers": [{ "label": "Reason", "value": "Back pain" }],
  "links": { "accept": "https://…", "decline": "https://…", "reschedule": "https://…", "cancel": "https://…" }
}
```

Links are omitted when not applicable. No delegation id, token, or internal id beyond what the links already carry.

## Response handling and retries (FR-043 to FR-045)

| Result | Outcome | Next step |
|--------|---------|-----------|
| 2xx and body not an error | `SENT` | Update `chatLastStatusCode`, `chatLastStatusAt`, clear `chatLastError`. |
| 2xx but body reports misconfiguration (e.g. Slack `"invalid_payload"`, Mattermost JSON `"status":"error"`) | `FAILED_FINAL` for sample; treated as failure for notifications | Body shown in the sample result (spec edge case). |
| 408, 429, 5xx, network error, timeout | `FAILED_RETRYABLE` | Retry. |
| 4xx other than 408 and 429 | `FAILED_FINAL` | No retry. Status recorded. |
| Redirect loop or >5 hops | `FAILED_FINAL` | Recorded with reason. |

Retry schedule (async tasker): up to 3 retries after the first attempt, at about 1, 3 and 6 minutes after the first failure (≈10 minutes total, FR-045). After the final failure, `chatLastStatusCode` and `chatLastError` are shown to the assistant in channel settings.

Sync tasker (`ENABLE_ASYNC_TASKER=false`): one attempt inline, no retries, outcome recorded.

Every attempt writes one `AssistantChannelDelivery` row and a structured log under the dedicated log category (FR-054), with `latencyMs` for SC-007.

## Shared channels (FR-049)

Each delegation has its own channel setting, so several assistants can point at one URL. Each gets a separate message. The first action on the booking wins; later actions see "already handled" (research R7).

## Security rules

- The URL is decrypted only inside `ChatChannelSender`, for the one delegation being delivered.
- Logs and API responses carry the masked URL only.
- The sender is not reused for any other outbound request (research R4).
