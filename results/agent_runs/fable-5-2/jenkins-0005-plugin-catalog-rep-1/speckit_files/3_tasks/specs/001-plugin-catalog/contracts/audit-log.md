# Contract: Audit log and system log lines

## Audit log (FR-046)

- **Logger**: `jenkins.plugincatalog.audit`, level `INFO`. Records also reach the Jenkins system log.
- **File**: `logs/plugin-catalog-audit.log` under the controller's home directory (the controller's existing logs-root setting is respected). Append-only; rotated like other controller task logs.
- **Line format** (one event per line, UTF-8):

```text
<ISO-8601 UTC time> <event> actor=<user id | maintenance-window> [key="value" ...]
```

- Values are quoted; `"` and `\` are escaped; line breaks and control characters are removed.
- Every value passes the redactor: no token, no address with user-info or token parameter (FR-012).
- Never logged: justifications, comments, notes, preview excerpts, certificates.
- Actions performed by a window carry `actor=maintenance-window`, `window=<run id>` and `cause-user=<user>` or `cause-entry=<plugin>`.

### Events

| Event | Keys |
|---|---|
| `catalog.enabled`, `catalog.disabled` | `seeded-entries` (first enable only) |
| `entry.added`, `entry.edited`, `entry.removed` | `plugin`, `policy`, `pinned-version`, `source`, `request`, `dependency-of`; for edits `changed` (field names) |
| `request.filed`, `request.edited` | `request`, `plugin`, `version`, `source`, `link`, `changed` |
| `request.approvals-cleared` | `request`, `cleared` (user ids) |
| `request.approval`, `request.approved`, `request.rejected` | `request`, `plugin`, `approvers` |
| `site.added`, `site.edited`, `site.deleted`, `site.moved`, `site.converted` | `site`, `name`, `url`, `owner`, `token-set` (true/false), `position`, `converted-from` |
| `link.allowlist.changed` | `added`, `removed` |
| `window.schedule.changed` | `schedule` |
| `action.queued`, `action.cancelled` | `id`, `plugin`, `action`, `version`, `request`, `reason` |
| `window.started`, `window.finished` | `window`, `trigger`, `installed`, `failed`, `skipped`, `restart` |
| `action.installed`, `action.already-installed`, `action.failed`, `action.skipped` | `id`, `window`, `plugin`, `action`, `version`, `source`, `url`, `sha256`, `reason`, `advisory`, `cause-user`, `cause-entry` |

Example:

```text
2026-12-24T05:00:14Z action.installed actor=maintenance-window window="17" cause-entry="git" id="42" plugin="git" action="UPGRADE" version="5.7.1-nw1" source="catalog-northwind" url="https://repo.northwind.example/plugins/git/5.7.1-nw1/git.hpi" sha256="9f2c…e1"
```

## System log line for downloads (FR-047)

Logger `jenkins.plugincatalog.MaintenanceWindow`, level `INFO`, once per download, before it starts:

```text
Downloading <plugin> <version> from <address>
```

`<address>` is the redacted address. Failure messages from the existing installer that involve a private site are sanitised before they are logged or shown.
