# Contract: Operator configuration, audit and metrics

## `app.ini`

Document these in `custom/conf/app.example.ini` using the commented style, and in a companion PR to the config cheat sheet (`docs/development.md`).

```ini
;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;
;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;
;[ruleset]
;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;
;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;
;;
;; Enable rulesets. When disabled, no rulesets are evaluated and their pages and API return "not found"; existing configuration is kept.
;ENABLED = true
;;
;; Scan pushes against the built-in secret patterns. Custom patterns of rulesets stay in effect when disabled.
;BUILTIN_SECRET_PATTERNS = true
;;
;; Timeout of one external check request.
;EXTERNAL_CHECK_TIMEOUT = 10s
;;
;; Maximum number of rulesets per organization or user, including rulesets of their repositories.
;MAX_RULESETS_PER_OWNER = 75

;[cron.cleanup_ruleset_insights]
;; Delete Rule Insights evaluations and decided bypass requests older than OLDER_THAN.
;ENABLED = true
;RUN_AT_START = false
;NOTICE_ON_SUCCESS = false
;SCHEDULE = @every 24h
;OLDER_THAN = 4320h
```

External checks use `[security] ALLOWED_HOST_LIST` and `[security] EGRESS_MODE`, plus `[proxy]`, the same as other outbound requests. Operators allow internal check hosts there, for example `ALLOWED_HOST_LIST = private` or a CIDR.

## Audit actions (`models/audit/action.go`)

These are recorded only when audit logging is enabled (FR-044).

| Action ID | Message template |
|---|---|
| `organization:ruleset:add` | `Added ruleset {ruleset} to organization {scope}.` |
| `organization:ruleset:update` | `Updated ruleset {ruleset} of organization {scope} (enforcement {old_enforcement} → {new_enforcement}).` |
| `organization:ruleset:remove` | `Removed ruleset {ruleset} from organization {scope}.` |
| `repository:ruleset:add` / `update` / `remove` | same, scoped to the repository |
| `repository:ruleset:bypassrequest:approve` | `Approved bypass request #{request} for ruleset {ruleset} on {ref} in {scope}.` |
| `repository:ruleset:bypassrequest:deny` | `Denied bypass request #{request} for ruleset {ruleset} on {ref} in {scope}.` |
| `repository:externalcheck:add` / `remove` | `Added external check {check} to {scope}.` / `Removed external check {check} from {scope}.` |

## Prometheus metrics (`[metrics] ENABLED = true`)

| Metric | Type | Labels |
|---|---|---|
| `gitea_ruleset_evaluations_total` | counter | `outcome` = pass, fail, bypassed, evaluate_fail |
| `gitea_ruleset_push_protection_blocks_total` | counter | `secret_type` (pattern ID; custom patterns as `custom`, to bound cardinality) |
| `gitea_ruleset_bypass_requests_total` | counter | `status` = created, approved, denied, expired |
| `gitea_ruleset_bypass_decision_seconds` | histogram | none. Request creation to decision |
| `gitea_ruleset_external_check_duration_seconds` | histogram | `result` = success, failure, error, pending. The failure rate is derived from the counts |
