# Contract: Inbound mail interface

**Feature**: `001-email-in-channel-posting`

What the gateway accepts over SMTP, how it answers, what it hands to the
worker, and what it sends back. "Local part" means the text substituted for
`%s` in `EMAIL_GATEWAY_PATTERN`.

## Address grammar

```text
channel-address = "channel" SEP channel-id SEP channel-token
reply-address   = "reply" SEP reply-token
SEP             = "+" / "."
channel-id      = 1*10DIGIT
channel-token   = 32HEXDIG        ; lowercase
reply-token     = 40HEXDIG        ; lowercase
```

- Matching is case-insensitive; the whole local part must match (no extra
  components, no option suffixes such as `.show-sender`).
- Anything else is tried as a legacy address (`mm` + 32 hex, or
  `[name.]<32-char token>[.option…]`) and handled by the unchanged legacy code.
- A local part that matches neither the new nor the legacy shapes is a
  catch-all candidate (see below).

## Resolution order per envelope recipient

1. `postmaster` → unchanged.
2. New channel form → valid only if `EMAIL_IN_ENABLED`, the id names a
   non-archived channel in an active realm, the channel has
   `email_in_enabled`, and the token equals the channel's current token.
3. New reply form → valid only if `EMAIL_IN_ENABLED` and the token's hash
   names a row that is unexpired, unrevoked, under the use cap, whose user is
   active.
4. Legacy forms → existing behavior and existing response texts.
5. Otherwise, catch-all → only if `EMAIL_IN_ENABLED`, the recipient domain
   equals exactly one active realm's host, and that realm has a catch-all
   channel.

The target is resolved only from the envelope recipient. `To`, `Cc`,
`Delivered-To`, and similar headers are never used for the new forms.

## SMTP responses

| Stage | Condition | Response |
| --- | --- | --- |
| `RCPT` | Any failure in step 2, or no route in step 5 | `550 5.1.1 This address cannot receive mail.` (one fixed text for unknown channel, wrong token, disabled, regenerated, archived, feature off, unknown local part) |
| `RCPT` | Reply token expired, exhausted, revoked, or user inactive | `550 5.1.1 This reply address is no longer valid. Reply in Zulip, or to a more recent notification email.` |
| `RCPT` | Reply token unknown | `550 5.1.1 This address cannot receive mail.` |
| `RCPT` | Realm or channel rate limit exceeded | `451 4.7.1 Too many messages; try again later.` |
| `RCPT` | Accepted | `250` |
| `DATA` | Message larger than `EMAIL_IN_MAX_MESSAGE_SIZE_MIB` | `552 5.3.4 Message too large.` (limit also advertised via `SIZE`) |
| `DATA` | DNS temporary failure or timeout during verification | `451 4.7.5 Sender authentication is temporarily unavailable.` |
| `DATA` | Sender unverified, and no accepted recipient is a reply, legacy, or catch-all address or a channel accepting senders without accounts | `550 5.7.26 This message could not be authenticated as coming from its From domain.` |
| `DATA` | Per-sender rate limit exceeded | `451 4.7.1 Too many messages; try again later.` |
| `DATA` | Accepted | `250`; one queue event per accepted recipient |

Response texts for legacy addresses are unchanged. No response text ever
contains a channel name, channel id, user name, or token.

## Queue event (`email_mirror` queue)

Existing keys are unchanged; one optional key is added.

```json
{
  "rcpt_to": "channel+12+<token>@zulip.example.com",
  "msg_base64": "<base64 RFC 5322 message>",
  "email_in": {
    "verification": "verified_dkim | verified_spf | unverified | not_evaluated",
    "from_address": "priya@example.com",
    "aligned_domain": "example.com",
    "mail_from": "bounces@example.com",
    "peer": "203.0.113.7"
  }
}
```

- The worker trusts sender verification **only** from the `email_in` key.
  An event without it (legacy producers, IMAP polling, the
  `send_to_email_mirror` development command without an explicit flag) is
  treated as `not_evaluated`, which is never sufficient for member
  attribution.
- `from_address` is the single address the verification applies to; the
  worker refuses if the message's parsed `From` differs from it.

## Processing outcomes (worker)

| Target | Sender | Result |
| --- | --- | --- |
| Channel | Verified, matches active human user in the realm | Posted as that user through `check_send_message`; any `JsonableError` → refused, notice sent |
| Channel | Unverified, `From` matches a user | Dropped, logged, no notice |
| Channel | No matching account; channel accepts senders without accounts | Posted as the email gateway bot with `**From:** <address>` (suffix `(unverified)` when not verified); mentions neutralized |
| Channel | No matching account; channel does not accept them | Refused; notice only if verified, with the generic reason |
| Reply | (bearer token; `From` not used for identity) | Posted as the token's user in the referenced message's current channel and topic, with full permission checks; failure → notice to the token owner's own address |
| Reply | Automated mail (see below) | Dropped, logged |
| Catch-all | Any | Posted as the email gateway bot with claimed sender and recipient, both labeled unverified; mentions neutralized |
| Any | Same fingerprint already recorded for this target | Nothing posted (`DUPLICATE`) |

Topic for channel and catch-all posts: subject with reply/forward prefixes and
non-printable characters removed, truncated to the topic limit; an empty
subject yields the empty topic, and is refused through the normal
`check_send_message` error if the organization or channel requires named
topics.

## Failure notice (outbound)

Sent at most once per (inbound email, recipient), only to a verified `From`
address or to the owner of a valid reply token.

| Element | Content |
| --- | --- |
| From | The server's no-reply address |
| Headers | `Auto-Submitted: auto-replied`; `In-Reply-To` / `References` = original `Message-ID`; `X-Auto-Response-Suppress: All` |
| Subject | "Your email was not posted: <original subject>" |
| Body | Plain-language reason; original subject, date, and the address it was sent to; plain-text excerpt (≤ `EMAIL_IN_FAILURE_NOTICE_EXCERPT_LENGTH` characters, URLs removed); how to participate instead |
| Never included | Attachments, images, HTML or links from the original; any channel name, existence, privacy, or membership unless the verified sender has content access to that channel |

Suppressed entirely when the inbound mail has a null return path, an
`Auto-Submitted` value other than `no`, `Precedence: bulk`, `list`, or
`junk`, a `List-Id` header, or a `mailer-daemon`/`postmaster` sender, and
when the per-recipient notice rate limit is exceeded.

Reason texts:

| Reason code | Text shown |
| --- | --- |
| `unknown_address` (covers disabled, regenerated, archived, wrong token, no opt-in for senders without accounts) | "This address cannot receive mail." |
| `permission_denied` (sender has content access) | The in-app error text, with the channel name |
| `permission_denied` (sender lacks content access) | "This address cannot receive mail." |
| `no_content` | "Your email had no text or attachments to post." |
| `attachment_rejected` | "These attachments were not accepted: …" with the in-app upload error |
| `message_deleted` (reply) | "The message you replied to no longer exists." |
| `rate_limited` | "You are sending email to Zulip too quickly." |
