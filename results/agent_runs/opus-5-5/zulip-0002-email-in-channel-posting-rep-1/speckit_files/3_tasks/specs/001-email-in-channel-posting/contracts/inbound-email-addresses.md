# Contract: Inbound Email Addresses and Processing

This is the public contract for mail sent to the gateway. `<gateway_host>` is
the domain part of `settings.EMAIL_GATEWAY_PATTERN` (or of any domain allowed
by `EMAIL_GATEWAY_EXTRA_PATTERN_HACK`). Local parts are matched
case-insensitively for the fixed words `channel` and `reply`. Tokens are
lowercase hex.

## Address grammar

```abnf
gateway-local   = channel-addr / reply-addr / legacy-channel-addr / legacy-mm-addr / "postmaster"
sep             = "+" / "."
channel-addr    = "channel" sep channel-id sep token32 *(sep option)      ; NEW (FR-001)
reply-addr      = "reply" sep token32                                     ; NEW (FR-015)
legacy-channel-addr = [slug "."] token32 *(sep option)                    ; existing, unchanged (FR-002)
legacy-mm-addr  = "mm" token32                                            ; existing, unchanged (FR-020)
channel-id      = 1*DIGIT
token32         = 32HEXDIG-lowercase
option          = "show-sender" / "include-footer" / "include-quotes" / "prefer-text" / "prefer-html"
```

Parsing order: `postmaster` → `reply-addr` → `channel-addr` → `legacy-mm-addr` → `legacy-channel-addr`.
A string that matches the start of `channel-addr` or `reply-addr` but not the full rule is **invalid**. It never falls through to the legacy parser.

## Acceptance rules

| Address | Accepted when | Posted as | Permission checked against |
|---------|---------------|-----------|----------------------------|
| `channel+<id>+<token>` | `EMAIL_IN_ENABLED`, a canonical row matches **both** `id` and `token`, row not deactivated, channel not archived, `channel.email_in_enabled` | Attributed user (authenticated + exactly one active non-bot realm user with that `delivery_email`), else the gateway bot | Attributed user, else address `creator` |
| `reply+<token>` | `EMAIL_IN_ENABLED`, token row with `expires_at` set, not expired, uses remaining | Token user | Token user, in the referenced message's **current** channel/topic |
| legacy channel | as today | as today (`ChannelEmailAddress.sender`) | as today |
| legacy `mm` | as today | as today | as today |
| anything else | catch-all on for a realm mapped from the recipient domain, and that realm's catch-all channel is private and not archived | gateway bot, never attributed | — (the channel is chosen by an admin) |

## SMTP-time responses (`email_server`, `handle_RCPT`)

| Condition | Response |
|-----------|----------|
| New-format address while `EMAIL_IN_ENABLED` is off | `550 5.1.1 Bad destination mailbox address` |
| Unknown address, catch-all not available | `550 5.1.1 Bad destination mailbox address` (existing) |
| Realm rate limit (existing) | `550 4.7.0 Rate-limited…` (existing) |
| Per-sender rate limit (new address formats) | `450 4.7.0 Too many messages from this sender; try again later.` |
| Early permission failure (existing behavior) | `550 5.7.1 Permission denied: …` (existing) |

The SMTP response doesn't depend on whether the claimed sender is authenticated. The worker repeats every check at processing time (FR-014).

## Sender authentication

- A message is **authenticated** iff the trusted result is `dmarc=pass`, the
  `header.from` domain equals the domain of the single `From` address, there is
  exactly one `From` header containing exactly one address, and the `Sender`
  header is absent or identical to it.
- Trusted results come only from (a) `email_server`'s own check, passed in
  the queue event, or (b) the topmost `Authentication-Results` header whose
  authserv-id is in `settings.EMAIL_GATEWAY_TRUSTED_AUTHSERV_IDS`.

## Rendered message content (new canonical addresses)

Attributed:

```text
<body>

<attachment links>
```

Not attributed:

```text
**From (unverified):** Display Name <addr@example.com>

<body>

<attachment links>
```

Remote images start out as `[alt](https://host/path.png)` and may later be replaced by `[alt](/user_uploads/…)` (see [queue-events.md](./queue-events.md)). Dropped oversized parts become `*(Attachment "name" was not included: too large.)*`.

## Topic

- `channel+…`: cleaned subject (existing `strip_from_subject` + printable filter + `truncate_topic`). Empty subject → empty topic `""` if the channel allows it, otherwise "Email with no subject". `empty_topic_only` channels → `""`, with the subject in the body.
- `reply+…`: subject ignored. Uses the referenced message's current topic.
- catch-all: same as `channel+…`.
