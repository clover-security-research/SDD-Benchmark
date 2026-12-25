# Contract: Configuration

New `[service_desk]` section in `custom/conf/app.example.ini` (documented in the config cheat sheet per `docs/development.md`).

| Key | Default | Meaning |
|-----|---------|---------|
| `ENABLED` | `false` | Instance switch (FR-033). Off: no UI, routes, mail routing, portal, form or API |
| `PORTAL_LINK_VALIDITY` | `168h` | Sign-in link lifetime |
| `PORTAL_SESSION_VALIDITY` | `24h` | Portal session lifetime |
| `MAX_IMAGES_PER_MESSAGE` | `20` | Remote and embedded images stored per message |
| `MAX_IMAGE_SIZE` | `5MiB` | Per-image limit |
| `MAX_CC_PER_REQUEST` | `20` | CC participant cap |
| `SENDER_RATE_LIMIT` | `5/10m` | Requests per sender per desk |
| `DESK_RATE_LIMIT` | `200/10m` | Requests per desk |
| `AUTO_REPLY_RATE_LIMIT` | `3/10m` | Auto-replies per recipient address |
| `TRUSTED_AUTHSERV_ID` | empty | Authserv-id of the receiving MTA whose `Authentication-Results` is trusted for sender verification; empty disables that path |

Prerequisite for email intake: `[email.incoming] ENABLED=true` with a `REPLY_TO_ADDRESS` containing `%{token}`. Web form and portal need only `[mailer]` (and `[service] ENABLE_CAPTCHA` for the form's captcha). Per-desk settings are stored in the repository unit config (see data-model.md) and edited at *Settings → Service Desk*.
