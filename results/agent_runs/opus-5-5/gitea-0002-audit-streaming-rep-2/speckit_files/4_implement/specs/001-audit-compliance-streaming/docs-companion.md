# Docs companion draft (gitea/docs, `WIP:` until the Gitea PR merges)

## Config cheat sheet: `[audit]`

Add after `RETENTION_DAYS`, copied verbatim from `custom/conf/app.example.ini`:

- `COMPLIANCE`: **false**: Compliance mode: tamper-evident chain, scoped audit API, streaming, legal holds, retention managed from Admin → Audit. Requires `RECORD_OUTPUT = database`.
- `COMPLIANCE_MIN_RETENTION_DAYS`: **90**: Lowest retention site admins can set in compliance mode, 0 is not allowed here.
- `COMPLIANCE_GRACE_DAYS`: **7**: Days before a lower retention, a lifted hold or a removed destination takes effect for purging.
- `ORG_STREAM_ALLOWED_HOST_LIST`: **_empty_**: Non-public hosts organization stream destinations may reach, in the same format as `[security] ALLOWED_HOST_LIST`. Instance destinations follow `[security] EGRESS_MODE` and `ALLOWED_HOST_LIST`.
- `SYSLOG_SD_ID`: **gitea@32473**: SD-ID used in RFC 5424 structured data of syslog destinations.

## Config cheat sheet: cron

- `cron.delete_old_audit_events`: with `[audit] COMPLIANCE = true` it is registered even when `RETENTION_DAYS = 0` and uses the retention, legal holds and stream delivery state from Admin → Audit.
- `cron.audit_stream_health` (new): `ENABLED`: **true**, `RUN_AT_START`: **false**, `SCHEDULE`: **@every 10m**. Only registered in compliance mode. Checks idle stream destinations and adds a system notice when one has been failing for over an hour.

## Administration → Audit log (new section)

### Compliance mode

Set `[audit] RECORD_OUTPUT = database` and `COMPLIANCE = true`, then restart. Gitea records that compliance mode was switched on or off. From then on every event gets a position in a SHA-256 hash chain within a few seconds, and Admin → Audit shows the tabs below.

### Reading and exporting

- Site admins: Admin → Audit, or `GET /api/v1/admin/audit/events` and `…/events/export` (NDJSON).
- Organization owners: Organization settings → Audit log, or `GET /api/v1/orgs/{org}/audit/events` and `…/events/export`. They see their organization's and its repositories' events.
- Pass the `X-Audit-Snapshot` value of the first page as `snapshot` to page through a stable result. Every read is itself recorded.

### Streaming to a SIEM

Admin → Audit → Destinations, or Organization settings → Audit log → Stream destination (one per organization).

- HTTPS: batches of NDJSON `POST`ed to the URL, with an optional authentication header. Only 2xx counts as delivered; redirects are not followed.
- Syslog: `syslog+tls://host:6514`, RFC 5424 messages over TLS (RFC 5425), with an optional client certificate.
- Events arrive in order, at least once; de-duplicate on `id`. A destination starts with the events recorded after it was added.
- Credentials are write-only. The list shows the last success, last error, backlog and lag.
- Organization destinations may only reach public hosts unless the site admin lists them in `ORG_STREAM_ALLOWED_HOST_LIST`.

### Retention and legal holds

- Admin → Audit → Retention sets how many days events are kept (0 keeps them forever). A lower value takes effect after the grace period, a higher one at once.
- Admin → Audit → Legal holds keeps all events of a user, an organization or a time range. Lifting a hold takes effect after the grace period and can't be undone.
- Events are only removed once they are past retention, not held, and delivered to every destination. Each cleanup records a purge event.
- `gitea admin audit purge --dry-run` shows what the next cleanup would remove and what keeps the rest.

### Verifying the chain

Admin → Audit → Verify, `POST /api/v1/admin/audit/verify`, or:

```sh
gitea admin audit verify [--from-seq N] [--to-seq M] [--checkpoints siem-export.ndjson] [--json]
```

It reports the first altered, missing, inserted or reordered event. Pass an export of the checkpoint events your SIEM received to also detect a chain rewritten from scratch. Exit code 0 means intact, 1 a break, 2 a usage or configuration error.

### Sensitive fields

Values of event details named like `password`, `token`, `secret`, `private_key`, `api_key`, `authorization` or `credential` are recorded as `***`, as are values shaped like tokens, JWTs, private keys and URL passwords. Admin → Audit → Sensitive fields adds more names.
