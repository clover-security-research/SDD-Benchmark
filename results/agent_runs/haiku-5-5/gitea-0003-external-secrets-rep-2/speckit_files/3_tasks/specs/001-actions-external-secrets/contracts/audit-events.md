# Contract: Audit events

**Scope**: FR-037, FR-039, SC-008, SC-009. Events are registered with `define(id, message)` in `models/audit/action.go` and recorded through `services/audit`. Action IDs use the existing `family:subject:verb` style (for example `user:key:ssh:add`).

## Management events (FR-039)

Recorded for every change, with the actor, the change and the time. The scope is the organization.

| Action ID | Message template | Metadata keys |
|---|---|---|
| `org:actions:secretbackend:create` | Created secret backend {scope} of type {backend_type}. | `backend_type`, `auth_method` |
| `org:actions:secretbackend:update` | Changed secret backend {scope}: {changed_fields}. | `changed_fields` (names only) |
| `org:actions:secretbackend:delete` | Deleted secret backend {scope}. | none |
| `org:actions:secretbackend:policy` | Changed usage policy of secret backend {scope} to {usage_policy}. | `usage_policy`, `repository_count`, `environment_count` |
| `org:actions:secretbackend:paths` | Changed path rules of secret backend {scope}. | `path_rule_count` |
| `org:actions:secretbackend:passthrough` | Changed passthrough of secret backend {scope} to {passthrough_enabled}. | `passthrough_enabled` |

Credential material is never included in metadata (FR-039). `changed_fields` lists field names such as `credentials`, not their content.

## Resolution events (FR-037)

Recorded for each distinct reference of a job. The scope is the organization, and the acting repository, environment and run are metadata.

| Action ID | Message template | Metadata keys |
|---|---|---|
| `org:actions:secretbackend:resolve:served` | Served {key} at {path} from secret backend {connection} for {repository}. | `connection`, `path`, `key`, `repository`, `environment`, `run_id`, `source` (`backend` or `passthrough`) |
| `org:actions:secretbackend:resolve:cached` | Served {key} at {path} from cache for secret backend {connection} to {repository}. | same keys, `source` = `cache` |
| `org:actions:secretbackend:resolve:refused` | Refused {key} at {path} from secret backend {connection} for {repository}. | same keys, plus `reason` |
| `org:actions:secretbackend:resolve:failed` | Failed to resolve {key} at {path} from secret backend {connection} for {repository}. | same keys, plus `reason` |

Rules:
- Metadata never contains a value (FR-037, SC-008). Tests assert the value does not appear in any audit row.
- `reason` uses the short messages from contracts/workflow-and-config.md.
- Refused resolutions are recorded before any backend call is made (FR-011), so the audit trail covers attempts that never reached the backend.

## Verification

- Every management action has a test that reads the audit row and checks actor, action ID and absence of credential material (SC-009).
- A resolution test runs one job with served, cached and refused references and checks four audit rows with no value (SC-008).
