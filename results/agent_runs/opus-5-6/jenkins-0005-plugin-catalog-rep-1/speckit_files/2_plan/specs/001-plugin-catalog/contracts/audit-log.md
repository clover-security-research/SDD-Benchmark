# Contract: Audit Records

One JSON object per line in `$JENKINS_HOME/plugin-catalog/audit/<yyyy-MM>.jsonl`, also sent at INFO to the logger `jenkins.plugins.catalog.audit`.

```json
{"time":"2027-03-20T02:00:14.120Z","user":null,"policy":"LATEST_PATCH","window":"6c1e…","event":"ACTION_INSTALLED","subject":"pipeline-graph-view","details":{"version":"3.4.1","source":"default","sha256":"…","request":42}}
```

- Exactly one of `user` and `policy` is set. `window` accompanies every action result.
- Control characters and U+2028/U+2029 are escaped, so user text cannot create or split a record.
- Values longer than 4,000 characters are shortened with a marker.
- Tokens, URL queries and response content are never included. A changed token is recorded as `"token":"changed"`.
- A record is written under the catalog lock right after the state it describes. If that fails, an error is logged and shown to administrators. A window does not start while the audit file cannot be written.

## Events

| Area | Events |
|---|---|
| Catalog | `CATALOG_ENABLED`, `CATALOG_DISABLED`, `ENTRY_ADDED`, `ENTRY_CHANGED`, `ENTRY_REMOVED` |
| Requests | `REQUEST_FILED`, `REQUEST_EDITED`, `APPROVALS_VOIDED`, `REQUEST_APPROVAL_ADDED`, `REQUEST_APPROVED`, `REQUEST_REJECTED` |
| Sites | `SITE_ADDED`, `SITE_CHANGED`, `SITE_CONFIRMED`, `SITE_DELETED`, `SITE_CONVERTED`, `SITES_REORDERED` |
| Settings | `WINDOW_CHANGED`, `ALLOWED_HOSTS_CHANGED` |
| Windows | `WINDOW_STARTED`, `WINDOW_FINISHED` |
| Actions | `ACTION_QUEUED`, `ACTION_CANCELLED`, `ACTION_INSTALLED`, `ACTION_UPGRADED`, `ACTION_ROLLED_BACK`, `ACTION_FAILED`, `ACTION_BLOCKED`, `ACTION_SKIPPED`, `ACTION_INTERRUPTED` |

Success events are written after the restart confirms the version. Dependencies are listed in `details` of the action that required them.
