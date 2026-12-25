# Contract: Bounce notice

**Feature**: [../spec.md](../spec.md) | **Plan**: [../plan.md](../plan.md) (D-9) | **Inbound rules**: [inbound-mail.md](inbound-mail.md)

The email the gateway sends to an authenticated sender when mail is refused. It is the only outbound mail this feature adds.

## Envelope

- **From**: the gateway's no-reply identity (`settings.NOREPLY_EMAIL_ADDRESS` via `FromAddress`), per the spec Assumptions.
- **To**: the authenticated sender's address only (never an address that failed authentication; FR-030).
- **Reply-To**: none. A reply to a bounce must not re-enter the gateway.
- **Subject**: fixed template per reason, English only (spec Assumptions).
- **Headers**: `Auto-Submitted: auto-replied` (RFC 3834) so that the sender's client and our own gateway recognize it as automated (FR-030 loop prevention).

## Body content

Required in every bounce:

1. The reason, in one sentence (FR-028).
2. The original message's subject and body as the sender wrote them, quoted. Content from any channel message other than the sender's own original message is never included (FR-031).
3. The resolved target:
   - the channel name only if the sender can access that channel (FR-029);
   - otherwise the text "a channel you cannot access" (FR-029).

Reason texts (English; final wording reviewed with product):

| Reason code | Text |
|---|---|
| `no_account` | No Zulip account in this organization matches your email address. |
| `multiple_accounts` | More than one Zulip account matches your email address. Contact an administrator of this organization. |
| `deactivated` | Your Zulip account is deactivated, so it cannot post by email. |
| `channel_disabled` | This channel does not accept email. |
| `channel_replaced` | This email address is no longer valid for this channel. Use the current address shown in the channel settings. |
| `not_permitted` | You cannot post to this channel. |
| `rate_limited` | You have sent too many emails to this organization in the last hour. |
| `reply_wrong_user` | This reply address was issued to another user, so you cannot reply with it. |
| `reply_unavailable` | The message you are replying to is no longer available, or you no longer have access to its channel. |
| `multi_recipient` | Your email was addressed to more than one channel. Send to one channel at a time. |
| `address_not_valid` | This email address is not valid for posting. |
| `attachment_too_large` | An attachment is larger than the size limit for posts. Nothing was posted. |
| `unreadable` | The body of your email could not be read. The original is quoted below. |

## Limits

- Bounces are sent only for authenticated senders, and never for automated notices or bounces (FR-030, Edge Cases).
- A bounce is sent within 5 minutes of refusal (SC-005).
- Over the per-sender limit (FR-035), at most one `rate_limited` bounce is sent per sender address per limit window. Further refused mail is recorded without a bounce, so bounce volume cannot exceed one per sender per window.

## Recording

Each bounce creates an `InboundEmailEvent` with `outcome = bounced` and the reason code (data-model.md).
