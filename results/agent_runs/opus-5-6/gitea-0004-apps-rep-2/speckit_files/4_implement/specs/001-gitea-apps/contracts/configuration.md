# Contract: Configuration and cron

New section in `modules/setting/apps.go`, documented in `custom/conf/app.example.ini` and, by a companion pull request, in the documentation repository.

```ini
[apps]
ENABLED = true
ALLOW_USER_APPS = true
INSTALLATION_TOKEN_LIFETIME = 1h
USER_TOKEN_LIFETIME = 8h
MAX_APPS_PER_OWNER = 100
LOGO_MAX_SIZE = 1MB
```

| Key | Invalid values |
|---|---|
| `INSTALLATION_TOKEN_LIFETIME` | Above 1h: 1h is used, with a startup warning. Zero or negative: the default |
| `USER_TOKEN_LIFETIME` | Above 8h: 8h is used, with a startup warning. Zero or negative: the default |
| `MAX_APPS_PER_OWNER` | `-1` means no limit; `0` allows none |
| `LOGO_MAX_SIZE` | Zero or negative: the default |

These settings exist only in the instance's configuration.

## Related existing settings

| Setting | Effect on apps |
|---|---|
| `[security] ALLOWED_HOST_LIST`, `EGRESS_MODE` | Destinations of logos and webhooks |
| `[oauth2] ENABLED` | If off, acting for a user is unavailable; everything else works |
| `[oauth2] INVALIDATE_REFRESH_TOKENS` | Detection of reused refresh tokens |
| `[security] DISABLE_WEBHOOKS` | No app deliveries |
| `[packages] ENABLED`, `[repository] DISABLE_HTTP_GIT` | The surface is unavailable to apps as well |
| `[audit] RECORD_OUTPUT` | Audit entries |

## Cron

| Task | Default | Action |
|---|---|---|
| `cleanup_apps` | enabled, every 10 minutes, at start | Deletes installation tokens that ended over an hour ago, expired manifest drafts (with their logo) and codes, and webhooks of deleted apps whose last notice was attempted |

Expiry is always checked on use as well; the task only removes data.

## Metrics

Added to the existing Prometheus collector:

| Metric | Labels |
|---|---|
| `gitea_apps` | – |
| `gitea_app_installations_active` | – |
| `gitea_app_installation_tokens_issued_last_hour` | – |
| `gitea_app_webhook_deliveries_last_hour` | `result`: `success`, `failure` |

The success rate is `success / (success + failure)`.
