# Contract: Inbound email interface

## Addresses (formatted by `encode_email_address` in `email_mirror_helpers.py`)

| Kind | Form | Token |
|---|---|---|
| Channel (new) | `<slug>.<ci…32>@<EMAIL_GATEWAY_PATTERN domain>` | `ci` + 30 hex |
| Reply | `<mm…34>@…` (unchanged format) | `mm` + 32 hex |
| Legacy channel | unchanged | unchanged |

Option suffixes (`.show-sender`, `.include-quotes`, `.prefer-text`, …) are accepted as today; `show-sender` is a no-op for authenticated attribution.

## Required headers from the receiving MTA

`Authentication-Results: <EMAIL_GATEWAY_TRUSTED_AUTHSERV_ID>; dmarc=pass header.from=example.com; spf=pass smtp.mailfrom=…; dkim=pass header.d=example.com`

Intake removes every other `Authentication-Results` header. Attribution requires `dmarc=pass`, or `dkim=pass`/`spf=pass` aligned to the `From` domain.

## Outcomes (each audited)

| Condition | Posted? | Error email to sender? |
|---|---|---|
| Authenticated, member, permitted | Yes, as sender | – |
| Not authenticated | No | **No** (log + audit only) |
| Authenticated, unknown/inactive account in realm | No | No (cannot be verified as a member) |
| Authenticated member, no permission / disabled / too large / malformed / rate limited / expired reply | No | Yes (generic reason, subject only), unless automatic mail or error-rate limit hit |
| Unknown address / no match | No (never to a catch-all) | No |
| Duplicate Message-ID | No (once) | No |
| Switch off | Legacy behaviour | Legacy |

## Error email content

Subject: `Zulip could not post your email`. Body: reason category, original subject (≤100 chars), link to help article; no original body, no attachments; channel name only if the sender can see that channel.
