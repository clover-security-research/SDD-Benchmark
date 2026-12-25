# Contract: Inbound mail interface

## Address formats

- Channel: `EMAIL_GATEWAY_PATTERN % "<slug>.<32-hex token>"` (optional `.show-sender`, `.include-quotes`, etc., exactly as today).
- Reply: `EMAIL_GATEWAY_PATTERN % "mm<32-hex>"` (unchanged format).

## Required headers from the trusted MTA

`Authentication-Results: <EMAIL_GATEWAY_TRUSTED_AUTHSERV_ID>; spf=pass …; dkim=pass header.d=…; dmarc=pass header.from=…`. Other `Authentication-Results` headers are ignored. The `rcpt_to` envelope recipient is authoritative for routing.

## Outcomes

| Condition | Post | Notice to verified sender | Record |
|---|---|---|---|
| Valid, verified, permitted | yes, as sender | no | InboundEmailRecord(posted) |
| Unverified sender | no | **never** (reject at SMTP where possible) | log |
| Unknown / disabled / inaccessible channel | no | `channel_unavailable` (generic) | unmatched or record |
| Verified but not a realm member | no | `not_a_member` | record |
| Permission denied (in-app rule) | no | `permission_denied` | record |
| Oversize / malformed | no (or degraded) | `too_large` / `malformed` | record |
| Rate limited | no | `rate_limited` (itself rate-limited) | record |
| `Auto-Submitted`≠no, bulk, null return-path | no | never | log |
| Duplicate Message-ID | no | no | record(duplicate) |

Notices contain: reason, original subject, received time. They never contain the body or channel names the sender cannot access.
