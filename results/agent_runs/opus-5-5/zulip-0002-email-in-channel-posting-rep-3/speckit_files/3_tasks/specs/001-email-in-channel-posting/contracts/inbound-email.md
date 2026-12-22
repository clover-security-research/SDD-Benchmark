# Contract: Inbound email interface

This contract describes the externally visible behavior of the email
gateway: address grammar, SMTP responses, how senders are verified, and
what gets posted. It is the test oracle for
`zerver/tests/test_email_mirror.py` and the new
`zerver/tests/test_email_mirror_authentication.py`.

## Address grammar (local part, inside `EMAIL_GATEWAY_PATTERN`'s `%s`)

```text
sep        = "+" / "."
hex32      = 32*32(%x30-39 / %x61-66)
flag       = "show-sender" / "include-footer" / "include-quotes" / "prefer-text" / "prefer-html"
channel    = "channel" sep 1*DIGIT sep hex32 *(sep flag)        ; new (FR-004)
reply      = "reply" sep hex32                                  ; new (FR-009)
legacy-mm  = "mm" hex32                                         ; existing, unchanged
legacy-ch  = [slug sep] hex32 *(sep flag)                       ; existing, unchanged (FR-003)
postmaster = "postmaster"                                       ; existing, unchanged
```

Matching is case-insensitive for the literal keywords and the hex.
Parsing tries `postmaster`, then `reply`, then `legacy-mm`, then
`channel`, then `legacy-ch`.

## Generated headers on outbound notification emails

- Channel and DM message notifications:
  `Reply-To: "Zulip" <reply+<hex32>@gateway>` when `EMAIL_IN_ENABLED` is
  on. Otherwise they keep today's `mm…` address.
- If `EMAIL_GATEWAY_PATTERN` is empty, notifications use `noreply` (as
  today).

## SMTP session behavior (`email_server`)

| Stage | Condition | Response |
|-------|-----------|----------|
| RCPT | `postmaster` | `250` |
| RCPT | The address resolves and accepts mail. The realm and catch-all rate limits are OK. | `250` |
| RCPT | It doesn't resolve, but catch-all applies (research R9) and is enabled and not rate limited | `250` |
| RCPT | Unknown, revoked, disabled or archived address, or a reply token that doesn't resolve | `550 5.1.1 Address not accepting mail` (the same text for every case) |
| RCPT | Realm rate limited | `550 4.7.0 Rate-limited due to too many emails on this realm.` (unchanged) |
| DATA | Message larger than `EMAIL_GATEWAY_MAX_MESSAGE_BYTES` | `552` (aiosmtpd `data_size_limit`) |
| DATA | Accepted | `250`. The message is queued with `rcpt_to`, `msg_base64`, `peer_ip`, `helo` and `mail_from`. |

RCPT-time checks never depend on `From`. Sender-dependent permission
checks happen in the worker.

## Sender verification (FR-011)

Inputs: the parsed message, plus the optional `peer_ip`/`helo`/`mail_from`.
The sender is *verified* if and only if exactly one `From` addr-spec
exists **and** one of the following holds:

1. The topmost `Authentication-Results` header's `authserv-id` is in
   `EMAIL_GATEWAY_TRUSTED_AUTHSERV_IDS`, **and** that header contains
   one of:
   - `dmarc=pass` with `header.from` = the `From` domain;
   - `dkim=pass` with `header.d` aligned to the `From` domain;
   - `spf=pass` with `smtp.mailfrom` aligned to the `From` domain.
2. Built-in check (only when `peer_ip` is present):
   - a `dkimpy` verification of a signature with `d=` aligned to the
     `From` domain passes, **or**
   - a `pyspf` check of (`peer_ip`, `mail_from`, `helo`) returns `pass`,
     and the `mail_from` domain is aligned to the `From` domain.

"Aligned" means the organizational domains are equal (relaxed alignment,
computed with offline `tldextract`).

Any other `Authentication-Results`, `Received-SPF`, `ARC-*` or
`X-*` header is ignored.

## Processing decision table (worker), when `EMAIL_IN_ENABLED` is on

| Route | Verified? | Eligible user in channel realm & attribution on? | Result |
|-------|-----------|------------------------------------------------|--------|
| channel | yes | yes | Post **as that user** via `check_send_message` (client `ZulipEmailGateway`). A permission error gives `permission_denied` and a bounce. |
| channel | yes/no | no | Unverified-sender policy. `post_as_fallback_sender`: post as `address.sender`, with `**From (unverified):** …` in the preamble, after the existing creator/sender permission check. `reject`: nothing is posted and there is no bounce. |
| reply | yes, From ≠ token user | — | Not posted. Outcome `sender_mismatch`, no bounce (sending a bounce would confirm the token is valid). |
| reply | yes, From = token user, or not verified | — | Post as the token user into the message's current channel and topic, after checking access. Failure gives `permission_denied`, and a bounce only if verified. |
| catch-all | — | — | Post by the Email Gateway bot into the catch-all channel with `**From (unverified):**` and a redacted `**To:**`. No remote images and no bounce. |
| none | — | — | Dropped and logged. If verified, a bounce saying `address_not_accepting_mail`. |

When `EMAIL_IN_ENABLED` is **off**, the worker runs today's
`process_message` path unchanged.

## Topic and body (FR-017, FR-026)

These existing behaviors stay as they are:
- `strip_from_subject`;
- the printable-character filter;
- "Email with no subject";
- `empty_topic_only`, which puts the subject in the body;
- subjects longer than `MAX_TOPIC_NAME_LENGTH`, which put the subject in
  the body;
- talon quote stripping;
- `filter_footer`.

The new behavior: if the HTML part has `cid:` images, HTML is preferred.

Attachment-only email body: `(No email body)`, which already exists,
followed by the attachment links.

## Remote image fetching (FR-028, FR-029)

- Images are fetched only when all of these hold:
  - `EMAIL_IN_ENABLED` is on;
  - the route is channel or reply (not catch-all);
  - an outbound proxy is configured.
- Scheme is `https` or `http`. URLs with userinfo, or with a non-default
  port other than 80 or 443, are rejected.
- Every hop's host must resolve only to `is_global` addresses. There are
  at most 3 redirects.
- The response `Content-Type` must be `image/*` and must pass
  `libvips_check_image`.
- Limits come from `EMAIL_GATEWAY_REMOTE_IMAGE_LIMITS`. Anything over a
  limit stays as a link.
