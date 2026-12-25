# Contract: Privileged-Action Inventory

`models/audit/inventory.go` is authoritative; this document defines its shape and required coverage. Existing action names never change.

## Entry

| Attribute | Meaning |
|---|---|
| Action | Existing or new action name |
| Mode | `atomic`: refused if it cannot be recorded. `deferred`: spooled if it cannot be recorded |
| Target | Target type, and the metadata key that supplies its name |
| Fields | Permitted context fields. A field marked *Δ* is recorded with old and new values; *changed* means only the fact of change |

Rules:

- Each entry has a case in the inventory integration test. A test fails if an entry lacks a case, or if a defined action is neither in the inventory nor on the explicit list of non-privileged actions.
- A field not listed is dropped and logged.
- Issue, pull request, project, wiki page and workflow-dispatch events continue to be recorded, but are not privileged. They are linked, redacted and streamed like all others, and are `deferred`.

## Required coverage

`*` stands for the `user`, `organization`, `repository` and `system` variants that exist. **New** marks actions not recorded today.

### Authentication and accounts

| Actions | Mode | Fields |
|---|---|---|
| **New** `user:authentication:success` | atomic | method, auth source |
| **New** `user:authentication:fail` | deferred | method, reason category. Account only if it exists; never the submitted name |
| `user:authentication:fail:twofactor` | deferred | method |
| `user:impersonation:start`, `:exit` | atomic, deferred | – |
| `user:create`, `:delete` | atomic | type, auth source |
| `user:status:*`, `user:type:update`, `user:visibility:update`, `user:name:update`, `user:authentication:source:update` | atomic | Δ |
| **New** `user:serviceaccount:update` | atomic | Δ |
| **New** `user:permissions:update` (Git hooks, local import, organization creation) | atomic | Δ |
| `user:password` | atomic | *changed* |
| `user:password:resetrequest` | deferred | – |
| `user:email:*` | atomic | email, Δ activation |
| `user:twofactor:*`, `user:webauth:*`, `user:externallogin:*` | atomic | key name, provider |
| `user:accesstoken:*` | atomic | token ID and name, Δ scope |
| `user:key:*` | atomic | key ID, fingerprint |
| `*:oauth2application:*` | atomic | application ID and name, Δ redirect hosts, granted scope |

### Repositories

| Actions | Mode | Fields |
|---|---|---|
| `repository:create`, `:fork:create`, `:delete` | atomic | visibility, base repository |
| `repository:visibility:update`, `:name:update`, `:archive`, `:unarchive`, `:signingverification`, `:branch:default` | atomic | Δ |
| `repository:transfer:start`, `:finish` | atomic | Δ owner. `finish` sets both organizations |
| `repository:transfer:cancel` | atomic | recipient |
| `repository:collaborator:*` | atomic | user or team, Δ access mode |
| `repository:branch:protection:*`, `repository:tag:protection:*` | atomic | rule, Δ settings |
| `repository:deploykey:*` | atomic | key ID and name, read-only flag |
| `repository:mirror:*`, `:fork:convert` | atomic | Δ address without credentials |
| `*:webhook:*` | atomic | webhook ID, Δ scheme and host, Δ events, Δ active; secret and headers *changed* |
| **New** `repository:githook:update` | deferred | hook name, *changed* |
| **New** `repository:unit:update` (which features are enabled and public access) | atomic | unit, Δ |
| `repository:wiki:delete`, `:release:remove`, `:tag:remove` | deferred | name |

### Organizations

| Actions | Mode | Fields |
|---|---|---|
| `organization:create`, `:delete`, `:name:update`, `:visibility`, `:teamaccess:update` | atomic | Δ |
| `organization:member:remove`, `organization:team:member:*` | atomic | member as target, team |
| `organization:team:add`, `:update`, `:remove`, `:permission` | atomic | team, Δ permission, Δ units, Δ all-repositories flag |

### Packages

| Actions | Mode | Fields |
|---|---|---|
| `*:package:remove` | atomic | package, version, type |
| **New** `*:package:visibility`, if a package's access can be changed separately | atomic | Δ |
| **New** `*:package:cleanuprule:*` | atomic | rule, Δ |

Deletions by the cleanup task are recorded with the system as actor.

### Actions

| Actions | Mode | Fields |
|---|---|---|
| `*:secret:*`, `*:variable:*` | atomic | name; value *changed* only |
| `*:runner:token`, `:update`, `:remove` | atomic | runner ID and name, Δ disabled |
| **New** `*:runner:register` | atomic | runner ID and name |
| **New** `*:actions:settings:update` (token permissions, collaborative owners, scoped workflows) | atomic | Δ |
| `actions:workflow:enable`, `:disable` | atomic | workflow, source repository of a scoped workflow |

### Administration and audit

| Actions | Mode | Fields |
|---|---|---|
| `system:startup`, `:shutdown` | deferred | version |
| `system:config:update` | atomic | key, Δ (value only if the setting is known not to be sensitive) |
| `system:authenticationsource:*` | atomic | source ID, name and type; names of changed settings only |
| **New** `audit:compliance:state` | atomic | enabled, previous state, highest unlinked ID |
| **New** `audit:export` | atomic | scope, filters |
| **New** `audit:destination:add`, `:update`, `:pause`, `:resume`, `:remove` | atomic | destination ID, name, type, Δ scheme and host, credential *changed* |
| **New** `audit:destination:health` | deferred | destination ID, Δ health, error category |
| **New** `audit:destination:undelivered` | atomic | destination ID, sequence range |
| **New** `audit:retention:update`, `:cancel` | atomic | Δ days, effective time, reason |
| **New** `audit:retention:purge` | atomic | time range, count, policy, range digest |
| **New** `audit:hold:add`, `:lift`, `:cancel` | atomic | hold ID, criteria, reason, effective time |
| **New** `audit:sensitivefield:add`, `:remove` | atomic | name, recorded as `field_name` |
| **New** `audit:integrity:verify` | deferred | range, result, first affected position |
| **New** `audit:integrity:acknowledge` | atomic | missing range, reason, changed key and fingerprint of the previous one |
| **New** `audit:gap` | deferred | count, time range, cause |

Events about one organization's destinations belong to that organization. An organization hold's event is visible to its owners without the reason, which `Present` removes for them.
