# Contract: Configuration, CLI and web UI

## `app.ini` (`custom/conf/app.example.ini`, `modules/setting/audit.go`)

```ini
[audit]
;; Turns on compliance mode: fail-closed recording, tamper-evident hash chain,
;; streaming, legal holds and retention managed in Admin > Audit. Requires RECORD_OUTPUT = database.
;COMPLIANCE = false
;; In compliance mode, only seeds the initial retention (at least 90 days, otherwise 365 is used).
;RETENTION_DAYS = 30
;; How often a chain checkpoint is recorded and streamed.
;CHECKPOINT_INTERVAL = 1h
;; Events per streamed batch.
;STREAM_BATCH_SIZE = 500
;; Undelivered events per destination before the oldest are skipped and a stream gap is recorded.
;STREAM_BACKLOG_CAP = 1000000
;; How often idle destinations are probed.
;HEALTH_PROBE_INTERVAL = 5m
```

```ini
;[cron.audit_chain_checkpoint]
;ENABLED = true
;SCHEDULE = @every 1h  ; defaults to [audit].CHECKPOINT_INTERVAL
```

- `COMPLIANCE = true` with `RECORD_OUTPUT = disabled` → fatal startup error (FR-002).
- Outbound connections follow `[security] EGRESS_MODE` and `ALLOWED_HOST_LIST`, with no new keys.
- A companion `WIP:` PR to the docs repository copies this text into the configuration cheat sheet and adds the action catalog page.

## CLI (`cmd/admin_audit.go`)

```text
gitea admin audit verify [--checkpoint <seq>:<hash>]
```

Runs verification synchronously against the database, prints `OK up to seq N` or `BROKEN at seq N: <content|order|missing|checkpoint>`, exits 0 or 1, and records `system:audit:verify` with origin `cli`. This lets an operator verify from the host even when the web UI is unavailable.

## Web UI (Go templates, Fomantic and `tw-*`, no new Vue component)

**Admin → Monitoring → Audit** (`/-/admin/monitor/audit_logs`, existing page): adds filters for time range, actor type, scope and service accounts, and keeps the Export button. New tabs:

| Path (under `/-/admin/audit`) | Template | Content |
|---|---|---|
| `/destinations` | `admin/audit/destinations.tmpl` | List with health label, backlog and last success. Admins also see `last_error`. |
| `/destinations/new`, `/destinations/{id}` | `admin/audit/destination_edit.tmpl` | Form. Credential fields show "Set" or "Not set" and are never filled in. |
| `/settings` | `admin/audit/settings.tmpl` | Retention (shows pending grace), sensitive fields (baseline read-only, custom editable), org-destination toggle |
| `/holds` | `admin/audit/holds.tmpl` | Active and lifted holds, place-hold form, lift with reason |
| `/service-accounts` | `admin/audit/service_accounts.tmpl` | Flag and unflag (self disabled) |
| `/verify` | `admin/audit/verify.tmpl` | Run verification (optional checkpoint), latest result |

**Org → Settings → Audit** (`/org/{org}/settings/audit_logs`, existing, `RequireOwner`): the listing now covers the org slice (org and repositories owned at event time), plus an Export button (`/org/{org}/settings/audit_logs/export`) and a **Destination** sub-page (`org/settings/audit_destination.tmpl`) that shows generic status only.

All POST forms use the standard CSRF-protected form handling. Locale strings go into `options/locale/locale_en-US.json` under `audit.*`.
