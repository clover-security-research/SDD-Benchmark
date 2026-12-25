# Draft for the documentation repository

This is the companion change for the separate documentation repository. A maintainer has to open that pull request.

## Configuration cheat sheet

```ini
;[audit]
;; Where security relevant events are recorded: "disabled" or "database".
;; With "database" the events are shown in the admin, organization, repository
;; and user settings.
;RECORD_OUTPUT = disabled
;;
;; Days to keep recorded events, 0 keeps them forever. Pruning is done by the
;; "cron.delete_old_audit_events" task. Not used in compliance mode, where site
;; administrators set the retention under Admin -> Audit.
;RETENTION_DAYS = 30
;;
;; Compliance mode refuses privileged changes which can't be recorded, redacts
;; credentials, makes later changes to the log detectable and offers streaming,
;; retention, legal holds and an API. Requires RECORD_OUTPUT = database and an
;; integrity key. After it was enabled once, holds, the minimum retention and
;; waiting periods stay in force even if it is turned off again.
;COMPLIANCE_ENABLED = false
;;
;; Key for tamper-evidence, at least 32 characters. Required in compliance mode.
;; Generate it with "gitea generate secret AUDIT_INTEGRITY_KEY" and back it up
;; separately from the database: without it, recorded events can't be verified.
;; Keep it configured after turning compliance mode off, otherwise events
;; recorded in compliance mode are no longer purged.
;INTEGRITY_KEY =
;;
;; Read the key from a file instead, e.g. file:/etc/gitea/audit_key
;INTEGRITY_KEY_URI =
;;
;; Lowest retention in days which site administrators can set in compliance mode
;MIN_RETENTION_DAYS = 90
```

## Audit log and compliance

Compliance mode turns the audit log into evidence: privileged changes are refused if they can't be recorded, credentials are redacted, and later changes to the log can be detected.

### Enable compliance mode

1. Generate a key with `gitea generate secret AUDIT_INTEGRITY_KEY`.
2. Store a copy of the key separately from the database backups. Without it, recorded events can no longer be verified or purged.
3. Set the options and restart Gitea. Stop all nodes of a cluster before changing the mode:

```ini
[audit]
RECORD_OUTPUT = database
COMPLIANCE_ENABLED = true
INTEGRITY_KEY_URI = file:/etc/gitea/audit_key
```

Site administrators then find the settings under **Site Administration → Audit**, owners of an organization under **Settings → Audit** of the organization.

Events recorded before are kept and shown redacted, but can't be verified.

### Find and export events

Filter by time, actor, action, target and origin, and download the matching events as newline-delimited JSON. Compare the number of lines with the `X-Total-Count` header to detect an incomplete export. The same is available in the API:

- `GET /api/v1/admin/audit-log` and `/api/v1/admin/audit-log/export`
- `GET /api/v1/orgs/{org}/audit-log` and `/api/v1/orgs/{org}/audit-log/export`

### Stream events

A destination receives every event recorded after it was added, either by HTTPS as newline-delimited JSON or by syslog over TLS (RFC 5425). Destinations of the site receive all events, those of an organization only its own.

- The certificate must be trusted by the system. It can't be ignored.
- `[security].ALLOWED_HOST_LIST` applies. Add internal destinations to it.
- Events can arrive more than once. Use `id` to detect duplicates.
- Undelivered events are retried for as long as they are retained.

### Checkpoints

At least hourly, destinations of the site also receive a record of the type `checkpoint`. Keep them: only a checkpoint outside of the server proves that the latest events weren't removed.

### Retention and legal holds

Events are kept for at least one year when compliance mode is first enabled. A longer retention applies at once. Shortening it and lifting a legal hold need a reason and take effect after 7 days, until then every site administrator can cancel them. `MIN_RETENTION_DAYS` is the lowest value which can be set.

A legal hold protects the events of an organization, a user, a time range, or a combination.

These rules stay in force after compliance mode is turned off.

### Verify the log

Use the Integrity page or the command line:

```bash
gitea admin audit verify --checkpoint checkpoint.json
```

The exit code is 0 if the log is intact, 1 if it was altered and 2 if it could not be verified.

After restoring a backup or changing the integrity key, stop Gitea and run:

```bash
gitea admin audit acknowledge --reason "restored the backup of 24 December"
```

This doesn't recover events. Later verifications keep reporting the range.

### What verification does not cover

- Someone with both the integrity key and access to the database can rewrite the log. Only checkpoints outside of the server reveal it.
- Events recorded before compliance mode was enabled, or while it was off.
- Actions which don't go through Gitea, such as direct changes to the database or to repositories on disk.
