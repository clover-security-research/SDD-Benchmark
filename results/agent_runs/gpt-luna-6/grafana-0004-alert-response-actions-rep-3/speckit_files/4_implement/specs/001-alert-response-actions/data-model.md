# Data Model: Alert Response Actions

All records are organization-scoped and stored in the shared SQL database unless otherwise noted. UIDs are opaque, stable identifiers. Every read/write is scoped to the request organization and authorized against the associated rule or organization permission.

## Action

Reusable organization-owned operation.

| Field | Type | Rules |
| --- | --- | --- |
| uid | string | Required, unique within organization; immutable |
| org_id | int64 | Required tenant boundary |
| name | string | Required, non-empty, unique within organization |
| description | string | Optional |
| type | enum | `http` or a registered Grafana operation type |
| revision | int64 | Monotonically increases on edits |
| input_schema | array of ActionInput | Unique input names; types are string, number, boolean, or JSON; required inputs cannot omit values |
| settings | object | Type-specific settings; HTTP timeout 1–60s (default 10s), accepted status defaults to 2xx |
| protected_headers | array | Header name, GSM secret reference, configured marker; plaintext is never part of API response |
| approval_required | bool | Defaults false |
| approval_quorum | integer | 1–3 when approval is required; ignored/absent otherwise |
| created_by / updated_by | user UID | Audit identities only |
| created_at / updated_at | timestamp | UTC |

Deleting an action is rejected while any rule attachment references it. Updates create a new revision; active/past runs retain the revision snapshot used at request time. Provisioned actions carry provenance and follow existing provisioning edit protections.

### HTTP settings

Method, templated URL, ordinary headers, protected-header references, optional body template, accepted status ranges/codes, redirect policy, and timeout. URL and headers are rendered from the selected alert and validated inputs. Only `http`/`https` are valid schemes; user-info and unsafe destination addresses are rejected. A redirect is bounded, revalidated, and cannot forward protected credentials to a different origin. Response capture is limited to 4 KiB.

### Grafana operation settings

Closed discriminated union for supported operations such as create silence, add annotation, and pause rule. Each variant has a fixed target resource type and operation-specific validated parameters. No command, script, arbitrary URL, arbitrary API path, or dynamic operation name is accepted.

## Action input

Nested schema item: `name`, display label, scalar/JSON type, required flag, optional default, and description. Names are unique per action and must match the template input identifier grammar. At run time, explicit attachment/run values override defaults; unknown names, missing required values, and type mismatches are rejected before a run is accepted.

## Rule attachment

Connects one action to one Grafana-managed alert rule.

| Field | Type | Rules |
| --- | --- | --- |
| uid | string | Stable attachment identifier |
| org_id | int64 | Must equal action and rule organization |
| rule_uid | string | Must resolve to a Grafana-managed rule |
| action_uid | string | Must resolve to an action in the same organization |
| action_revision | int64 | Revision used for new runs; refreshed when rule attachment is explicitly saved after action edits |
| mode | enum | `automatic` or `manual` |
| run_on_resolve | bool | Defaults false for every action type |
| input_values | object | Typed values; valid against current ActionInput schema |
| provenance | enum/metadata | UI/API/provisioning source and managed status |
| created_by / updated_by | user UID | Audit fields |

Rule save validates the action reference and inputs. Data-source-managed rules are rejected. Deleting a rule removes its attachments and invalidates related response capabilities; deleting an action requires detach first.

## Alert instance and firing episode reference

This feature references existing ngalert state rather than duplicating its labels/annotations as a source of truth. A captured execution context contains `org_id`, `rule_uid`, alert fingerprint, episode `StartsAt`, trigger (`firing` or `resolved`), labels, annotations, values, rule title/identity, and Grafana base URL. The episode key is `(org_id, rule_uid, fingerprint, StartsAt)`. It separates a later refiring of the same label set from the previous episode. Rendering failures are recorded as run failures before any network call.

## Action run

Durable request, queue item, audit record, and outcome. A run captures an immutable non-secret action revision/input/context snapshot, with sensitive values represented by redaction markers.

| Field | Type | Rules |
| --- | --- | --- |
| uid | string | Stable run identifier; also used as outbound idempotency key |
| org_id | int64 | Tenant boundary |
| action_uid / action_revision | string/int64 | Action revision selected at trigger time |
| attachment_uid | string | Present for rule-triggered runs |
| rule_uid / alert_fingerprint / episode_starts_at | string/timestamp | Rule/alert reference when applicable |
| trigger | enum | `manual`, `automatic_firing`, `automatic_resolution`, or `test` |
| requester_uid | user UID or null | Null for automatic trigger; test/user requests identify caller |
| state | enum | `pending_approval`, `queued`, `running`, `succeeded`, `failed`, `rejected`, `expired`, or `rate_limited` |
| requested_at / started_at / completed_at | timestamp | UTC; required as applicable |
| approval_deadline | timestamp | Exactly request time + 2 hours while approval is pending |
| action_snapshot / input_snapshot | JSON | Immutable and scrubbed; protected headers contain placeholders/references, never plaintext |
| request_summary | JSON | Rendered method, initial/final destination URL, headers, and body with secret values redacted |
| response_status / response_headers | int/map | Optional; sensitive response headers redacted |
| response_body_prefix | bytes/string | Maximum 4096 bytes |
| duration_ms | int64 | Non-negative when completed |
| attempt_count | int | Initial attempt plus no more than two automatic HTTP retries |
| error | string | Sanitized diagnostic; no credentials or secret values |
| lease_owner / lease_expires_at | optional | Worker coordination fields; never exposed publicly |

Automatic firing/resolution runs have a unique database key `(org_id, attachment_uid, rule_uid, alert_fingerprint, episode_starts_at, trigger)`. Manual requests are distinct. Run lists are indexed by organization/time, rule/time, and alert/episode. A run is visible to users with read access to its rule; organization history returns only runs for rules the caller can read.

### Run state transitions

```text
pending_approval -> queued -> running -> succeeded | failed
pending_approval -> rejected | expired
queued -> running -> failed | succeeded
queued -> rate_limited
```

Approval completion atomically changes `pending_approval` to `queued`; a competing expiry/rejection prevents that transition. Execution only starts from `queued` after an atomic lease/claim. A test run has no rule attachment and does not execute Grafana-managed changes unless the caller explicitly invokes test behavior supported by that operation.

## Approval

One user's decision on one run: `run_uid`, `approver_uid`, decision (`approve`/`reject`), timestamp, optional comment. Unique key `(run_uid, approver_uid)` makes repeated approval idempotent and prevents duplicate quorum credit. The requester is ineligible. Approval authorization is checked on every write. An eligible rejection immediately transitions the run to `rejected`; distinct eligible approvals reaching the action quorum transition it to `queued` only before the deadline.

## Response link capability

An immutable server-side record paired with an opaque signed token: nonce hash, org, rule UID, alert fingerprint/episode, operation, canonical scope, duration, matchers, comment, created time, consumed time, and invalidation reason. Claims cannot be supplied or broadened by the confirm request. Nonce hash is unique and consumed atomically once. Rule removal and org response-link disablement invalidate outstanding capabilities. GET displays details without consuming or applying; confirmed POST validates current rule/alert existence, feature/org enablement, and signed claims before the operation.

## Acknowledgement

Timeline record containing org, rule UID, alert fingerprint/episode, responder display/audit identity, source (`response_link` or signed-in UI), comment, and UTC timestamp. Anonymous response-link actions record the responder-provided display label as unverified, distinct from authenticated user identity. The acknowledgement is applied to the referenced alert instance and shown in its timeline.

## Organization response settings

One row per organization: response links enabled flag, maximum accepted executions per minute (default 60), run-history retention days (default 30), and audit update identity/time. The shared-store rate limiter accounts for admissions across all Grafana nodes. Cleanup removes expired run/approval detail according to retention; action definitions and current settings are retained.

