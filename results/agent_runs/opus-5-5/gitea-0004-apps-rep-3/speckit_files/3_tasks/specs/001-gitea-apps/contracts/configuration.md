# Contract: Configuration (`app.ini`)

New section, loaded by `modules/setting/apps.go` and documented in `custom/conf/app.example.ini`:

```ini
;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;
;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;
;[apps]
;;
;; Enable Gitea Apps. When disabled, app pages, the app API and all app credentials are unavailable; data is kept.
;ENABLED = true
;;
;; Allow users to register apps under their own account. Organization owners can always register apps.
;ALLOW_USER_APPS = true
;;
;; Lifetime of installation tokens. Values above 1h are capped at 1h.
;INSTALLATION_TOKEN_LIFETIME = 1h
;;
;; Lifetime of tokens an app uses to act on behalf of a user. Refresh tokens are valid for 30 days.
;USER_TOKEN_LIFETIME = 8h
;;
;; Maximum number of apps per user or organization.
;MAX_APPS_PER_OWNER = 100
;;
;; Maximum size of an app logo downloaded from a URL.
;LOGO_MAX_SIZE = 1 MiB
```

Related existing settings that apply unchanged:

| Setting | Effect on apps |
|---|---|
| `[security] EGRESS_MODE`, `ALLOWED_HOST_LIST` | Logo downloads and every redirect hop |
| `[webhook] ALLOWED_HOST_LIST`, `DELIVER_TIMEOUT`, `SKIP_TLS_VERIFY`, `PROXY_*` | App deliveries |
| `[security] DISABLE_WEBHOOKS` | Also stops app deliveries |
| `[oauth2] ENABLED` | User-to-server tokens need it. When it is off, the authorize flow is unavailable, while installation tokens and App JWTs still work |

The [configuration cheat sheet](https://docs.gitea.com/administration/config-cheat-sheet) needs a companion PR copying this block verbatim (`docs/development.md`).
