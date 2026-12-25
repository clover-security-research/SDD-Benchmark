# Contract: Inbound email interface

**Feature**: `001-email-in-channel-posting`

This is the contract between mail senders, the operator's mail
infrastructure and the Zulip email gateway. `<slot>` below is the value
substituted for `%s` in `EMAIL_GATEWAY_PATTERN`.

## Address grammar

```text
slot            = channel-address / reply-address / legacy-address
channel-address = "channel" sep channel-id sep routing-token
reply-address   = "reply" sep reply-token
channel-id      = 1*DIGIT
routing-token   = 32HEXDIG            ; lowercase
reply-token     = "mm" 32HEXDIG       ; lowercase
sep             = "+" / "."
legacy-address  = <anything else; parsed by the existing mirror, unchanged>
```

- The local part is matched case-insensitively.
- `channel-address` and `reply-address` are recognised only when
  `EMAIL_IN_ENABLED` is true.
- Nothing in the body or in any header other than the envelope recipient
  (or, for IMAP polling, the existing recipient-header search) selects the
  target. FR-014.

## Inputs the gateway trusts

| Input | Source | Trusted |
|---|---|---|
| Recipient address | SMTP envelope (`RCPT TO`) | yes |
| Peer address | SMTP session | yes |
| Envelope sender | SMTP envelope (`MAIL FROM`) | only to detect an empty return path |
| `Authentication-Results` | header | only if the peer is in `EMAIL_IN_TRUSTED_RELAY_NETWORKS` (or polling with `EMAIL_IN_TRUST_POLLED_MAILBOX`) **and** its authserv-id is in `EMAIL_IN_TRUSTED_AUTHSERV_IDS` |
| `From` | header | as a claim only; becomes an identity only with a trusted authentication result for its exact domain |
| `X-Peer`, `X-MailFrom`, `X-RcptTo`, any other header | header | no |

**Operator requirement**: the trusted relay must verify DKIM and DMARC, add
its result under its own authserv-id, and remove any incoming
`Authentication-Results` header that already carries that authserv-id.

## SMTP responses at `RCPT TO`

| Situation | Response |
|---|---|
| Address resolves and may receive mail | `250 Continue` |
| Unparseable, unknown channel/token pair, mismatched id and token, email-in disabled, archived channel, unknown reply token, unmatched with no applicable catch-all | `550 5.1.1 Bad destination mailbox address` — one fixed text for all of these |
| Realm, channel or catch-all rate limit reached | `550 4.7.0 Rate-limited ...` (existing text) |
| Too many unusable addresses from this peer | `550 4.7.0 Rate-limited ...` |
| Legacy address | existing responses, unchanged |

The response never states whether a channel exists or whether a token was
valid.

## Outcomes after acceptance

Decided asynchronously in the `email_mirror` queue worker.

| Condition (first match wins) | Outcome | Failure notice |
|---|---|---|
| Mail from the gateway itself or a Zulip notification | dropped | never |
| Duplicate of an email already posted to this channel | dropped | never |
| Address no longer resolves | refused | generic, if authenticated |
| Reply address: user inactive, message gone, or user may not post | refused | generic or specific per visibility rule, if authenticated |
| Reply address, checks pass | posted as the token's user in the message's current channel and topic | — |
| Channel address, authenticated `From` matching one active non-bot user of the channel's realm, in-app checks pass | posted as that user | — |
| Same, in-app checks fail | refused | specific if the user can see the channel, else generic |
| Channel address, not attributable, channel accepts unverified senders | posted as the gateway identity, sender shown as unverified, mentions neutralised | — |
| Channel address, not attributable, option off | refused | generic, only if authenticated |
| Catch-all applies | posted to the catch-all channel as the gateway identity, sender and original recipient shown as unverified, no mentions, no previews, no external notifications | never |
| Empty body and no attachments | refused | per the rules above |

Notice rules (FR-038 to FR-042): at most one per email; only to a `From`
address that was authenticated; never for automated mail, delivery status
notices, list mail, an empty envelope sender or gateway-originated mail;
rate-limited per address and per realm; quotes the sender's own plain text
up to 10,000 characters; names the channel only to a user who can already
see it.

## Message shape for gateway-identity posts

```text
**From (unverified):** `<claimed From header>`
**To (unverified):** `<recipient address>`        ← catch-all only

<converted body>

<attachment links>
```

The claimed sender and recipient are rendered as inline code so that
nothing in them is interpreted as markup.

## Per-email limits

| Limit | Value |
|---|---|
| Uploaded parts (attachments + inline images) | 20 |
| Size per part | the organization's upload size limit |
| Total stored | bounded by the organization's quota |
| Remote image references rendered as links | 20 |
| Topic length | `MAX_TOPIC_NAME_LENGTH`, truncated |
| Body length | `MAX_MESSAGE_LENGTH`, truncated with the existing marker |
| Quoted text in a failure notice | 10,000 characters |

The Zulip application server makes no outbound request for any URL found
in an email.
