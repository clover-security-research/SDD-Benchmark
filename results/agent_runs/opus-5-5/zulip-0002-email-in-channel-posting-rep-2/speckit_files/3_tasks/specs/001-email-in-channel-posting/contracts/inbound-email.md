# Contract: Inbound email interface

This is the externally visible contract for mail sent **to** the gateway:
address grammar, what the server accepts, and what senders observe. Internal
function names are given only to anchor the contract to code.

## 1. Address grammar

Local part = the `%s` in `EMAIL_GATEWAY_PATTERN` (for example
`%s@zulip.example.com`). Matched in this order, case-insensitively, `.`
accepted as an alternative separator to `+` on input:

```abnf
reply-local   = "reply" SEP 64HEXDIG                 ; new reply address
channel-local = "channel" SEP 1*DIGIT SEP 64HEXDIG   ; new channel address
legacy-mm     = "mm" 32HEXDIG                        ; legacy reply (unchanged)
legacy-chan   = <anything accepted by decode_email_address> ; legacy channel (unchanged)
SEP           = "+" / "."
```

- New forms are recognized only when `EMAIL_IN_ENABLED` is on.
- Displayed/issued addresses always use `+`.
- `postmaster` handling is unchanged.

## 2. Envelope / SMTP behavior (`zerver/lib/email_mirror_server.py`)

| Stage | Condition | SMTP reply |
|---|---|---|
| `RCPT TO` | Legacy address checks (unchanged `validate_to_address`) | as today |
| `RCPT TO` | New channel address: well-formed and server enabled | `250` (no token/permission disclosure at RCPT; all decisions in the worker so behavior does not leak which tokens are valid) |
| `RCPT TO` | New-format address while `EMAIL_IN_ENABLED` is off | `550 5.1.1 Bad destination mailbox address` |
| `RCPT TO` | Unrecognized address, catch-all might apply | `250` when the recipient domain belongs to a realm with catch-all configured; else `550 5.1.1` (as today) |
| `DATA` | Size > `EMAIL_IN_MAX_MESSAGE_SIZE` | `552 5.3.4 Message too big` |

Queue event published to `email_mirror` (extended):

```json
{
  "rcpt_to": "channel+42+…@zulip.example.com",
  "msg_base64": "…",
  "mail_from": "sender@example.org",   // envelope sender, "" for <>
  "peer_ip": "203.0.113.5"              // connecting IP, null for IMAP
}
```

Workers must tolerate events without `mail_from`/`peer_ip` (in-flight events
across an upgrade): treat as `peer_ip=None` (untrusted relay) and
`mail_from=None` (unknown, not empty).

## 3. Processing outcome matrix (new channel address)

Evaluated in order; first match wins. "Bounce" means a bounce to the trusted
recipient only (contract §5); "—" means no bounce.

| # | Condition | Outcome | Reason | Bounce |
|---|---|---|---|---|
| 1 | Automated/loop mail (research §7) | dropped | `AUTOMATED_MAIL` | — |
| 2 | Token/id mismatch, catch-all valid | caught_all | — | — |
| 3 | Token/id mismatch, no catch-all | dropped | `ADDRESS_NOT_RECOGNIZED` | — |
| 4 | Sender over per-sender rate limit | dropped | `RATE_LIMITED` | ≤1/h if authenticated user |
| 5 | Duplicate `Message-ID` for channel within 24 h | duplicate | — | — |
| 6 | Channel archived | rejected | `CHANNEL_ARCHIVED` | yes (generic text unless recipient has access) |
| 7 | Address disabled | rejected | `EMAIL_IN_DISABLED` | yes |
| 8 | Identity = attributed user, cannot post | rejected | `PERMISSION_DENIED` | yes |
| 9 | Identity = attributed user, can post | posted | — | only if attachments skipped (`ATTACHMENTS_TOO_LARGE`) |
| 10 | Not attributable, public channel with outside senders on, gateway can post | posted_as_gateway | — | — |
| 11 | Not attributable, otherwise | rejected | `SENDER_NOT_VERIFIED` | — |
| — | Unparseable message / no body | rejected | `MALFORMED` | yes if identity attributable |

## 4. Processing outcome matrix (new reply address)

| # | Condition | Outcome | Reason | Bounce / notice to token user |
|---|---|---|---|---|
| 1 | Automated/loop mail | dropped | `AUTOMATED_MAIL` | — |
| 2 | Unknown token | dropped (or caught_all) | `ADDRESS_NOT_RECOGNIZED` | — |
| 3 | Token older than validity window | rejected | `REPLY_ADDRESS_EXPIRED` | yes |
| 4 | `From` ≠ token user's `delivery_email`, or not authenticated while required | rejected | `REPLY_FROM_MISMATCH` | notice (never to `From`) |
| 5 | User deactivated | rejected | `USER_DEACTIVATED` | — (token rows are deleted on deactivation anyway) |
| 6 | Message deleted | rejected | `MESSAGE_DELETED` | yes |
| 7 | Cannot post in message's current channel | rejected | `PERMISSION_DENIED` | yes |
| 8 | Otherwise | posted as token user to current channel + topic | — | — |

Legacy addresses (`mm…`, legacy channel): behavior unchanged; an audit
record with `address_kind=legacy_*` is written when the server switch is on.

## 5. Bounce message contract

- To: the trusted recipient's registered `delivery_email` only.
- From: `FromAddress.NOREPLY`; headers `Auto-Submitted: auto-replied`,
  `X-Zulip-Originated: email-in-bounce`.
- Subject: `Your email to Zulip was not posted` (translated).
- Body: reason text (one per `EmailInRejectionReason`), channel name only if
  the recipient can access it, link to post in the app, optional quote of the
  sender's own extracted plain text ≤ 10 000 chars, no attachments.
- Rate limit: ≤ 5 per recipient per hour; extras are suppressed and audited
  with `bounce_sent=false`.

## 6. Posted message format

- Topic: subject with `Re:`/`Fwd:`-style prefixes removed (`strip_from_subject`),
  non-printable characters removed, `Email with no subject` if empty, empty
  topic + subject in body if the channel allows only the empty topic, subject
  also in body if longer than `MAX_TOPIC_NAME_LENGTH`.
- Attributed posts: body as converted Markdown + attachment links; sender is
  the user; client name `ZulipEmailIn`.
- Gateway posts (outside senders / catch-all): sender is the email gateway
  bot; first line `**From (unverified):** `` `Name <addr>` ``; catch-all also
  adds `**To:** `` `<original recipient, token redacted>` ``; mentions rewritten
  to silent mentions.
- Remote images: initially `[image](<url>)` placeholders, replaced silently
  by uploaded images (no "edited" marker) once fetched; left as links on
  failure.
