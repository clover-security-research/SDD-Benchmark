# Contract: Server Settings and Interface

## Server settings (`/etc/zulip/settings.py`)

| Setting | Default | Meaning |
| --- | --- | --- |
| `EMAIL_IN_ENABLED` | `False` | Main switch. Also requires `EMAIL_GATEWAY_PATTERN` |
| `EMAIL_IN_REALMS` | `None` | Subdomains allowed to use it; `None` means all |
| `EMAIL_IN_TRUSTED_AUTHSERV_IDS` | `[]` | Servers whose `Authentication-Results` SPF result is trusted when polling |
| `EMAIL_IN_REPLY_ADDRESS_LIFETIME_DAYS` | `90` | |
| `EMAIL_IN_RAW_MAIL_RETENTION_DAYS` | `7` | 0 disables raw mail storage |
| `EMAIL_IN_RECORD_RETENTION_DAYS` | `90` | Minimum 6 |

Rate limits and image limits are constants next to `RATE_LIMITING_MIRROR_REALM_RULES`.

`manage.py clean_up_inbound_email` runs hourly on every application server. It deletes expired raw mail and records, and resolves records still pending after 24 hours.

## Channel settings, General tab

Shown only when `realm_email_in_available`.

| Viewer | Sees |
| --- | --- |
| Can administer | Checkbox **Allow posting by email**. When on: the address, **Copy address**, **Replace address** (with confirmation) and **Allow email from people outside your organization** |
| Can post only | The address and **Copy address** when on; nothing when off |
| Neither | Nothing |

- Help text under the checkbox: people post as themselves, their email provider must sign their mail, and addresses made with **Generate email address** are not affected by this setting.
- Help text under the external option: anyone outside the organization who has the address will be able to post.
- If the viewer can administer but not post, the external option is disabled with a tooltip giving the reason.
- **Generate email address** stays as it is.

## Organization settings

A **Misaddressed email** dropdown next to **Moderation requests**, listing private channels and "Disabled". Shown only when `server_email_in_misaddressed_routing_available` and `realm_email_in_available`.
