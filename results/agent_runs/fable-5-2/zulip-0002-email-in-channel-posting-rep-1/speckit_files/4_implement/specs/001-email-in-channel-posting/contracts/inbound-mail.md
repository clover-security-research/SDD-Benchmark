# Contract: Inbound Mail Interface

This is the contract between mail senders and Zulip's incoming email
gateway (`zerver/lib/email_mirror_server.py` and the `email_mirror` worker).

## Address grammar

`<local>` is the part of the recipient address captured by `%s` in
`EMAIL_GATEWAY_PATTERN`, lowercased. Rules are tried in this order.

| # | Shape of `<local>` | Meaning |
| --- | --- | --- |
| 1 | `postmaster` | Unchanged. |
| 2 | `reply` SEP 32-hex | Email-in reply address. |
| 3 | `channel` SEP digits SEP 32-hex | Email-in channel address. |
| 4 | `mm` + 32 hex | Legacy notification reply address. Unchanged. |
| 5 | anything the legacy decoder resolves to a `ChannelEmailAddress` | Legacy mirror address. Unchanged. |
| 6 | anything else | Unmatched (catch-all candidate). |

`SEP` is `+` or `.`. Generated addresses always use `+`. Rules 2 and 3 apply
only when `EMAIL_IN_ENABLED` is true; when false, such addresses fall
through to rule 5 and fail there, as they do today.

A string matching the shape of rule 2 or 3 that fails validation is never
re-tried under rule 4 or 5.

## SMTP replies

### `RCPT TO`

| Situation | Reply |
| --- | --- |
| Rule 3, token correct, channel enabled or disabled | `250` |
| Rule 3, any failure: unknown id, wrong token, archived channel | `550 5.1.1 Bad destination mailbox address` (constant text) |
| Rule 3, per-channel or per-organization rate limit exceeded | `451 4.7.1 Rate limited` |
| Rule 2, token valid and unexpired, user active | `250` |
| Rule 2, any failure | `550 5.1.1 Bad destination mailbox address` (constant text) |
| Rule 6, exactly one organization on the server and it has a catch-all channel | `250` |
| Rule 6, otherwise | `550 5.1.1 Bad destination mailbox address` (constant text) |
| Rules 1, 4, 5 | Unchanged from current behavior. |

Requirements:

- The reply for a wrong token is byte-identical to the reply for an unknown
  channel id, and is produced with the same database queries and a
  constant-time token comparison (FR-005).
- When a catch-all is active, a rule 3 failure is treated as rule 6, so
  wrong-token and nonexistent addresses still behave identically.
- A disabled channel and an expired or invalid reply address are never
  treated as rule 6 (FR-039).

### `DATA`

| Situation | Reply |
| --- | --- |
| Message larger than `EMAIL_IN_MAX_MESSAGE_SIZE_MIB` | `552` (from `aiosmtpd`), nothing queued |
| Every accepted recipient is rule 3 or rule 6, and the sender is not verified | `550 5.7.1 Sender authentication failed`, nothing queued |
| Otherwise | `250`; one queue event per recipient |

Sender verification runs once per message at this point, with a bounded
DNS timeout. A timeout counts as not verified.

## Sender verification

A message is **verified for domain D** when:

1. it has exactly one `From` header containing exactly one mailbox, whose
   domain is D; and
2. either a DKIM signature validates with a `d=` domain aligned with D, or
   SPF passes for the `MAIL FROM` domain and that domain is aligned with D
   (relaxed alignment by organizational domain); and
3. DMARC evaluation for D did not return `fail`.

`Authentication-Results`, `Received-SPF`, `X-Peer`, `X-MailFrom` and similar
headers inside the message are ignored, unless
`EMAIL_IN_TRUSTED_AUTHSERV_ID` is set, in which case only the topmost
`Authentication-Results` header with that authserv-id is read and local
checks are skipped (see research R3).

## Queue event (`email_mirror`)

```json
{
  "rcpt_to": "channel+12+…@zulip.example.com",
  "msg_base64": "…",
  "mail_from": "priya@example.com",
  "peer": "203.0.113.5",
  "verified_from_domain": "example.com"
}
```

`mail_from`, `peer`, and `verified_from_domain` are optional. An event
without `verified_from_domain` is unverified.

## Worker outcomes

For rule 3 (channel address), evaluated in this order; the first failing
step decides.

| Step | Failure outcome | Notice to sender |
| --- | --- | --- |
| Token still valid | Refused: invalid address | Generic, if verified |
| Sender verified | Refused: unverified sender | Never |
| Exactly one eligible user in the channel's organization | Refused: no matching account | Generic |
| Channel enabled | Refused: disabled | Names channel only if the user can access it; otherwise generic |
| Per-user rate limit | Refused: rate limited | Yes |
| `access_stream_for_send_message` | Refused: permission denied | Generic if the user cannot access the channel; otherwise names it |
| Duplicate key not seen | Duplicate | No |
| Body present | Refused: malformed | Yes |
| Attachment size and quota | Refused: too large or quota | Yes, names the file |
| `check_send_message` | Refused: reason from the error | Yes |
| — | Posted as the user | No |

For rule 2 (reply address): token re-validated, user active, then
`check_send_message` into the message's current channel and topic. The
reply's own `From` is not required to match. Auto-submitted mail is dropped.

For rule 6 (unmatched): posted to the catch-all channel by the email gateway
bot only when the sender is verified and resolves to an eligible user of the
single organization; otherwise refused with no notice unless verified.

Every row of every table above writes one `InboundEmailLog` record.

## Non-delivery notice

- Sent only to a verified `From` address; never when the message is
  auto-submitted, has an empty envelope sender, is list or bulk mail, or
  comes from one of Zulip's own sending addresses.
- Headers: `Auto-Submitted: auto-replied`; sent from the no-reply address.
- Body: reason text from a fixed set, plus at most 500 characters of the
  sender's own plain-text body. No attachments, images, or HTML from the
  original.
- Generic reason text is identical for: unknown channel, wrong token, no
  matching account, channel the user cannot access.
- Rate limited per recipient address and per organization; over the limit,
  the notice is skipped and the skip is recorded.

## Outbound notification emails

When `EMAIL_IN_ENABLED` is true and the notified message is a channel
message, `Reply-To` is `reply+<32 hex>@<gateway_host>`. In all other cases
it is unchanged.

## Catch-all post format

Sent by the email gateway bot to the catch-all channel, topic "Misaddressed
email":

```text
**Misaddressed email** from @_**Priya|42**, sent to `chanel+12+…@zulip.example.com`
**Subject:** Q1 plan

<converted body>
```

Any token-shaped segment of the destination address is replaced by `…`.
