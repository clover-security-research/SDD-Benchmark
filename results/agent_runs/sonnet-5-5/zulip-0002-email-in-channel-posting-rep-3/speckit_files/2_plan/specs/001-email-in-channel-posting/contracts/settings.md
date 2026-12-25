# Contract: Server Settings (operators)

| Setting | Default | Meaning |
|---|---|---|
| `EMAIL_GATEWAY_CHANNEL_POSTING_ENABLED` | `False` | Master switch for new-style channel addresses and their UI |
| `EMAIL_GATEWAY_TRUSTED_AUTHSERV_ID` | `None` | authserv-id of the MTA whose `Authentication-Results` is trusted; unset means every sender is unauthenticated |
| `MISSED_MESSAGE_ADDRESS_LIFETIME_DAYS` | `90` | Reply-address lifetime |
| `RATE_LIMITING_MIRROR_SENDER_RULES` | e.g. `[(60, 10), (3600, 60)]` | Per sender address |
| `RATE_LIMITING_BOUNCE_RULES` | e.g. `[(3600, 5)]` | Per bounce recipient |
| `EMAIL_MIRROR_MAX_PARTS` | `50` | MIME part cap |
| `EMAIL_MIRROR_REMOTE_IMAGE_MAX_BYTES` | `10 * 1024 * 1024` | Remote image cap |

Operator requirements (documented in `docs/production/email-gateway.md`):
the upstream MTA must strip inbound `Authentication-Results` headers
and add its own as the topmost header; Smokescreen should remain
enabled for remote image fetches.
