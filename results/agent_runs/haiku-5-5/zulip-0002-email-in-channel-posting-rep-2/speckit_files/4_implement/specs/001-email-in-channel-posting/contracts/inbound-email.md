# Contract: Inbound Email Addresses, Routing, and Bounces

**Feature**: `001-email-in-channel-posting` | **Date**: 2026-12-24
**Consumers**: email senders (people, mail clients, ticketing systems), channel members and admins (who copy addresses), mail administrators (who configure the MX), and the admin audit view.

This contract defines what the outside world can rely on. Internal function
names are noted only to show where each rule is enforced.

## C1. Address forms

All addresses use `settings.EMAIL_GATEWAY_PATTERN` (`%s` replaced by the local part). The local part is one of three forms. Dispatch tries them in this order.

| Order | Form | Local part | Example local part | Owner |
|---|---|---|---|---|
| 1 | Channel inbound | `channel.<channel_id>.<routing_token>` | `channel.42.k3…` (32 chars) | New (this feature) |
| 2 | Reply | `mm<32 hex>` | `mm9f…` | Existing (`MissedMessageEmailAddress`) |
| 3 | Legacy channel | `[<name-slug>.]<token>[+options]` | `general.Xa…` | Existing (`ChannelEmailAddress`) |

**Dispatch rule**: A local part with exactly two dots, first segment `channel`, and a numeric second segment is form 1. Anything else falls through to form 2 or 3. Legacy form never produces two dots, because the name slug replaces dots.

**Constraints**
- `channel_id` is a positive decimal integer with no leading zero.
- `routing_token` is 32 characters from `[A-Za-z0-9]`.
- The match is case-insensitive for the local part. Tokens are generated in lower case.

## C2. Channel inbound address resolution

Input: the recipient address (one per `RCPT TO`).

| Condition | Result | Reason code | Bounce? |
|---|---|---|---|
| Server gate off or realm gate off | Rejected | `gate_off` | No (the address is not advertised) |
| `channel_id` has no `ChannelInboundAddress` | Unknown | `unknown_address` | Yes |
| Token differs from stored token | Unknown | `address_regenerated` | Yes |
| Address `enabled = False` | Disabled | `address_disabled` | Yes |
| Channel archived or deleted | Unavailable | `channel_unavailable` | Yes |

SMTP-time behavior: rejection at `RCPT TO` uses existing codes. `550 5.1.1` for unknown or malformed (as in `handle_RCPT`), and `550 5.7.1` for permission. Bounces are sent later, from the worker, for any mail accepted at `RCPT TO`.

Note: `unknown_address` and `address_regenerated` return the same bounce text. The contract requires that the two outcomes are **not** distinguishable to the sender beyond the reason text in the bounce. The bounce says "address not recognized" for both (FR-002 and US2.4 say "unknown").

## C3. Sender authentication (FR-010)

A mail is "authenticated for `<user>`" only when all of these hold:

1. The message has exactly one `From` address (`From` addresses > 1 gives `multiple_from`).
2. At least one `Authentication-Results` header with an `authserv-id` equal to `settings.CHANNEL_INBOUND_EMAIL_TRUSTED_AUTHSERV_ID` is present. Headers with any other authserv-id are ignored.
3. In that header, one of:
   - `dmarc=pass` with `header.from` equal to the From domain, or
   - `dkim=pass` with `header.d` aligned to the From domain (equal, or a subdomain of the same registrable domain).

If the conditions do not hold, the outcome is `no_authentication_evidence`. The bounce explains that the mail could not be verified as coming from the named account, and no post is made under any identity (FR-011).

**Sender resolution** (after authentication):

| Matches (active users, same realm, `delivery_email` case-insensitive) | Result | Reason |
|---|---|---|
| 0 | Rejected | `no_matching_user` |
| 1 | Post as that user, subject to C4 | `ok` |
| > 1 | Rejected | `ambiguous_user` |

Order: authentication first, then sender resolution. Authentication evidence is checked before any user lookup. For mail without evidence, the bounce says only that the sender could not be verified, and never says whether an account exists.

## C4. Posting permission (FR-009)

After C2 and C3 succeed, the resolved user must pass the same checks as in-app posting:

- User is active.
- `access_stream_for_send_message` passes for the channel.
- Channel is not archived.

Failure: `no_permission` (user cannot post) or `channel_unavailable` (archived or deleted).

## C5. Topic derivation (FR-013)

| Input | Topic |
|---|---|
| Subject after `strip_from_subject` is non-empty | That text (truncated to the topic max length) |
| Subject is empty after stripping | `Email with no subject` (translated) |
| Channel topics policy is `empty_topic_only` | Empty string; the subject moves into the body |

## C6. Catch-all routing (FR-032, FR-033)

Applies when the recipient matches none of the three forms, on the gateway host.

| Condition | Result | Reason |
|---|---|---|
| Realm default channel set and sender can post to it | Post; preamble shows `**To:** <recipient>` | `catch_all_posted` |
| Default channel null | Bounce | `no_default_channel` |
| Default channel archived, deleted, or sender cannot post | Bounce | `channel_unavailable` or `no_permission` |

## C7. Reply addresses (FR-015 to FR-018)

Form 2 (`mm…`). Posting uses the same sender gate as C3 and C4, applied to the token's user: the From must match that user, with authentication evidence. Failure bounces with the reason from C3 or C4. A reply sent after access is lost is rejected at `RCPT TO` by the existing access check (FR-017).

## C8. Bounce contract (FR-027 to FR-031)

**When**: One bounce per failed mail, sent to the sender address, unless suppressed.

**Suppressed when** (FR-028), no bounce is sent and the outcome is `discarded`:
- `Auto-Submitted` is present and not `no`.
- `Precedence` is `bulk`, `list`, or `junk`.
- Any `List-*` header is present.
- `Return-Path` is `<>` (null sender).
- The From is the gateway's own address or a `MAILER-DAEMON` address.

**Content** (plain text; HTML mirrors it):

```text
Subject: Your email to Zulip was not posted

Your email was not posted to Zulip.

Reason: <reason text from C9>
Target: <channel name, or "not determined">

Original subject:
<subject, truncated>

Original message (first <N> characters):
<body, truncated at CHANNEL_INBOUND_EMAIL_QUOTE_LIMIT>
```

- **Target** names the channel only when the sender resolved to an active user who can access that channel (FR-031). In all other cases it says "not determined". It never names a private channel the sender cannot access.
- Quoted body is truncated to `CHANNEL_INBOUND_EMAIL_QUOTE_LIMIT` (default 3000 characters), with `[truncated]` appended.
- Recipient address is shown only in the catch-all case and for the sender's own mail.

**Rate limit**: Bounces to one sender address are limited (research R11). Over the limit, the bounce is dropped and logged as `discarded`.

## C9. Reason text (FR-030)

| Reason code | Bounce text (summary) |
|---|---|
| `unknown_address` | The address is not recognized. |
| `address_disabled` | Email posting is turned off for this channel. |
| `address_regenerated` | The address is not recognized. |
| `no_authentication_evidence` | We could not verify that this mail came from the account it names. Send from your organization's mail service, or ask an administrator. |
| `no_matching_user` | No active Zulip account uses this email address. |
| `ambiguous_user` | More than one account uses this email address. Contact a Zulip administrator. |
| `no_permission` | You cannot post to this channel. |
| `channel_unavailable` | This channel is archived or no longer exists. |
| `too_large` | The message is larger than the limit of `<limit>`. The quoted text is truncated. |
| `unreadable` | The message could not be read. |
| `rate_limited` | Too much email from this address. Try again after `<window>`. |
| `no_default_channel` | Mail to the gateway address is not configured for a default channel. |
| `multiple_from` | Could not determine a single sender. |

Text is translatable through `_()`. Reason codes are internal and not shown.

## C10. Images (FR-021 to FR-025)

| Situation | Post result |
|---|---|
| Inline `cid:` image, valid | Image uploaded and rendered (thumbnail pipeline) |
| Remote image, host public, fetch OK, valid image | Fetched, uploaded, rendered |
| Remote image, host private and allowlisted | Same as above |
| Remote image, host private and not allowlisted | Placeholder: `[Image not fetched: host not allowed]` |
| Remote image, loopback, link-local, or metadata address | Placeholder: `[Image not fetched: address not allowed]`, always |
| Fetch failed, timed out, too large, or not an image | Placeholder naming the reason |
| Over the per-email count or total-size cap | Placeholder: `[Image not fetched: limit reached]` |

A placeholder never fails the post (FR-024). Only the image is replaced.

## C11. Failure recording (FR-036, FR-037)

- Every outcome writes one `ChannelInboundEmailLog` row (C12 fields).
- A failure also writes a `FailedInboundEmail` row, which keeps the raw mail for `CHANNEL_INBOUND_EMAIL_FAILED_RETENTION_DAYS`.
- Successful posts keep only the posted message and the log row.

## C12. Admin audit view (FR-038)

Admin-only JSON endpoint: `GET /json/realm/channel_inbound_email_log`. Query parameters: `outcome` (optional), `channel_id` (optional), `anchor` and `num_before` or `num_after` for paging. Response: a list of rows with `timestamp`, `sender_address`, `user_id` (nullable), `channel_id` (nullable), `recipient_address`, `outcome`, `reason`, `message_id` (nullable).

Changing this endpoint is a public API change. It requires the OpenAPI entry in `zerver/openapi/zulip.yaml`, a changelog entry, and a review under `docs/processes/api-design.md` (AGENTS.md pause item).

## C13. Reply-address endpoint (FR-018)

New endpoint `GET /json/messages/{message_id}/reply_email_address`, for any channel message the caller can see. Response: `{ "reply_email_address": "<address>" }`. Returns `400` if the gateway is not configured. Requires the same OpenAPI and changelog work as C12.

## Compatibility

- Legacy addresses (C1 form 3) keep working unchanged.
- Existing reply addresses keep working. New sender gate (C7) can reject mail that was accepted before this feature. This is an intentional behavior change (FR-010, FR-016) and must be called out in the release notes.
- Mail to a gateway address that matches no form is no longer rejected at `RCPT TO` with "Bad stream token" in realms with the new gate on. It goes to the catch-all routing in C6, or is bounced there.
