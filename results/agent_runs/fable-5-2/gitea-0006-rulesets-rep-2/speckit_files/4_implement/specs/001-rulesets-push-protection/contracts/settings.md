# Contract: Operator settings, cron, metrics, audit

## `app.ini`

New section, added to `custom/conf/app.example.ini` and, through a companion pull request, to the configuration cheat sheet in the documentation repository.

```ini
[rulesets]
;; Enable rulesets, push protection and Rule Insights. When disabled nothing is enforced or evaluated, the pages are hidden and stored data is kept.
;ENABLED = true
;; Maximum number of rulesets per organization and per repository
;MAX_PER_OWNER = 75
;; Days to keep Rule Insights entries
;INSIGHTS_RETENTION_DAYS = 180
;; Scan pushes with the built-in secret patterns. Custom patterns of rulesets are not affected.
;BUILTIN_SECRET_PATTERNS_ENABLED = true
;; Time budget for scanning one push for secrets. A push that cannot be scanned in time is rejected by active rulesets.
;SECRET_SCAN_TIMEOUT = 10s
;; Default timeout of one request to an external check
;EXTERNAL_CHECK_TIMEOUT = 10s
```

External checks use the existing `[security] EGRESS_MODE` and `[security] ALLOWED_HOST_LIST` (and the webhook proxy settings) without new keys.

## Cron

`cleanup_ruleset_insights` (enabled, daily): removes evaluations, findings and decided bypass requests older than `INSIGHTS_RETENTION_DAYS`, marks pending requests older than 7 days as expired, and removes external check runs older than the retention period.

## Metrics

Exposed on the existing `/metrics` endpoint when `[metrics] ENABLED = true`.

| Metric | Type | Labels |
|---|---|---|
| `gitea_ruleset_evaluations_total` | counter | `outcome` |
| `gitea_ruleset_push_protection_blocks_total` | counter | `secret_type` (built-in pattern ID, or `custom`) |
| `gitea_ruleset_bypass_requests_total` | counter | `status` |
| `gitea_ruleset_bypass_request_decision_seconds` | histogram | — |
| `gitea_ruleset_external_check_duration_seconds` | histogram | — |
| `gitea_ruleset_external_check_failures_total` | counter | — |

No repository, user or check-name labels.

## Audit events

Recorded when audit recording is enabled.

| Action | Metadata |
|---|---|
| `organization:ruleset:add`, `repository:ruleset:add` | ruleset name, enforcement |
| `organization:ruleset:update`, `repository:ruleset:update` | ruleset name and which of enforcement, targets, rules, bypass list, reviewers changed (old and new enforcement) |
| `organization:ruleset:remove`, `repository:ruleset:remove` | ruleset name |
| `repository:ruleset:bypassrequest:approve`, `repository:ruleset:bypassrequest:deny` | request number, ruleset name, requester, ref |
| `organization:externalcheck:add/update/remove`, `repository:externalcheck:add/update/remove` | check name, URL host |

Audit metadata never contains shared secrets, secret values, previews or fingerprints.
