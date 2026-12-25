# Contract: Server Settings and Operations

Defaults go in `zproject/default_settings.py`, with documented entries in `zproject/prod_settings_template.py`.

| Setting | Default | Meaning |
| ------- | ------- | ------- |
| `EMAIL_IN_ENABLED` | `False` | Turns on the feature. Also needs `EMAIL_GATEWAY_PATTERN`. |
| `EMAIL_IN_TRUSTED_AUTHSERV_ID` | `None` | Name in `Authentication-Results` headers added by the operator's own mail system |
| `EMAIL_IN_TRUSTED_RELAYS` | `[]` | Networks (CIDR) from which SMTP mail with that header is trusted |
| `EMAIL_IN_REPLY_ADDRESS_VALIDITY_DAYS` | `90` | Lifetime of reply addresses |
| `EMAIL_IN_RAW_RETENTION_DAYS` | `7` | `0` deletes raw mail once processed |
| `EMAIL_IN_ACTIVITY_RETENTION_DAYS` | `90` | Lifetime of activity records |
| `EMAIL_IN_APPROVED_INTERNAL_IMAGE_HOSTS` | `[]` | Exact host names. Ignored on Zulip Cloud. Smokescreen must allow the address too. |

Rate limits are constants in `zproject/computed_settings.py`, beside `RATE_LIMITING_MIRROR_REALM_RULES`.

**Turning the feature off again**: notification emails return to `mm` reply addresses. Mail to channel addresses and `rt` reply addresses is refused, including deliveries already queued. Settings are kept.

## Operations

- **Queue**: `email_in`, added to `$base_queues`, `scripts/lib/check_rabbitmq_queue.py`, and the sample Nagios configuration.
- **Hourly job**: `manage.py clean_up_email_in`, in `app_frontend_once.pp`.
- **Inspection**: `manage.py email_in_activity`, filtered by organization, channel, sender, status, or time. `--show-raw <id>` prints a retained email. There is no web or API access.
- **Logging**: `email_mirror.log` has one line per outcome, with the activity ID and reason; no tokens or content.

## Documentation

- `docs/production/email-gateway.md`: enabling the feature, sender verification with direct delivery, relays, Docker, and polling, image limits, retention (including database backups), rate limits, and commands.
- `docs/subsystems/queuing.md`: no change needed.
- Help center: `message-a-channel-by-email.mdx`, `using-zulip-via-email.mdx`, and `email-notifications.mdx`, plus `templates/zerver/integrations/email.md`, which must stay in step with the second.
