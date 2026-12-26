# Contract: Case log and audit log

Each action writes one row to `legalhold_log` in the same transaction, and then a `CriticalActionPerformedEvent` with the operation `legal_hold.<action>`.

| Action | Details |
|---|---|
| `case.opened`, `case.changed`, `case.closed`, `case.deleted`, `case.handed_over` | Changed fields; old and new owner |
| `member.added`, `member.removed`, `member.joined` | `joined`: an instance admin added themselves |
| `scope.changed` | Groups and accounts added and removed |
| `custodian.added`, `custodian.removed`, `custodian.type_changed` | Hold type |
| `notice.sent`, `notice.failed`, `notice.reminded`, `notice.acknowledged` | Channel |
| `search.started`, `search.finished`, `search.cancelled`, `search.deleted` | Conditions, number of results, incomplete custodians |
| `item.opened`, `item.downloaded` | Reference, preserved copy or version; `preview: true` if only the preview was loaded |
| `item.refused` | Reference as requested, up to 4,000 bytes |
| `custodian.refused` | A member tried to add an account outside the scope |
| `item.tagged`, `item.untagged` | Tag |
| `export.created`, `export.finished`, `export.failed`, `export.downloaded`, `export.deleted`, `export.expired` | Number of items and gaps |
| `destination.added`, `destination.changed`, `destination.tested`, `destination.removed` | Name, type, address; never credentials |
| `delivery.started`, `delivery.failed`, `delivery.finished` | Attempt, HTTP status |
| `copies.released` | Number of copies no longer kept for this case |

Rules:

- If the log row cannot be written, the action fails. For downloads, the row is written before the first byte is sent.
- Values from users are stored as data and escaped on output. Audit messages contain no line breaks.
- Background work is logged with the system as actor and refers to the person who started it.
- Changes to instance settings and approved platforms belong to no case. They go to the audit log only, as `legal_hold.settings.changed`, `legal_hold.platform.approved` and `legal_hold.platform.withdrawn`.
