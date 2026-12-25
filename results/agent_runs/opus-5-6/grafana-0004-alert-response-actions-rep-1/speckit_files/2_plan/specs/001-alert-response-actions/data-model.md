# Data Model: Alert Response Actions

Phase 1 output for [plan.md](./plan.md). Reasons for the design are in [research.md](./research.md).

## Conventions

- Migrations go in `pkg/services/sqlstore/migrations/ualert/response_actions_mig.go`, called at the end of `migrations.go`. They must work on SQLite, MySQL and PostgreSQL.
- Every table has `org_id` except `alert_action_rate`, and every query filters by it.
- Times are UTC. Episode times are evaluation ticks, not wall-clock times.
- UIDs are up to 40 characters. Hash columns hold 64 hexadecimal characters.
- JSON is stored in text columns.

## Relationships

```text
alert_rule.response_actions ──(action UID)──> alert_action
alert_action_episode 1 ──< alert_action_run >── 1 alert_action
alert_action_run 1 ──< alert_action_run_approval
alert_response_event ──(rule, instance, episode start)── alert_action_episode   (optional)
alert_response_message ──(rule, instance)── alert_response_event                (optional)
alert_action_org_settings: one row per organization
```

Runs copy the action name, type and rule title, so history stays readable after either is deleted. There are no database foreign keys, matching the other alerting tables.

---

## Action: `alert_action`

| Column | Type | Notes |
|---|---|---|
| `id` | bigint | Primary key |
| `org_id`, `uid` | | Unique together |
| `name` | varchar(190) | Unique per organization |
| `description` | text | |
| `type` | varchar(40) | `http`, `grafana_silence`, `grafana_annotation`, `grafana_pause_rule`, `grafana_api` |
| `inputs` | text (JSON) | List of input definitions |
| `settings` | mediumtext (JSON) | Settings for the type. Never contains secure values |
| `secure_settings` | text (JSON) | Header name to ciphertext |
| `secret_version` | bigint | Increases when a secure value or the destination changes |
| `approval_required` | bool | |
| `approval_quorum` | smallint | 1 to 3; 0 when approval is not required |
| `approval_receiver` | varchar(255), null | Contact point for approval requests |
| `version` | bigint | Optimistic locking |
| `ref_version` | bigint | Updated when a rule attaches the action (delete guard) |
| `created_at`, `created_by`, `updated_at`, `updated_by` | | User UIDs |

Provenance uses the existing provenance store, with resource type `responseAction`.

**Input definition**: `name` (`[A-Za-z_][A-Za-z0-9_]*`, unique), `type` (`string`, `number`, `boolean`), `default`, `required`, `description`.

**Settings by type**

| Type | Fields |
|---|---|
| `http` | `method`, `url`, `headers[]` (`name`, `value`, `secure`), `body`, `contentType`, `acceptedStatusCodes` (for example `200-299,409`), `timeoutSeconds`, `allowedHosts[]`, `tls` (`caCertificate`, `clientCertificate`, `insecureSkipVerify`; the client key is a secure setting) |
| `grafana_silence` | `duration` (up to 7 days), `comment` |
| `grafana_annotation` | `text`, `tags[]` |
| `grafana_pause_rule` | none |
| `grafana_api` | `method`, `path`, `body` |

**Validation**
- Method is `GET`, `POST`, `PUT`, `PATCH` or `DELETE`. Timeout is 1 to 60 seconds, default 10.
- URL is `http` or `https`, with no user information. Templates parse and have consistent escaping positions (research R11).
- If the host contains a template, `allowedHosts` must not be empty. A pattern is an exact host, or `*.` followed by at least two labels. `*`, `*.com` and similar are refused.
- Changing scheme, host, port or `allowedHosts` requires every secure value to be sent again.
- Creating, changing or testing `grafana_api` requires the org admin role.
- With approval required, quorum is 1 to 3 and `approval_receiver`, if set, exists.
- A **protected change** needs `alert.actions:approve` as well as `alert.actions:write`, when the *stored* action requires approval. It is any change to type, settings, secure settings, input definitions or approval contact point, removing the approval requirement, or lowering the quorum. Name and description are not protected.
- Deletion fails while any rule in the organization references the action.

## Attachment: `response_actions` on `alert_rule` and `alert_rule_version`

Nullable mediumtext holding a JSON list.

| Field | Notes |
|---|---|
| `actionUid` | Must exist in the same organization. At most once per rule |
| `mode` | `automatic` or `manual` |
| `runOnResolve` | Default `false` |
| `inputs` | Input name to value |
| `attachedAt` | Set by the server. Not accepted from clients and not returned |

**Validation**: at most 10 per rule; alerting rules only; every required input without a default has a value; no unknown inputs; types match. `NULL` and `[]` both mean none.

`attachedAt` is kept while `actionUid`, `mode` and `runOnResolve` are unchanged, and reset otherwise.

**On-resolve in Manual mode**: the on-resolve run starts automatically. Only the firing run waits for a person.

**When an action changes** so that an attachment is no longer valid (for example, a new required input), the action is still saved. The response lists affected rules the person can read. Those runs fail with `attachment_invalid` until the attachment is fixed.

## Firing episode: `alert_action_episode`

One row per instance of a rule that has attachments, describing its current or most recent episode.

| Column | Type | Notes |
|---|---|---|
| `id` | bigint | Primary key |
| `org_id`, `rule_uid`, `instance_key` | | Unique together |
| `episode_uid` | varchar(40) | Changes with every episode. Indexed |
| `labels` | text (JSON) | Labels at the start |
| `started_at` | datetime | Tick at which the first replica saw it firing |
| `ended_at` | datetime, null | Null while open |
| `resolve_suppressed` | bool | Set by an edit or pause; prevents on-resolve runs |
| `updated_at` | datetime | |

Index: `(org_id, rule_uid, ended_at)`.

```text
            firing seen                        Normal seen by a replica that joined
(no row) ───────────────> open ─────────────────────────────────────────────> closed
                           ▲ │ edit/pause: resolve_suppressed = true             │
                           └─┘ firing again: cleared                             │
                           ▲                                                     │
                           └───────── firing seen with firedAt > ended_at ───────┘
                                      (new episode_uid)
```

## Run: `alert_action_run`

| Column | Type | Notes |
|---|---|---|
| `id` | bigint | Primary key |
| `org_id`, `uid` | | Unique together. `uid` is the run identifier sent to targets |
| `dedupe_key` | char(64) | Unique |
| `action_uid`, `action_name`, `action_type`, `action_version` | | Copied at creation |
| `secret_version` | bigint | Compared at execution |
| `rule_uid`, `rule_title`, `folder_uid` | null for sample tests | `folder_uid` is refreshed when the rule is deleted |
| `instance_key`, `labels`, `episode_uid` | null for sample tests | |
| `trigger_type` | varchar(20) | `automatic`, `manual`, `link`, `test`. Not named `trigger`, which is reserved in MySQL |
| `phase` | varchar(20) | `firing` or `resolved` |
| `requester_type`, `requester_uid`, `requester_name` | | `rule` for automatic runs, otherwise the user |
| `state` | varchar(20) | See below |
| `quorum` | smallint | Copied at creation; 0 when no approval is needed |
| `request` | mediumtext (JSON) | Masked: method, URL, headers, body |
| `request_sealed` | mediumblob, null | Encrypted exact request. Erased when the run ends |
| `warnings` | text (JSON) | For example, labels that rendered as empty |
| `response_status`, `response_headers`, `response_body` | null | Masked; body up to 4 KiB |
| `response_truncated` | bool | |
| `error_code`, `error` | null | Codes below |
| `attempts` | smallint | |
| `owner`, `lease_until` | null | Set while running |
| `approval_notified_at` | datetime, null | |
| `created_at`, `updated_at`, `expires_at`, `started_at`, `finished_at`, `duration_ms` | | `expires_at` is 2 hours after creation when approval is needed |

Indexes: `(state, updated_at)` for the poller; `(org_id, rule_uid, created_at)`; `(org_id, action_uid, created_at)`; `(org_id, created_at)`; `(episode_uid)`.

**`dedupe_key`**

| Trigger | Hash of |
|---|---|
| Automatic | org, rule, instance, episode, action, phase |
| Manual, link | org, user, confirmation ID (generated once per confirmation dialog) |
| Test | org, user, confirmation ID |

**States**

```text
                      quorum reached              claimed
  pending_approval ──────────────────> approved ──────────> running ──> succeeded
     │        │                          │                     │
     │        └── 2 h ──> expired        │                     └──────> failed
     └── any rejection ─> rejected       └── refused by a check ──────> failed
```

Runs that need no approval start in `approved`. `succeeded`, `failed`, `rejected` and `expired` are final. Every change is a conditional update on the current state.

**Checks when claiming, before sending**: feature enabled; action exists and `secret_version` matches; rule exists (unless a sample test); the organization's run cap has room. A failed check ends the run as `failed`.

**Error codes**: `rate_limited`, `outcome_unknown`, `connection_failed`, `timeout`, `unexpected_status`, `destination_blocked`, `host_not_allowed`, `render_failed`, `secret_changed`, `action_deleted`, `rule_deleted`, `feature_disabled`, `permission_denied`, `attachment_invalid`.

## Approval: `alert_action_run_approval`

| Column | Notes |
|---|---|
| `id` | Primary key |
| `org_id` | |
| `run_id`, `user_uid` | Unique together |
| `user_name` | Copied for history |
| `decision` | `approved` or `rejected` |
| `source` | `ui` or `notification` |
| `created_at` | |

## Acknowledgements and link silences: `alert_response_event`

| Column | Notes |
|---|---|
| `id`, `org_id`, `uid` | |
| `operation_key` | char(64), unique. See below |
| `kind` | `acknowledge` or `silence` |
| `rule_uid`, `rule_title`, `folder_uid`, `instance_key`, `labels` | |
| `episode_started_at` | From the link; identifies the episode on the timeline |
| `scope`, `matchers`, `duration_seconds`, `comment` | Silences only |
| `silence_id`, `silence_ends_at` | Null until created |
| `claimed_at` | Lets an interrupted confirmation be taken over |
| `user_uid`, `user_name` | When logged in: verified |
| `provided_name` | When not logged in: optional, unverified, up to 80 characters |
| `via_link` | bool |
| `created_at`, `updated_at` | |

`operation_key` hashes org, rule, instance and kind, plus the episode start for acknowledgements, or scope, sorted matchers, duration and comment for silences. Expiry and issue day are excluded, so the same button in two notifications is one operation.

When an expired silence is confirmed again, the row is reused for the new silence. The earlier use remains in the audit log.

Index: `(org_id, rule_uid, instance_key, created_at)`.

**Matching the episode**: replicas may report slightly different start times. For an acknowledgement, use the episode row's `started_at` when the link's `start` falls within that episode, so that it is recorded once per episode. Use the link's `start` if there is no row.

## Slack message reference: `alert_response_message`

| Column | Notes |
|---|---|
| `id`, `org_id`, `rule_uid`, `instance_key`, `episode_started_at` | |
| `integration_uid`, `channel`, `message_ts` | |
| `message_key` | char(64), unique |
| `created_at` | |

`message_key` hashes org, integration, channel, message and instance. A hash keeps the unique index within MySQL's size limit. Index: `(org_id, rule_uid, instance_key)`.

## Organization settings: `alert_action_org_settings`

| Column | Notes |
|---|---|
| `org_id` | Primary key |
| `links_enabled` | Default `true` |
| `link_key` | Encrypted random 32 bytes, created on first use |
| `identity_permissions` | JSON list of `{action, scope}` granted by an org admin |
| `version`, `updated_at`, `updated_by` | |

Two replicas creating `link_key` at once are resolved by the primary key: the loser reads the winner's key. Replicas may cache the key for one minute when building annotations. At confirmation, `links_enabled` and the key are always read from the database, so turning links off is immediate.

## Rate limits: `alert_action_rate`

| Column | Notes |
|---|---|
| `bucket`, `window_start` | Primary key. Buckets: `runs:<org>`, `links:<org>`, `links-src:<hash>` |
| `hits` | |

Link buckets are written only for authentic links, so anonymous callers cannot create rows.

---

## Who can see what

| Data | Requirement |
|---|---|
| Action | `alert.actions:read`. Secure values are never returned |
| Attachment | Read access to the rule |
| Run | Read access to the live rule's folder, or to `folder_uid` if the rule was deleted |
| Test run | `alert.actions:write`, plus read access to the rule if a real instance was used |
| Response body of a `grafana_api` run | Org admin |
| Acknowledgement or link silence | Read access to the rule |

## Retention

`run_retention` (default 30 days) applies to runs with their approvals, response events, message references and closed episodes. A run is kept while its episode is open. Rate windows are deleted after one hour.

Deleting an organization deletes its rows in all of these tables.
