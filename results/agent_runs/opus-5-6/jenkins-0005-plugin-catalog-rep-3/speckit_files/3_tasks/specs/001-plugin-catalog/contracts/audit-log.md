# Contract: Audit Log

Written to `logs/plugin-catalog-audit.log` in the Jenkins home and to logger `jenkins.plugincatalog.audit` at `INFO`.
UTF-8, one JSON object per line, append-only. Control characters, line separators and bidirectional controls are escaped.

```json
{"time":"2026-12-26T09:15:02.113Z","event":"request.approved","actor":"tomasz","result":"ok","request":17,"plugin":"pipeline-graph-view","version":"3.4","source":"ADMIN_SITE:default","contentDigest":"ab12…","count":1}
```

`time`, `event`, `actor` and `result` (`ok`, `refused`, `failed`) are always present. `actor` is `SYSTEM` for automatic
actions, which also carry `entry` and either `request` or `onBehalfOf`.

| Event | Extra fields |
|---|---|
| `catalog.enabled`, `catalog.disabled` | |
| `settings.schedule`, `settings.allowedHosts` | `old`, `new` |
| `entry.added`, `entry.edited`, `entry.removed` | `plugin`, `old`, `new` |
| `request.filed`, `request.edited`, `request.superseded` | `request`, `old`, `new` |
| `request.retrieved` | `request`, `sha256`, `size` |
| `request.approved`, `request.rejected` | `request`, `contentDigest`, `reason` when refused |
| `site.added`, `site.edited`, `site.confirmed`, `site.deleted`, `site.reordered`, `site.converted` | `site`, `name`, names of changed fields |
| `action.queued`, `action.cancelled` | `action`, `plugin`, `version`, `request` |
| `window.started`, `window.finished` | `window`, `trigger`, `changed`, `restart` |
| `plugin.installed`, `plugin.upgraded`, `plugin.rolledBack` | `action`, `plugin`, `from`, `version`, `source`, `address`, `sha256`, `reason` |

A changed token is recorded as the field name `token` only. Addresses are redacted as in [queue-api.md](./queue-api.md).
Field names are stable; new fields and events may be added.
