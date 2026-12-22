# Contract: Configuration (`app.ini`)

New section, added to `custom/conf/app.example.ini` and the config cheat sheet (companion docs PR):

```ini
[apps]
;; Enable Gitea Apps. When disabled, app pages, app assertions, installation tokens and
;; user-to-server tokens of apps are refused; data is kept.
ENABLED = true
;; Allow ordinary users to register apps under their own account.
;; Organization owners can always register apps under their organizations.
ALLOW_USER_APPS = true
;; Lifetime of installation tokens, at most 1h.
INSTALLATION_TOKEN_EXPIRATION = 1h
;; Lifetime of user-to-server access tokens. Refresh tokens are valid for 30 days.
USER_TOKEN_EXPIRATION = 8h
;; Maximum number of apps per user or organization.
MAX_APPS_PER_OWNER = 100
;; Maximum size of an app logo download or upload.
LOGO_MAX_SIZE = 1MB
```

Loading (`modules/setting/apps.go`): values above 1h for `INSTALLATION_TOKEN_EXPIRATION` are clamped to 1h with a warning. Logo and webhook downloads obey the existing `[security] ALLOWED_HOST_LIST` and `[webhook] ALLOWED_HOST_LIST`.

Cron (`services/cron/tasks_basic.go`): `cleanup_apps` every hour removes expired installation tokens, manifest codes and manifest drafts.
