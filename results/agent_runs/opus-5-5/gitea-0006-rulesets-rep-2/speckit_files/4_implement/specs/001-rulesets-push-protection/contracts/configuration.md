# Contract: Instance configuration

Added to `custom/conf/app.example.ini` (with a companion cheat sheet PR in the docs repository) and loaded by `modules/setting/ruleset.go`.

```ini
[rulesets]
;; Set to false to disable rulesets, push protection, bypass requests, external checks and Rule Insights
;ENABLED = true
;; Scan with the built-in secret patterns; custom ruleset patterns still apply when false
;BUILTIN_SECRET_PATTERNS = true
;; Maximum rulesets per organization (organization rulesets) and per repository (repository rulesets)
;MAX_RULESETS_PER_OWNER = 75
;; Default and maximum timeout for external check requests
;EXTERNAL_CHECK_TIMEOUT = 10s
;; Rule Insights evaluations and external check results older than this are deleted
;INSIGHTS_RETENTION = 4320h
```

Cron tasks (standard `[cron.<name>]` keys `ENABLED`, `RUN_AT_START`, `SCHEDULE`, with locale keys `admin.dashboard.<name>`):

| Task | Default schedule | Purpose |
|---|---|---|
| `cleanup_ruleset_insights` | `@midnight` | Delete evaluations and check results older than `INSIGHTS_RETENTION` |
| `expire_ruleset_bypass_requests` | `@every 1h` | Mark pending requests older than 7 days as `expired` |

Queue `[queue.ruleset_external_check]` uses the standard queue settings.

External check destinations follow the existing `[security] EGRESS_MODE` and `ALLOWED_HOST_LIST`, and `[proxy]` settings. No new network settings are added.
