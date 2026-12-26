# Contract: Audit Trail

FR-055, SC-010.

- **Files**: `$JENKINS_HOME/plugin-catalog/audit/audit-<yyyy-MM>.log`, UTF-8, one JSON object per line, append-only. Files older than 14 months are deleted.
- **Logger**: the same line is emitted at `INFO` on `jenkins.plugins.catalog.audit`, so a log recorder or external log shipping can pick it up.
- **Never contains**: tokens, passwords, addresses with user-info or query strings, response excerpts, justification text (the request number is the reference).

## Record

```json
{"time":"2027-01-09T08:15:40.120Z","actor":"sam","causedBy":null,"action":"request.approved","target":"request:17","details":{"pluginId":"pipeline-graph-view","version":"3.4","contentRevision":"1","approvals":"2"}}
```

| Field | Notes |
|---|---|
| `time` | ISO-8601 UTC, millisecond precision |
| `actor` | user id; `window` for scheduled runs |
| `causedBy` | for `window` actions: the user whose request, queued action or entry caused it |
| `action` | one of the values below |
| `target` | `plugin:<id>`, `site:<id>`, `request:<n>`, `queue:<id>` or `catalog` |
| `details` | flat map of strings |

## Actions

| Action | When |
|---|---|
| `catalog.enabled`, `catalog.disabled` | switch changed (first enable also records the number of imported entries) |
| `catalog.window.changed` | maintenance window set or cleared |
| `catalog.host.allowed`, `catalog.host.disallowed` | internal host list changed |
| `entry.added`, `entry.edited`, `entry.removed` | by an administrator, or `entry.added` / `entry.edited` as the effect of an approval |
| `request.filed`, `request.edited`, `request.approval`, `request.approvals-cleared`, `request.approved`, `request.rejected` | `request.approval` is one reviewer's approval; `request.approved` is the transition |
| `site.added`, `site.edited`, `site.change-proposed`, `site.change-confirmed`, `site.change-discarded`, `site.deleted`, `site.reordered`, `site.converted` | `site.edited` lists changed field names only; never the token |
| `queue.queued`, `queue.cancelled`, `queue.blocked` | |
| `window.started`, `window.finished` | `details.trigger` = `schedule` \| `apply-now` \| `rollback-now`; finish records counts per status and whether a restart was requested |
| `action.installed`, `action.rolled-back`, `action.failed`, `action.skipped` | one per queue entry result, with plugin, version, source, redacted address, SHA-256 and reason |
