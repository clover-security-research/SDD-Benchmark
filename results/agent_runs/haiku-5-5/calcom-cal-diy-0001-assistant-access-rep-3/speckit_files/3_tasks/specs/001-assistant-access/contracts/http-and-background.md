# Contract: HTTP routes, chat payloads and background jobs

## 1. Public action page (chat Accept / Decline)

**Route**: `apps/web/app/(use-page-wrapper)/assistant/action/[token]/page.tsx` (server component; no permission check in `layout.tsx`).

**URL**: `GET /assistant/action/{token}`
- Token: `base64url(payload) + "." + base64url(hmac)`, where `payload = { b: bookingUid, a: "ACCEPT" | "DECLINE", d: delegationId, e: expiresAtEpochSeconds }`.
- HMAC: SHA-256 over the payload with a key derived from `CALENDSO_ENCRYPTION_KEY` and the label `assistant-action-link`. Compared with `timingSafeEqual`.
- `e` is the booking start time, so the link stops working when the booking starts (FR-047).

**GET behaviour**: verifies the signature and the current booking state. Renders:
- If valid and the booking is still `PENDING`: a page naming the principal, the event, the time (in the principal's time zone) and one button, "Accept" or "Decline" (decline also shows a reason field).
- If the booking is no longer pending, or the link has expired: the current booking status and no action button (spec US4 scenario 3).
- GET never changes state (research.md §9). Link-preview bots that GET the URL cause no change.

**POST behaviour**: `POST /assistant/action/{token}` (form action, same token). Re-verifies the signature and state inside one DB transaction, then calls the existing confirm or decline handler with actor = the delegation's assistant (if signed in) or "chat link" (if not). Idempotent: a second POST returns the current state and does not repeat the effect (spec US4 scenario 3).

**Auth**: not required (FR-046). The token is the credential. Tokens are bound to one booking and one action.

**Logging**: the token, the URL and any part of it are never logged (FR-054). Log only the outcome, the booking uid and the delegation id.

## 2. Chat message payload

Built by `packages/features/assistant-access/lib/chat/formatters/`. One formatter per `AssistantChatKind`. Each formatter takes the same input:

```ts
type ChatNotificationInput = {
  event: "NEW_REQUEST" | "CANCELLATION" | "RESCHEDULE";
  principal: { name: string; timeZone: string };
  eventType: { title: string };
  startTime: Date;            // formatted in principal.timeZone
  attendee: { name: string; email: string };
  bookingQuestionAnswers: { label: string; value: string }[]; // only fields marked "show in notifications"
  links: { reschedule: string; cancel: string };
  actions?: { accept: string; decline: string }; // only for NEW_REQUEST while PENDING (FR-046)
};
```

**Content rules** (FR-045): all of the above fields appear in every format. Times are in the principal's time zone (spec Edge Cases, Time zones).

**Format per kind** (decision in research.md §7):
- `SLACK`: Block Kit `section` + `actions` with `url` buttons (link buttons, not interactive callbacks).
- `GOOGLE_CHAT`: Cards v2 `cardsV2` with `buttonList`.
- `MICROSOFT_TEAMS`: Adaptive Card 1.4 in an `attachments` envelope with `Action.OpenUrl`.
- `MATTERMOST`, `ROCKET_CHAT`: Slack-compatible `attachments` with `actions` (URL buttons).
- `ZULIP`: incoming webhook `content` in Markdown with links.
- `GENERIC_JSON`: the `ChatNotificationInput` object as JSON, with `actions` as URLs.

Each formatter has a unit test with a snapshot of the payload.

## 3. Sample message (`assistant.chat.sendSample`)

Sends a fixed sample using the `GENERIC_JSON`-shaped input with the event label "Sample message". Result shape per `trpc-viewer-assistant.md`. Uses the same delivery function as real notifications, so the result reflects real delivery.

## 4. Chat delivery task

**Module**: `packages/features/assistant-access/lib/tasker/`
- `AssistantChatTasker.ts`: Tasker subclass, `.trigger()` when async (ENABLE_ASYNC_TASKER on).
- `AssistantChatSyncTasker.ts`: inline fallback.
- `trigger/config.ts`: queue `assistant-chat`, `concurrencyLimit: 20`, `retry: { maxAttempts: 3, factor: 2, minTimeoutInMs: 60000, maxTimeoutInMs: 300000, randomize: true }` (FR-048, about 10 minutes total).
- `trigger/schema.ts`: `{ delegationId: uuid, event, bookingUid, attempt }`. The payload carries ids only; it does not include the webhook URL (the task reads it, decrypts it and discards it after the call).

**Per attempt**:
- Timeout 10 s.
- Redirects followed, each hop re-validated (FR-042, research.md §8).
- Records `lastDeliveryStatus`, `lastDeliveryAt`, and logs `{ delegationId, kind, httpStatus, latencyMs, attempt, outcome }` (FR-054). Never logs the URL.
- After the last attempt fails: logs the failure. The booking and the principal's email are not affected (FR-048).

**Once per delegation** (FR-050): the dispatch key is `(bookingUid, event, delegationId)`. When several assistants share a channel, each delegation still delivers once. The "first person to act wins" rule is enforced by the accept and decline handlers' state checks, not by the delivery.

## 5. Daily digest

**Task**: `schedules.task({ id: "assistant-access.digest", cron: "0 * * * *", timezone: "UTC" })` in `packages/features/assistant-access/lib/tasker/digest/`.

**Per run**:
1. Load active delegations with `digestEnabled = true` in batches (keyset pagination on `id`), selecting only the fields needed.
2. For each assistant's time zone, compute the local hour. Skip unless local hour is `07`.
3. Skip if `digestLastSentOn` equals today's local date.
4. Build the digest for that principal: pending requests, upcoming bookings, recent cancellations. Skip the send if all three are empty (FR-049).
5. Send via the existing email manager (FR-051). Set `digestLastSentOn` to today's local date.

**Email templates**: new templates under `packages/emails/templates/assistant-*.ts` that extend `_base-email.ts`. Invitation, now-your-assistant, removed, left, and digest. The sender is the instance's configured sender (FR-051).

## 6. Email subjects and recipients (FR-051)

| Email | To | Trigger |
|---|---|---|
| Invitation | Invited address | `assistant.invite`, `assistant.resend` |
| Now your assistant | Principal | Invitation accepted (FR-010) |
| Removed | Assistant | `assistant.remove` (FR-033) |
| Left | Principal | `assistant.leave` (FR-034) |
| Digest | Assistant | Digest task |

Bodies never contain join codes, links or channel addresses in logs; the invitation email carries the accept link only (not the code).
