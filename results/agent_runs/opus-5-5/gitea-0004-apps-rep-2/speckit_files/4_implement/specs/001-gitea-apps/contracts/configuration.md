# Contract: `[apps]` configuration

Added to `modules/setting/apps.go`, documented in `custom/conf/app.example.ini` and (companion PR) the configuration cheat sheet.

```ini
;[apps]
;; Enable Gitea Apps. When false, app pages and endpoints are unavailable and app, installation
;; and app user tokens are rejected; existing data is kept.
;ENABLED = true
;; Allow users to register apps under their own account. Organization owners can always register apps.
;ALLOW_USER_APPS = true
;; Lifetime of installation tokens. Maximum 1h.
;INSTALLATION_TOKEN_LIFETIME = 1h
;; Lifetime of access tokens issued to apps acting on behalf of a user.
;USER_TOKEN_LIFETIME = 8h
;; Maximum number of apps per user or organization.
;MAX_APPS_PER_OWNER = 100
;; Maximum size of an app logo, in bytes.
;MAX_LOGO_SIZE = 1048576
```

| Key | Type | Default | Validation |
|---|---|---|---|
| `ENABLED` | bool | `true` | |
| `ALLOW_USER_APPS` | bool | `true` | |
| `INSTALLATION_TOKEN_LIFETIME` | duration | `1h` | > 0; values > 1h are clamped to 1h with a startup warning |
| `USER_TOKEN_LIFETIME` | duration | `8h` | > 0 |
| `MAX_APPS_PER_OWNER` | int | `100` | ≥ 1 |
| `MAX_LOGO_SIZE` | int64 bytes | `1 * 1024 * 1024` | > 0 |

Related existing settings that apply unchanged: `[security] EGRESS_MODE` / `ALLOWED_HOST_LIST` (logo downloads), `[webhook] *` (deliveries), `[oauth2] ENABLED` (must be true for user-to-server tokens), `[oauth2] REFRESH_TOKEN_EXPIRATION_TIME` (refresh tokens, default 730h ≈ 30 days), `[security] DISABLE_WEBHOOKS` (also stops app deliveries).
