# Contract: Server settings and administrator commands

**Feature**: `001-email-in-channel-posting`

Settings are declared with defaults in `zproject/default_settings.py`,
documented in `zproject/prod_settings_template.py` and
`docs/production/email-gateway.md`. Defaults marked † were chosen during
planning and should be confirmed (research.md §14).

## Settings

| Setting | Default | Meaning |
| --- | --- | --- |
| `EMAIL_IN_ENABLED` | `False` | Server-level switch (FR-041). Requires `EMAIL_GATEWAY_PATTERN` and the local SMTP server. |
| `EMAIL_IN_SENDER_VERIFICATION_MODE` | `"local"` | `"local"`: Zulip's SMTP server evaluates SPF and DKIM itself. `"authentication_results"`: trust a front-end mail server's verdict (next two settings). There is no "off" value. |
| `EMAIL_IN_TRUSTED_AUTHSERV_ID` | `None` | authserv-id whose `Authentication-Results` headers are trusted in `"authentication_results"` mode. |
| `EMAIL_IN_TRUSTED_RELAY_NETWORKS` | `[]` | CIDR networks of the front-end mail servers; results are trusted only on connections from these. |
| `EMAIL_IN_REPLY_TOKEN_VALIDITY_DAYS` | `90` | FR-022. |
| `EMAIL_IN_REPLY_TOKEN_MAX_USES` | `25` † | FR-022. |
| `EMAIL_IN_MAX_MESSAGE_SIZE_MIB` | `25` † | FR-044. Applies only while `EMAIL_IN_ENABLED`. |
| `EMAIL_IN_MAX_ATTACHMENTS` | `20` † | Per message, inline images included. |
| `EMAIL_IN_MAX_REMOTE_IMAGES` | `10` † | Per message (FR-031). |
| `EMAIL_IN_FAILURE_NOTICE_EXCERPT_LENGTH` | `500` † | Characters (FR-035). |
| `EMAIL_IN_RAW_MESSAGE_RETENTION_DAYS` | `7` | FR-047; `0` = do not retain. |
| `EMAIL_IN_LOG_RETENTION_DAYS` | `90` † | Retention of `EmailInLog` rows. |
| `RATE_LIMITING_EMAIL_IN_SENDER_RULES` | `[(60, 10), (3600, 100)]` † | Per claimed sender address. |
| `RATE_LIMITING_EMAIL_IN_CHANNEL_RULES` | `[(60, 30), (3600, 300)]` † | Per destination channel. |
| `RATE_LIMITING_EMAIL_IN_NOTICE_RULES` | `[(3600, 3), (86400, 10)]` † | Failure notices per recipient address. |
| `RATE_LIMITING_MIRROR_REALM_RULES` | unchanged | Reused as the per-organization limit. |

Invalid combinations (mode `"authentication_results"` without an authserv-id
and at least one trusted network) fail a Django system check at startup rather
than silently verifying nothing or everything.

## Management commands

| Command | Purpose |
| --- | --- |
| `manage.py email_in_log [--realm R] [--sender ADDR] [--since …] [--outcome …]` | Query the audit trail (SC-009). Prints time, redacted recipient, claimed sender, verification result, resolved user, channel, outcome, reason. |
| `manage.py email_in_log --show-raw <log id>` | Print a retained raw message. Server shell access only. |
| `manage.py email_in_cleanup` | Delete expired raw messages, expired reply tokens, and old log rows. Run daily from `puppet/zulip/files/cron.d/`. |
| `manage.py send_to_email_mirror` (existing, development) | Gains `--verified-as-from` so a developer can simulate a verified sender locally. Because the flag fabricates a verification verdict, it must raise `CommandError` unless `settings.DEVELOPMENT` is true (the command itself has no such restriction today). |

## Logging

The existing `zerver.lib.email_mirror` logger and
`/var/log/zulip/email_mirror.log` are reused. Log lines carry the same fields
as `EmailInLog` and pass through `redact_email_address`, extended to redact
the new address forms. Bodies, attachment contents, and tokens are never
logged.
