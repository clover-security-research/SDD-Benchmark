# Contract: Instance configuration (`app.ini`)

The settings load into `setting.Actions.ExternalSecrets` from `modules/setting/actions.go`. They are documented in `custom/conf/app.example.ini`, with a companion docs PR for the config cheat sheet (docs/development.md).

```ini
[actions.external_secrets]
;; Allow organizations to resolve Actions secrets from external backends (HashiCorp Vault, AWS Secrets Manager).
;ENABLED = false
;;
;; Hosts Gitea may contact for external secret backends, same syntax as [migrations] ALLOWED_HOST_LIST.
;; Empty allows no backend. Private addresses need an IP or CIDR entry, a host name is not enough.
;; Checked on every connection, including after DNS resolution and redirects.
;ALLOWED_HOST_LIST =
;;
;; Timeout of a single backend request.
;REQUEST_TIMEOUT = 10s
;;
;; Maximum time to resolve all external secrets of a job before it fails.
;RESOLVE_TIMEOUT = 30s
;;
;; Maximum concurrent backend requests per connection and Gitea process; further requests queue.
;MAX_CONCURRENT_REQUESTS_PER_CONNECTION = 8
```

Cron tasks are registered in `services/cron/tasks_actions.go` and configured with the standard `[cron.*]` keys:

```ini
[cron.actions_secret_backend_leases]
;; Renews and revokes external secret leases. Revocation must happen within 60 seconds of a job ending.
;ENABLED = true
;RUN_AT_START = true
;SCHEDULE = @every 30s

[cron.actions_secret_backend_health]
;ENABLED = true
;RUN_AT_START = false
;SCHEDULE = @every 10m
```

Both tasks do nothing when `[actions.external_secrets] ENABLED = false`. The lease sweeper keeps running when the feature is disabled but leases are still outstanding, so turning the feature off never strands live credentials.

Load-time validation errors are fatal like other `[actions]` errors:

- `REQUEST_TIMEOUT` ≤ 0 or `RESOLVE_TIMEOUT` ≤ 0;
- `MAX_CONCURRENT_REQUESTS_PER_CONNECTION` < 1.

Operator note for the docs: runners' `fetch_timeout` should exceed `RESOLVE_TIMEOUT` when backends are slow ([research.md](../research.md) R3).
