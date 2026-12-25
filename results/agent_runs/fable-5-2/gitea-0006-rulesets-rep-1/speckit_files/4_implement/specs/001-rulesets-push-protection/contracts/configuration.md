# Contract: Operator configuration, audit and metrics

## `app.ini`

```ini
[rulesets]
;; Evaluate rulesets and show their pages. When false, stored rulesets and history are kept but not used.
;ENABLED = true
;; Maximum number of rulesets per organization or repository.
;MAX_RULESETS = 75
;; Use the built-in secret patterns for push protection. Custom patterns of a ruleset are not affected.
;BUILTIN_SECRET_PATTERNS_ENABLED = true
;; Time limit for scanning one pushed ref. A scan that exceeds it counts as not evaluated.
;PUSH_PROTECTION_SCAN_TIMEOUT = 60s
;; Default and maximum time to wait for an external check to answer.
;EXTERNAL_CHECK_TIMEOUT = 10s
;; Days to keep Rule Insights entries and bypass requests, 0 keeps them forever.
;INSIGHTS_RETENTION_DAYS = 180
```

External checks use the existing outbound request settings of webhooks: `[security] EGRESS_MODE`, `[webhook] ALLOWED_HOST_LIST`, `[webhook] PROXY_URL` and `[webhook] SKIP_TLS_VERIFY`.

Cron tasks, configurable like the existing ones under `[cron.<name>]`:

| Task | Default | Does |
|------|---------|------|
| `delete_old_ruleset_insights` | daily | removes evaluations, findings, bypass requests and check runs older than the retention period |
| `expire_ruleset_bypass_requests` | hourly | marks pending requests older than 7 days as expired and notifies the requester |

## Audit actions

Recorded when `[audit] RECORD_OUTPUT` is enabled (FR-038).

| Action | Scope |
|--------|-------|
| `repository:ruleset:add`, `:update`, `:remove` | repository |
| `organization:ruleset:add`, `:update`, `:remove` | organization |
| `repository:ruleset:bypassrequest:approve`, `:deny` | repository |
| `repository:externalcheck:add`, `:remove` | repository |
| `organization:externalcheck:add`, `:remove` | organization |

`:update` metadata names the ruleset and says whether enforcement or the bypass list changed, with old and new enforcement.

## Metrics

Exposed on `/metrics` when `[metrics] ENABLED` is true (FR-039).

| Metric | Type | Labels |
|--------|------|--------|
| `gitea_ruleset_evaluations_total` | counter | `outcome` |
| `gitea_ruleset_push_protection_blocks_total` | counter | `secret_type` (built-in ID or `custom`) |
| `gitea_ruleset_bypass_requests_total` | counter | `status` |
| `gitea_ruleset_bypass_request_decision_seconds` | histogram | `decision` |
| `gitea_ruleset_external_check_duration_seconds` | histogram | `result` |
