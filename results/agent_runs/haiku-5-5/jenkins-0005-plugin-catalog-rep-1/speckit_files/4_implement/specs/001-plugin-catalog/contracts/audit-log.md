# Contract: Audit log

**Feature**: [../spec.md](../spec.md) | **Requirements**: FR-038, FR-039, FR-040, SC-006

## Destinations

1. **Dedicated audit file**: `$JENKINS_HOME/logs/plugin-catalog-audit.log`, rotated with the controller's log rotation.
2. **System log**: the same record at INFO through the `jenkins.plugins.catalog` logger. Downloads (FR-039) are written only to the system log, at INFO.

## Line format

One record per line, tab-separated, fields in this order:

```text
<ISO-8601 UTC timestamp>	<actor>	<event>	<objectType>	<objectId>	<detail>
```

Example:

```text
2026-12-24T22:00:02Z	system	window.started	MaintenanceWindow	window-2026-12-24T22:00	actions=3
2026-12-24T22:00:41Z	system	action.install.result	QueueAction	17	plugin=pipeline-graph-view version=3.4.1 result=INSTALLED sha256=9f2c...e1 site=northwind-plugins
```

- `actor`: a user id, or `system` for scheduled and window-run events.
- Tabs and line breaks in `detail` are replaced with spaces before writing.
- `detail` never contains a token, a password, or the query parameter that carries a token. URLs are written with their credential parameters removed.

## Events (FR-038)

| Event | Object | Written when |
|---|---|---|
| `catalog.enabled` / `catalog.disabled` | CatalogSettings | Toggled in security settings |
| `entry.added` / `entry.edited` / `entry.removed` | CatalogEntry | Entry changed |
| `request.filed` / `request.edited` / `request.approved` / `request.rejected` | CatalogRequest | Request changed |
| `request.approval_cleared` | CatalogRequest | An artifact change cleared approvals (FR-018) |
| `site.added` / `site.edited` / `site.deleted` / `site.reordered` | UpdateSite | Site changed |
| `site.certificate_replaced` | UpdateSite | Signing certificate changed (spec edge case) |
| `site.signature_failed` | UpdateSite | Metadata rejected for signature (US3 scenario 3) |
| `action.queued` | QueueAction | Install/upgrade/rollback queued |
| `window.started` / `window.finished` | MaintenanceWindow | A window run starts or ends |
| `action.install.result` / `action.upgrade.result` / `action.rollback.result` | QueueAction | Result recorded: `INSTALLED`, `SKIPPED`, `FAILED`, or `CANCELLED` |
| `catalog.access_denied` | Catalog object | A refused catalog action (US1 scenario 5) |

Download events (FR-039) use `download.start` and `download.finish` at INFO in the system log, with `plugin`, `version`, and `source`.

## Export (FR-040)

Request approval history is exported from the request's `history`, `approvals` and `decision` (see [queue-json.md](./queue-json.md)). The audit file is not parsed for export; the export is built from stored request data, so it does not depend on log rotation.

## Retention

Audit log retention follows the controller's log rotation (spec Assumption). Completed queue and request records are kept for 400 days (FR-033) in their stores and are not affected by log rotation.
