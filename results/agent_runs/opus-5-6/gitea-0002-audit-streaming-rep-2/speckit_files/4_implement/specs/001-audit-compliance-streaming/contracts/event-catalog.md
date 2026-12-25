# Contract: Event Catalog

The catalog is `models/audit/action.go`. It is published at `GET /api/v1/admin/audit/actions` and in the user documentation. All ~170 current action names stay as they are. This document lists what is added and the rules every entry follows.

## Entry

| Property | Meaning |
|----------|---------|
| Name | `family:object:verb`, never renamed or reused |
| Message | Template with placeholders |
| Recording mode | `transactional`, `before` or `after`. See [research R2](../research.md#r2-actions-that-cannot-be-undone) |
| Fields | Name and kind of each permitted metadata field |
| Compliance only | Not recorded when compliance mode is off |

A unit test checks that every entry has a mode, that every placeholder is a declared field and that names have not disappeared compared with a committed list.

## New actions (all compliance only)

| Action | Mode | Fields | Belongs to |
|--------|------|--------|------------|
| `user:authentication:success` | before | `method`, `auth_source` | User |
| `user:authentication:fail` | after | `method`, `reason` | User |
| `user:authentication:signout` | after | | User |
| `user:serviceaccount:update` | transactional | changes | User |
| `user:key:chef:regenerate` | transactional | | User |
| `organization:member:add` | transactional | `member` | Organization |
| `organization:settings:update` | transactional | changes | Organization |
| `repository:settings:update` | transactional | changes, `git_hook` (name of a changed Git hook, never its content) | Repository |
| `repository:mirror:push:update` | transactional | `mirror_id`, changes | Repository |
| `{organization,user}:package:add` | transactional | `package`, `version`, `package_type` | Owner |
| `{organization,user}:package:{link,unlink}` | transactional | `package`, `repository` | Owner |
| `{repository,organization,user,system}:runner:add` | transactional | `runner`, `runner_id` | Runner's owner |
| `system:audit:compliance:enable`, `:disable` | after | `unprotected_count`, `unprotected_from`, `unprotected_to` | System |
| `system:audit:key:change` | after | `old_key_id`, `new_key_id` | System |
| `system:audit:stream:update`, `:remove` | transactional | `stream_id`, changes | System |
| `organization:audit:stream:update`, `:remove` | transactional | `stream_id`, changes | Organization |
| `{system,organization}:audit:stream:{healthy,unhealthy}` | after | `stream_id`, `error` | System or organization |
| `{system,organization}:audit:stream:gap` | after | `stream_id`, `count`, `from`, `to`, `reason` | System or organization |
| `system:audit:policy:update` | transactional | changes, `effective_at` | System |
| `system:audit:hold:add` | transactional | `hold_id`, `reason`, criteria | System |
| `system:audit:hold:lift` | transactional | `hold_id`, `effective_at` | System |
| `system:audit:pending:cancel`, `:apply` | transactional | `change_id`, `kind` | System |
| `system:audit:purge` | transactional | `count`, `from`, `to`, `retention_days` | System |
| `system:audit:verify` | after | `result`, `from_seq`, `to_seq`, `checked`, `first_bad_seq` | System |
| `{system,organization}:audit:export` | before | `format`, `filters` | System or organization |

Hold events are always system events, even when they name an organization or user, so that neither can see them.

`user:authentication:fail` uses `reason` values `password`, `prohibited` and `source_inactive`. Failed attempts for names that match no account are not recorded.

## Changed entries in compliance mode

| Entries | Added |
|---------|-------|
| `*:status:*`, `*:visibility*`, `repository:collaborator:access`, `organization:team:permission`, `system:config:update` | Old and new value |
| `organization:team:update`, `repository:branch:protection:*`, `repository:tag:protection:*` | Every changed field |
| `*:webhook:*` | `webhook_id`, and changes other than the secret. Address reduced to its host |
| `*:mirror:*` | `mirror_id` where one exists. Address reduced to its host |
| `organization:team:member:*`, `repository:collaborator:*`, `organization:member:*` | User or team as target |
| `*:secret:*`, `*:variable:*`, `*:accesstoken:*` | Item as target. Never a value, length or excerpt |
| `repository:transfer:finish` | `organization` and `previous_organization` |

For `system:config:update`, values of settings are passed through redaction like any other field.
