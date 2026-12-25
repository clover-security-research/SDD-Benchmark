# Contract: Audit events and verification

## Events

All use scope `repository` ([1.29] also `organization`) and match the filter `actions:environment`. Actions are defined in `models/audit/action.go`.

| Action | Extra metadata |
|---|---|
| `actions:environment:create`, `:update`, `:delete` | `old` and `new` settings |
| `actions:environment:secret:add`, `:update`, `:remove` | `secret` (name) |
| `actions:environment:variable:add`, `:update`, `:remove` | `variable` (name) |
| `actions:environment:deployment:start` | |
| `actions:environment:deployment:hold` | `rules` still waiting |
| `actions:environment:deployment:approve`, `:reject` | `comment` |
| `actions:environment:deployment:approve_refused` | `reason` |
| `actions:environment:deployment:release` | `approvers`, `rules` and how each was met, `rules_version`, `origin_deployment_id` if reused |
| `actions:environment:deployment:refuse` | `reason` |
| `actions:environment:deployment:cancel`, `:expire` | `reason` |
| `actions:environment:deployment:complete` | `result`, `started`, `stopped` |
| `actions:environment:audit:prune` (scope `system`) | `through_seq`, `through_hash`, `count` |
| [1.29] `…:gate:request`, `:result`, `:refused` | `result` |
| [1.29] `…:deployment:break_glass` | `reason`, `bypassed_rules` |

**Always present**: `environment`, `environment_id`. **Deployment events also carry**: `deployment_id`, `commit`, `ref`, `workflow`, `run_id`, `run_number`, `attempt`, `job`.

**Rules**

- Secret values, variable values, gate secrets and callback tokens never appear.
- Metadata holds names as well as IDs, so entries stay readable after deletion.
- Messages are cut at 255 characters. They put environment, actor and short commit first, and the audit list shows the full metadata of these events in an expandable row, so approver, time and commit can be read there (SC-004).
- A refused gate callback that matches no deployment has scope `system` and does not record the submitted token.

## Recording guarantee

| Class | Guarantee |
|---|---|
| Settings, secrets, variables, start, hold, approve, reject, release, refuse, expire, prune | Same transaction as the change. If recording fails, nothing changes |
| Complete, cancel | The state change is stored first. The entry follows within seconds and is retried until stored, exactly once |
| Approve refused | Recorded after the refusal. A failure is logged and does not alter the refusal |

## Chain

For entry *n* of the family:

```text
prev(n) = hash(n-1), and an empty string for n = 1
hash(n) = hex(HMAC-SHA256(K, "entry" ‖ n ‖ prev(n) ‖ fields(n)))
mac(head) = hex(HMAC-SHA256(K, "head" ‖ n ‖ hash(n)))
K = HMAC-SHA256(SECRET_KEY, "gitea-audit-chain-v1")
```

`fields` is a JSON array, in fixed order, of every column of the event except `id` and the chain columns. The parts are length-prefixed.

## Verification

`gitea admin audit verify [--file <export.jsonl>]` exits 0 if intact and 1 otherwise. The admin audit page offers the same check of the live log.

| Finding | Detected by |
|---|---|
| Entry altered | Hash does not match its fields |
| Entry removed or inserted | Gap or duplicate in the sequence |
| Entries reordered | `prev` does not match the preceding hash |
| Newest entries removed | Head number or MAC does not match the last entry |
| Oldest entries removed outside retention | No prune entry confirms the number and hash before the first entry |
| Export differs from live log | Same number with a different hash, or missing without a covering prune entry |

The output names the last trustworthy entry (sequence number and time) and the first failure. Limits are listed in research R12.

## Export

Chained events gain one field. Other events are unchanged.

```json
"chain": {"seq": 1042, "prev": "…", "hash": "…"}
```

## Configuration

| Key | Default | Meaning |
|---|---|---|
| `[actions].ENVIRONMENTS_ENABLED` | `false` | Enables the feature |
| `[audit].ENVIRONMENT_RETENTION_DAYS` | `400` | 0 keeps forever. The longer of this and `RETENTION_DAYS` applies |

With `ENVIRONMENTS_ENABLED = true` and `RECORD_OUTPUT = disabled`, Gitea does not start:

```text
[actions].ENVIRONMENTS_ENABLED requires [audit].RECORD_OUTPUT = database
```

Both keys go into `custom/conf/app.example.ini`, with a companion change in the documentation repository.
