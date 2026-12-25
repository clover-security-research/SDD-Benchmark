# Contract: Inbound mail routing and sender authentication

**Feature**: [../spec.md](../spec.md) | **Plan**: [../plan.md](../plan.md) (D-2, D-4, D-5)

This is the external interface of the gateway: what an external mail system must do, and what the gateway guarantees in return.

## 1. Addresses

| Kind | Form | Resolves to |
|---|---|---|
| Channel | `EMAIL_GATEWAY_PATTERN` with the channel's `email_token` (plus optional channel-name segment) | One channel (FR-001) |
| Reply | `EMAIL_GATEWAY_PATTERN` with a `MissedMessageEmailAddress` token (`mm` + 32 hex) | One referenced message and user (FR-017) |
| Catch-all | Any address that decodes but matches no active channel or reply token | Realm catch-all channel, if set (FR-032) |

`EMAIL_GATEWAY_PATTERN` is the existing setting (`zproject/default_settings.py`). `postmaster` handling is unchanged (`send_to_postmaster`).

## 2. Sender authentication (external requirement)

The receiving MTA for the gateway domain MUST add an `Authentication-Results` header (RFC 8601) to each inbound message before it is delivered to the Zulip SMTP listener.

- The `authserv-id` MUST equal the server setting `EMAIL_GATEWAY_AUTHSERV_ID`. If the setting is empty, the gateway treats every message as unauthenticated.
- The gateway attributes a post only if one of these results is present in a header from the configured `authserv-id`:
  - `dkim=pass` with `header.d` equal to, or a parent domain of, the `From` domain (relaxed alignment), or
  - `spf=pass` with the `smtp.mailfrom` domain aligned to the `From` domain.
- Any other result (`fail`, `none`, `temperror`, `permerror`, missing header, or an untrusted `authserv-id`) is unauthenticated.
- Headers added by the sender are never trusted. Only the header from the configured `authserv-id` counts, and when several such headers exist, the topmost one is used.

**Guarantee**: No post is attributed to a user unless the rule above is met (FR-006, SC-002).

## 3. SMTP acceptance (RCPT TO)

Changed by D-4. Behavior of `ZulipMessageHandler.handle_RCPT`:

| Condition at RCPT | Response |
|---|---|
| Postmaster address | `250` (unchanged) |
| Address decodes to an enabled channel address | `250`; checks on permission, disabled channel, and replaced token are deferred to the worker |
| Address decodes to a replaced or disabled channel address | `250`; the worker bounces or records (so the sender can be told why, FR-028, FR-003) |
| Address matches no channel and no reply token | `250` only if a catch-all exists; otherwise `550 5.1.1 Bad destination mailbox address` (unchanged) |
| Reply address | `250`; authentication and identity checks run in the worker |
| Per-realm rate limit exceeded | `550 4.7.0` (unchanged) |

**Note**: The SMTP layer never sends a bounce. Bounces are sent by the worker only (plan D-9).

## 4. Multi-recipient (FR-014)

If one message is addressed to two or more channel addresses, the worker refuses it for all of them: no post, a bounce to the authenticated sender asking them to send to one channel at a time, and a recorded outcome. The handler publishes one queue event containing all recipients for this case.

## 5. Worker outcomes

Every inbound message ends in exactly one outcome (FR-016). Outcomes and reasons are listed in [data-model.md](../data-model.md) (`InboundEmailEvent`).

| Case | Outcome | Bounce to sender? |
|---|---|---|
| Authenticated, one matching active account, permitted | `posted` | No |
| Authentication failed | `not_posted_no_bounce` | No (FR-030) |
| Authenticated, no matching active account | `bounced` (`no_account`) | Yes (FR-008) |
| Authenticated, more than one matching account | `bounced` (`multiple_accounts`) | Yes (FR-009) |
| Authenticated, account deactivated | `bounced` (`deactivated`) | Yes, if authenticated |
| Authenticated, channel disabled or replaced | `bounced` (`channel_disabled` / `channel_replaced`) | Yes (FR-003, US5-4) |
| Authenticated, not permitted to post (for example, a private channel without subscription) | `bounced` (`not_permitted`) | Yes (US1-4) |
| Authenticated, sender over the per-address limit | `bounced` (`rate_limited`) | Yes (FR-035) |
| Reply: authenticated sender is not the token's user | `bounced` (`reply_wrong_user`) | Yes (US2-3) |
| Reply: message deleted or access lost | `bounced` (`reply_unavailable`) | Yes (US2-4) |
| Automated notice or bounce (`Auto-Submitted`, `multipart/report`) | `not_posted_no_bounce` | No (FR-030) |
| Duplicate `Message-ID` within retention | `not_posted_no_bounce` (`duplicate`) | No |
| Multiple channel recipients | `bounced` (`multi_recipient`) | Yes, if authenticated |
| Catch-all not configured or missing | `bounced` (`address_not_valid`) | Yes, if authenticated (FR-034) |
| Body unreadable | `bounced` (`unreadable`) | Yes, quoting the original, if authenticated (spec Edge Cases) |

"Authenticated" in this table means the sender-authentication rule in section 2 passed. For an unauthenticated sender, the event is recorded and no bounce is sent (FR-030).

## 6. Compatibility

- Existing per-user channel addresses (`ChannelEmailAddress`) continue to post as the token's owner with no authentication check, as today. This contract does not change that path. Whether it should be deprecated is out of scope (plan D-1).
- Existing reply addresses behave as today unless `EMAIL_POSTING_ENABLED` is on, in which case the identity check in section 5 applies (plan D-3).
