# Contract: Server Settings and Commands

Defaults go in `zproject/default_settings.py`. Settings marked † are also documented in `zproject/prod_settings_template.py`.

| Setting | Default | Purpose |
|---|---|---|
| `EMAIL_IN_ENABLED` † | `False` | Server switch |
| `EMAIL_IN_TRUSTED_RELAYS` † | `[]` | IP ranges of mail relays in front of Zulip; SPF is never evaluated against them |
| `EMAIL_IN_TRUSTED_AUTHSERV_IDS` † | `[]` | Server names whose topmost `Authentication-Results` header is trusted for SPF |
| `EMAIL_IN_REALM_HOSTS` | `{}` | Gateway host to organization subdomain; mail is accepted at these hosts for the catch-all |
| `EMAIL_IN_ALLOWED_INTERNAL_IMAGE_HOSTS` † | `[]` | Exact internal hostnames images may come from; ignored on Zulip Cloud (`CORPORATE_ENABLED`) |
| `EMAIL_IN_MAX_REMOTE_IMAGES` | `10` | Per message |
| `EMAIL_IN_MAX_REMOTE_IMAGE_SIZE_MB` | `10` | Per image |
| `EMAIL_IN_REMOTE_IMAGE_TIMEOUT_SECONDS` | `10` | Total per image |
| `EMAIL_IN_REPLY_ADDRESS_LIFETIME_DAYS` | `90` | |
| `EMAIL_IN_FAILED_RAW_RETENTION_DAYS` | `7` | `0` keeps none |
| `EMAIL_IN_LOG_RETENTION_DAYS` | `90` | Values under 9 are treated as 9, to protect duplicate detection |
| `EMAIL_GATEWAY_MAX_MESSAGE_SIZE_MB` | `32` | Whole SMTP server; matches today's limit |
| `RATE_LIMITING_EMAIL_IN_SENDER_RULES` | `[(60, 10), (3600, 100)]` | Per verified sender |
| `RATE_LIMITING_EMAIL_IN_UNVERIFIED_SOURCE_RULES` | `[(60, 20), (3600, 200)]` | Per source; the spec sets no number |
| `RATE_LIMITING_EMAIL_IN_NOTICE_RULES` | `[(3600, 5)]` | Per notice recipient |

Constraints for operators:

- A trusted authentication server must remove incoming `Authentication-Results` headers that claim its own name.
- An allowed internal image host must also be allowed in Smokescreen, through `[http_proxy] allow_addresses`.
- Restart the server after changing these settings.

## Commands

| Command | Purpose |
|---|---|
| `manage.py clean_up_inbound_email` | Hourly cron: delete expired data and re-queue stuck mail |
| `manage.py retry_inbound_email [--id ID]` | Reprocess failed mail whose content is still kept |
| `manage.py email_mirror` | Existing polling command; also handles new-style addresses |

## Queues

`email_in`: `{"inbound_email_id": <int>}`, 30-second limit. A timeout marks the row `failed`. Add it to the Puppet queue list, `check_rabbitmq_queue.py` and the Nagios services.

`embed_links` gains `{"type": "email_in_images", "message_id", "message_realm_id", "message_content", "images"}`, where each image has a URL, description and placeholder position. Its timeout handler, which currently reads `event["urls"]`, must support this type.
