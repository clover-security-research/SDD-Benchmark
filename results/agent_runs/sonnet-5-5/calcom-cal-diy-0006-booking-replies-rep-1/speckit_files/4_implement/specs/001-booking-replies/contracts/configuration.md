# Contract: Configuration (`.env.example`)

| Variable | Purpose |
|---|---|
| `BOOKING_REPLIES_INBOUND_DOMAIN` | Domain for `reply+<token>@…`. Unset = feature off for the instance (FR-023). |
| `BOOKING_REPLIES_PROVIDER` | `postmark \| mailgun \| sendgrid \| direct`; selects instructions and log label only. |
| `POSTMARK_INBOUND_SECRET` | Path secret; unset → Postmark route rejects. |
| `MAILGUN_SIGNING_KEY` | HMAC key; unset → Mailgun route rejects. |
| `SENDGRID_INBOUND_SECRET` | Path secret; unset → SendGrid route rejects. |
| `BOOKING_REPLIES_DIRECT_TRUSTED_CIDRS` | Comma-separated CIDRs allowed on the Direct route; unset/empty → reject. |
| `BOOKING_REPLIES_DIRECT_AUTHSERV_ID` | authserv-id of the operator's MTA whose `Authentication-Results` is trusted; unset → commands from Direct are never corroborated. |

Feature flag: `booking-replies` (Feature table, default off). Operator script: `scripts/booking-replies/cal-inbound-pipe.sh` (reads mail on stdin, POSTs to the Direct URL; Postfix `aliases`/`transport` and Exim router examples in the admin instructions).
