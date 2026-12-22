# Contract: Notifications (Chat, Digest, Email) and Log Events

**Feature**: `001-assistant-access` | **Requirements**: FR-032–FR-039, FR-042, FR-043 | **Design**: [research.md R13–R19, R21](../research.md)

## 1. Trigger events

| Event | Source hook | Preference flag | Accept/Decline links |
|---|---|---|---|
| `NEW_REQUEST` | `BookingEventHandlerService.onBookingCreated` when status `PENDING`; `handleBookingRequested` (after payment) | `notifyNewRequest` | Yes (`AssistantActionLink`, surface `CHAT_LINK`) |
| `NEW_BOOKING` | `onBookingCreated` when status `ACCEPTED` | `notifyNewRequest` | No |
| `CANCELLATION` | `handleCancelBooking`, `requestReschedule` | `notifyCancellation` | No |
| `RESCHEDULE` | `onBookingRescheduled` | `notifyReschedule` | Yes, if the new booking is `PENDING` |

Recurring series: only the first occurrence produces a message, and the message is marked recurring. There is one task per (delegation, booking, event, booking `updatedAt`). Idempotency uses `Task.referenceUid`.

## 2. Message content (all channels)

Every message includes:
- **Principal**: display name.
- **Event**: event-type title (or booking title if there is no event type).
- **When**: start to end, formatted in the **principal's** `timeZone`, with the time-zone abbreviation, using `Intl.DateTimeFormat` with the assistant's locale.
- **Attendee**: name and email of the primary attendee, plus "+N more".
- **Answers**: label and value for booking fields with `showInAssistantNotifications === true` only. Values are truncated to 300 characters each and the answers block to 1,500 characters.
- **Links**:
  - `NEW_REQUEST` (and pending `RESCHEDULE`): `Accept` → `/assistants/action/<token>?intent=accept`, `Decline` → `/assistants/action/<token>?intent=decline`. `intent` only preselects the button on the page; it never acts.
  - All events: `Reschedule` → `/reschedule/<bookingUid>`, `Cancel` → `/booking/<bookingUid>?cancel=true`.

**Escaping**: every user-controlled string is escaped for the target syntax before it is interpolated. This covers attendee name and email, answer labels and values, and event title.

| Kind | Escaping |
|---|---|
| Slack, Zulip | `&`→`&amp;`, `<`→`&lt;`, `>`→`&gt;` (neutralizes `<!channel>`, `<url\|text>`) |
| Mattermost, Rocket.Chat, Google Chat | Markdown-escape ``\ ` * _ [ ] ( ) # + - ! \| > ~``; break `@all`/`@here`/`@channel` mentions with a zero-width joiner |
| MS Teams (Adaptive Card) | `TextBlock` text with Markdown characters escaped; links only through `Action.OpenUrl` |
| Generic JSON | Raw values in JSON strings (consumer responsibility) |

## 3. Payload per channel kind

Placeholders: `{title}`, `{when}`, `{principal}`, `{attendee}`, `{answers}`, `{acceptUrl}`, `{declineUrl}`, `{rescheduleUrl}`, `{cancelUrl}`, `{headline}`. Example headline: "New request for Dr. Erik Lund".

**Slack**: `POST` `application/json`

```json
{
  "text": "{headline}: {title} — {when}",
  "blocks": [
    { "type": "section", "text": { "type": "mrkdwn", "text": "*{headline}*\n*{title}*\n{when}\n{attendee}\n{answers}" } },
    { "type": "actions", "elements": [
      { "type": "button", "text": { "type": "plain_text", "text": "Accept" }, "url": "{acceptUrl}", "style": "primary" },
      { "type": "button", "text": { "type": "plain_text", "text": "Decline" }, "url": "{declineUrl}", "style": "danger" },
      { "type": "button", "text": { "type": "plain_text", "text": "Reschedule" }, "url": "{rescheduleUrl}" },
      { "type": "button", "text": { "type": "plain_text", "text": "Cancel" }, "url": "{cancelUrl}" }
    ] }
  ]
}
```

**Mattermost / Rocket.Chat / Zulip (Slack-compatible endpoint) / Google Chat**: `{ "text": "**{headline}**\n**{title}**\n{when}\n{attendee}\n{answers}\n[Accept]({acceptUrl}) · [Decline]({declineUrl}) · [Reschedule]({rescheduleUrl}) · [Cancel]({cancelUrl})" }`. Slack and Zulip use `<url|label>` link syntax instead of Markdown links.

**Microsoft Teams (Workflows webhook)**:

```json
{ "type": "message", "attachments": [ { "contentType": "application/vnd.microsoft.card.adaptive", "content": {
  "$schema": "http://adaptivecards.io/schemas/adaptive-card.json", "type": "AdaptiveCard", "version": "1.4",
  "body": [ { "type": "TextBlock", "weight": "Bolder", "text": "{headline}" },
            { "type": "FactSet", "facts": [ {"title": "Event", "value": "{title}"}, {"title": "When", "value": "{when}"}, {"title": "Attendee", "value": "{attendee}"} ] },
            { "type": "TextBlock", "wrap": true, "text": "{answers}" } ],
  "actions": [ { "type": "Action.OpenUrl", "title": "Accept", "url": "{acceptUrl}" },
               { "type": "Action.OpenUrl", "title": "Decline", "url": "{declineUrl}" },
               { "type": "Action.OpenUrl", "title": "Reschedule", "url": "{rescheduleUrl}" },
               { "type": "Action.OpenUrl", "title": "Cancel", "url": "{cancelUrl}" } ] } } ] }
```

**Generic JSON**: versioned, so the schema can change without breaking consumers.

```json
{
  "version": 1,
  "event": "NEW_REQUEST | NEW_BOOKING | CANCELLATION | RESCHEDULE",
  "sentAt": "ISO-8601",
  "principal": { "name": "string", "timeZone": "IANA" },
  "booking": { "uid": "string", "title": "string", "startTime": "ISO-8601", "endTime": "ISO-8601",
               "status": "PENDING | ACCEPTED | CANCELLED | REJECTED",
               "attendees": [ { "name": "string", "email": "string" } ],
               "answers": [ { "label": "string", "value": "string" } ] },
  "links": { "accept": "url|null", "decline": "url|null", "reschedule": "url", "cancel": "url" }
}
```

The sample message (`sendSample`) uses the same formatter with a fixed fake booking: headline "Sample message from Cal.diy", attendee "Sample Attendee <sample@example.com>", and no real links.

## 4. Delivery semantics

| Aspect | Contract |
|---|---|
| Transport | `safeOutboundRequest` (research R13): DNS pinned, redirects ≤ 3 and each re-checked, 5 s connect / 10 s total timeout, body ≤ 32 KB |
| Success | HTTP 2xx. Slack and Mattermost also treat a body of `ok` or empty as success. Others: any 2xx |
| Retry | At most 3 attempts in total: t0, t0+2 min, t0+10 min. Retries on network errors, 429 and 5xx. No retry on other 4xx or a policy refusal |
| Give-up | Log `assistant-access.chat.delivery-failed` (warn); no further notification for that event (US4-7) |
| Re-validation before each attempt | Flag on; delegation `ACTIVE`; both users unlocked; the preference still opts in; channel configured |
| Sample | Synchronous; returns `{status, bodyPreview ≤ 2 KB plain text, latencyMs}` or `errorKey` |

## 5. Daily digest email

- **Schedule**: hourly cron. An assistant is eligible when their local time (`User.timeZone`) has hour 7, `digestEnabled` is true on ≥ 1 active delegation, and `lastDigestSentAt` is more than 20 h ago.
- **Content**, grouped per principal (principal name, avatar, time zone):
  - Needs action: pending requests, each with Accept/Decline (`DIGEST_LINK`), Reschedule and Cancel links.
  - Today: accepted bookings today in the principal's time zone.
  - Cancelled since the last digest.

  Field rules are the same as §2, with HTML escaping.
- **Empty**: if no principal has any items, no email is sent and `lastDigestSentAt` is still updated.
- **Template**: `AssistantDigestEmail`, with the instance's existing sender and layout.

## 6. Transactional emails

All are `BaseEmail` subclasses in `packages/emails/templates/` with React templates in `packages/emails/src/templates/`. Strings use i18n keys under `assistant_access_*`.

| Template | To | When | Key content |
|---|---|---|---|
| `AssistantInviteEmail` | invited address | invite, resend | Principal name, level, label, Join link, expiry date. **No join code** (the code is for phone use) |
| `AssistantActivatedEmail` | principal | delegation becomes `ACTIVE` | "‹Assistant› is now your assistant (‹Level›)" (US1-2, FR-014) |
| `AssistantAwaitingConfirmationEmail` | principal | link mismatch or code join | Requester name and email, method, Confirm/Reject link to `/settings/assistants` (FR-008) |
| `AssistantConfirmationRejectedEmail` | requester | principal rejects | "‹Principal› did not confirm your request" |
| `AssistantRemovedEmail` | assistant | principal removes | Principal name |
| `AssistantLeftEmail` | principal | assistant leaves | Assistant name |
| `AssistantDigestEmail` | assistant | §5 | §5 |

Existing attendee emails get an optional line when `calEvent.assistantActor` is set (research R11): `assistant_access_action_on_behalf` = "{{action}} by {{assistantName}} on behalf of {{principalName}}".

## 7. Log events

The sub-logger prefix is `["assistant-access"]`. **Forbidden fields in every event**: webhook URL, invitation token, action-link token, join code, cookie content, attendee answers.

| Event | Level | Fields |
|---|---|---|
| `invite.created` / `invite.resent` / `invite.cancelled` | info | delegationUuid, principalId, level |
| `join.attempt` | info / warn on failure | userId, method (`LINK` or `CODE`), outcome (`ACTIVE`, `AWAITING`, `INVALID`, `EXPIRED`, `UNAVAILABLE`, `LOCKED`, `SELF`, `DUPLICATE`), ipHash |
| `join-code.account-locked` / `join-code.instance-lock` | warn / error | userId (account) / failureCount (instance) |
| `join.confirmed` / `join.rejected` | info | delegationUuid |
| `level.changed` | info | delegationUuid, from, to |
| `delegation.ended` | info | delegationUuid, reason |
| `acting-as.switch` | info | assistantId, delegationUuid, direction (`IN`, `OUT`, `SWITCH`) |
| `acting-as.refused` | warn | assistantId, delegationUuid?, reason (`NOT_ALLOWED_AT_LEVEL`, `DELEGATION_INACTIVE`, `FLAG_OFF`, `LOCKED`, `IMPERSONATION`, `MISMATCH`), procedure or path |
| `chat.delivered` / `chat.delivery-failed` | info / warn | delegationUuid, channelKind, hostHash, status, latencyMs, attempt |
| `chat.destination-refused` | warn | delegationUuid, channelKind, hostHash, reasonKey |
| `action-link.used` / `action-link.refused` | info | delegationUuid, bookingUid, action / state |
| `digest.sent` | info | assistantId, principalCount, itemCount |
