# Contract: Configuration

New section in `app.ini`, mirrored in `custom/conf/app.example.ini` and the configuration cheat sheet.

```ini
[service_desk]
;; Enable Service Desk for the instance. Email intake also needs [email.incoming] ENABLED = true.
ENABLED = false
;; authserv-id of the mail server that receives mail for the incoming mailbox. Messages it marked
;; dmarc=pass are attributed to the matching account. Empty: emails are never attributed to accounts.
TRUSTED_AUTHSERV_ID =
;; How long a portal sign-in link works.
PORTAL_LINK_LIFETIME = 168h
;; Maximum Cc participants taken from one message.
MAX_CC_PER_MESSAGE = 10
;; Images referenced by a message that are downloaded and stored with the request.
IMAGE_MAX_COUNT = 20
IMAGE_MAX_SIZE = 5242880
IMAGE_TIMEOUT = 10s
;; Limits per hour. 0 disables a limit.
REQUESTS_PER_SENDER = 10
REQUESTS_PER_DESK = 200
FORM_SUBMISSIONS_PER_IP = 5
PORTAL_LINKS_PER_ADDRESS = 3
PORTAL_LINKS_PER_IP = 10
```

In Go the image size default is written `5 * 1024 * 1024`.

## Behaviour tied to existing settings

| Setting | Effect on Service Desk |
|---|---|
| `[service_desk] ENABLED = false` | Unit globally disabled: no settings, tab, addresses, form, portal, API routes or intake (FR-001) |
| `[email.incoming] ENABLED = false` | No desk or reply addresses; web form and portal still work; customer emails carry no `Reply-To` |
| `[mailer] ENABLED = false` | Desk cannot be enabled (settings page explains why) |
| `[security] EGRESS_MODE`, `ALLOWED_HOST_LIST` | Image downloads obey them, and additionally never contact non-public addresses even if the list allows them (FR-009a) |
| `[proxy]` | **Not used** for image downloads; they are made directly so the address check applies to the real destination. An instance that can reach the internet only through a proxy stores no remote images and shows the placeholder |
| `[attachment]` | Type and size limits apply to email, form and portal attachments (FR-005). Downloaded images are checked by content instead and use the limits above |
| `[service] ENABLE_CAPTCHA`, `CAPTCHA_TYPE` | Web form requires the captcha when enabled (FR-042) |
| `[cron.cleanup_desk_portal_tokens]` | New cron task removing expired sign-in links, enabled by default |

## Image download rules (FR-009)

- Schemes `http` and `https` only; at most 3 redirects, each hop re-checked at connect time against the resolved address.
- A response is stored only if its bytes decode as PNG, JPEG, GIF or WebP. The declared `Content-Type` and the URL extension are ignored; SVG is never stored. The stored file name and type come from the detected format.
- Anything else — refusal by policy, timeout, size, non-image, HTTP error — yields the same placeholder and stores nothing of the response. The reason is logged at debug level on the server only.
