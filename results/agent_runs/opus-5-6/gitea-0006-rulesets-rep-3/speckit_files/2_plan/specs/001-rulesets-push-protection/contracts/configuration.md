# Contract: Configuration, Audit and Metrics

## `app.ini`

```ini
[ruleset]
;; Enforce rulesets and show their settings. While off, existing rulesets are kept but not enforced.
;ENABLED = true
;; Scan for the built-in secret types. Custom patterns of rulesets always apply.
;BUILTIN_SECRET_PATTERNS = true
;; Timeout for a request to an external check, in seconds
;EXTERNAL_CHECK_TIMEOUT = 10
;; Days to keep evaluations, 0 keeps them forever. Bypassed evaluations are always kept.
;INSIGHTS_RETENTION_DAYS = 180
;; Maximum number of rulesets per organization or repository
;MAX_PER_OWNER = 75
```

New cron tasks: `cleanup_ruleset_evaluations` (daily) and `update_external_checks` (every 30 seconds). Both are added to `custom/conf/app.example.ini`, which needs a companion change in the documentation repository.

External checks use the existing `[security] ALLOWED_HOST_LIST`, `EGRESS_MODE` and `[webhook]` host, proxy and TLS settings.

## Audit events

| Repository | Organization |
|---|---|
| `repository:ruleset:add`, `:update`, `:remove` | `organization:ruleset:add`, `:update`, `:remove` |
| `repository:ruleset:bypass:approve`, `:deny` | |
| `repository:externalcheck:add`, `:update`, `:remove` | `organization:externalcheck:add`, `:update`, `:remove` |

Updates name the changed parts: enforcement, targets, rules, bypass list, reviewers, or per-repository Evaluate with the repository. Shared secrets and patterns are not included.

## Metrics

| Name | Type | Labels |
|---|---|---|
| `gitea_ruleset_evaluations_total` | counter | `outcome` |
| `gitea_ruleset_push_protection_blocks_total` | counter | `secret_type` (`custom` for custom patterns) |
| `gitea_ruleset_bypass_requests_total` | counter | `status` |
| `gitea_ruleset_bypass_decision_seconds` | histogram | |
| `gitea_ruleset_external_check_seconds` | histogram | |
| `gitea_ruleset_external_check_failures_total` | counter | `reason` |
