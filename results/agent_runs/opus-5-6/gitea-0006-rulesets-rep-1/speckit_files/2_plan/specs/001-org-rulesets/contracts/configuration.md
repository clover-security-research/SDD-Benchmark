# Contract: Configuration, metrics and audit

## `app.ini`

```ini
[ruleset]
;; Enable rulesets and push protection
ENABLED = true
;; Use the built-in credential patterns for push protection
DEFAULT_SECRET_PATTERNS = true
;; Default time to wait for an external check to respond
EXTERNAL_CHECK_TIMEOUT = 10s
;; Days to keep Rule Insights, 0 keeps them forever
INSIGHTS_RETENTION_DAYS = 180
;; Maximum number of rulesets per organization or repository
MAX_RULESETS_PER_OWNER = 75
```

External checks use the webhook network settings: `[security] ALLOWED_HOST_LIST` and `EGRESS_MODE`, and `[webhook] PROXY_URL`, `PROXY_HOSTS`, `SKIP_TLS_VERIFY`. To allow internal services, add their address range to the allowed host list; a host name entry is not enough for a private address.

Cron task `[cron.cleanup_rulesets]`: applies retention, stores expired request states. Enabled, daily.

`custom/conf/app.example.ini` is updated; the configuration cheat sheet needs a companion PR in the documentation repository.

## Metrics

| Name | Type | Labels |
|---|---|---|
| `gitea_ruleset_evaluations_total` | counter | `outcome` |
| `gitea_ruleset_push_protection_blocks_total` | counter | `credential_type` |
| `gitea_ruleset_bypass_requests_total` | counter | `status` |
| `gitea_ruleset_bypass_decision_seconds` | histogram | none |
| `gitea_ruleset_external_check_seconds` | histogram | `result` |

## Audit actions

`organization:` and `repository:` variants of `ruleset:add`, `ruleset:update` (metadata: name, old and new enforcement, whether the bypass list changed), `ruleset:remove`, `ruleset:check:add`, `ruleset:check:update`, `ruleset:check:remove`; and `repository:ruleset:bypass:approve`, `repository:ruleset:bypass:deny`. Metadata never contains reasons, findings or secrets.
