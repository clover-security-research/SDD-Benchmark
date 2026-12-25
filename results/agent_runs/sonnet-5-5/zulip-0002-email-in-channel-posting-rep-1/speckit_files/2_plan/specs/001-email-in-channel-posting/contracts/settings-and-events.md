# Contract: Server settings and events

| Setting | Default | Meaning |
|---|---|---|
| `EMAIL_IN_SENDER_ATTRIBUTION_ENABLED` | `False` | Master switch (FR-028) |
| `EMAIL_GATEWAY_TRUSTED_AUTHSERV_ID` | `None` | authserv-id whose `Authentication-Results` is trusted |
| `MISSED_MESSAGE_EMAIL_ADDRESS_LIFETIME_DAYS` | `30` | Reply address validity |
| `MISSED_MESSAGE_EMAIL_ADDRESS_MAX_USES` | `5` | Reply address use limit |
| `RATE_LIMITING_MIRROR_SENDER_RULES` | `[(3600, 30)]` | Per authenticated sender |
| `RATE_LIMITING_MIRROR_CHANNEL_RULES` | `[(3600, 200)]` | Per channel |
| `EMAIL_INBOUND_ERROR_RATE_LIMIT_RULES` | realm `(3600, 60)`, recipient `(3600, 5)` | Error email limits |
| `EMAIL_INBOUND_RAW_RETENTION_DAYS` | `7` | `0` disables raw mail retention |
| `EMAIL_INBOUND_RAW_MAIL_DIR` | `/var/log/zulip/email_inbound_raw` | Operator-only (0700) |
| `EMAIL_INBOUND_REMOTE_IMAGE_LIMITS` | 5 images, 5 MB, 5 s | Per message |

Queues: no new queue. `email_mirror` unchanged; `thumbnail` gains event `{"type":"email_remote_images",…}`; `email_senders` carries error emails.

Events: none added; the channel address is never included in `register`/`stream` events.

Management command: `./manage.py purge_inbound_email` (daily cron).
