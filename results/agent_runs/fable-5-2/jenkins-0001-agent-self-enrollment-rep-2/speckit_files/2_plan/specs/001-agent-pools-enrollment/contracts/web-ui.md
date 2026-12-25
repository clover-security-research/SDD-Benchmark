# Contract: Pages and page actions

Covers FR-001 to FR-009, FR-016 to FR-021, FR-037, FR-038, FR-047 to FR-049, FR-053 to FR-056.

*Read* = any user with read access. *Maintainer* = maintainer of that pool or administrator. *Admin* =
administrator. Every action is a `POST` protected by the standard forgery token; the access column is enforced
by the action itself, not by whether the control is shown.

## Entry points

| Where | Link |
|---|---|
| Dashboard side panel | Agent Pools |
| Nodes page header | Agent Pools |
| Manage Jenkins | Agent Pools |

## Pages

| URL | Access | Shows |
|---|---|---|
| `/agent-pools/` | Read | all pools: name, labels, online / ceiling; *New pool* for admins; empty state when there are none |
| `/agent-pools/new` | Admin | pool creation form |
| `/agent-pools/help` | Read | permitted labels, permitted hook destinations, migration from the Swarm plugin, the feature switch |
| `/agent-pools/<pool>/` | Read | **Overview**: labels, online and ceiling counts, 24-hour executor utilization, enrollment statistics |
| `/agent-pools/<pool>/agents` | Read | **Agents**: name, status, labels, executors, enrolled, token note, image, last build. Disconnect / Remove / Keep shown to maintainers only |
| `/agent-pools/<pool>/tokens/` | Maintainer | **Tokens**: note, prefix, creator, created, expires, uses, status, Revoke, *Remove agents enrolled with this token*; create form |
| `/agent-pools/<pool>/bootstrap` | Read | **Bootstrap**: cloud-init, Kubernetes DaemonSet, systemd unit, Windows service, each with Copy. Default token for maintainers; `<ENROLLMENT-TOKEN>` placeholder for others. Warnings for a missing or unencrypted controller address |
| `/agent-pools/<pool>/activity` | Read | **Activity**: redacted for readers, full for maintainers |
| `/agent-pools/<pool>/settings/` | Maintainer | **Settings**: operating settings editable; administrator-only settings editable by admins and read-only for other maintainers; Test hook; Delete pool for admins |

The tab bar shows Tokens and Settings only to maintainers. Opening their URLs without that access is refused.

## Actions

| Action | URL | Access | Result |
|---|---|---|---|
| Create pool | `/agent-pools/createPool` | Admin | pool with default token; opens the pool |
| Save settings | `/agent-pools/<pool>/settings/configSubmit` | Maintainer; any change to ceiling, maintainers, permitted labels or permitted hook destinations requires Admin, otherwise the whole save is refused | applies to later enrollments at once |
| Delete pool | `/agent-pools/<pool>/settings/doDelete` | Admin, after confirmation | members disconnected and removed; tokens unusable |
| Test hook | `/agent-pools/<pool>/settings/testHook` | Maintainer | status, headers, size-limited body of the saved hook |
| Create token | `/agent-pools/<pool>/tokens/create` | Maintainer | response page shows the value once; it is not retrievable afterwards |
| Revoke token | `/agent-pools/<pool>/tokens/<id>/revoke` | Maintainer | immediate; a revoked default is replaced |
| Remove agents enrolled with token | `/agent-pools/<pool>/tokens/<id>/removeAgents` | Maintainer | removes exactly the members whose last enrollment used that token |
| Disconnect agent | `/agent-pools/<pool>/agents/<agent>/disconnect` | Maintainer; `<agent>` must be a member of `<pool>` | agent disconnected |
| Remove agent | `/agent-pools/<pool>/agents/<agent>/remove` | Maintainer; member of `<pool>` | agent disconnected and removed |
| Keep / un-keep | `/agent-pools/<pool>/agents/<agent>/keep` | Maintainer; member of `<pool>` | toggles retention exemption |

## Display rules

- Everything supplied by a machine or a hook is rendered as plain text.
- The hook shared secret is never rendered; the form shows only whether one is set.
- Token values appear only on the create-token response and, for the current default token, inside snippets
  shown to maintainers.
- Validation errors name the offending value (for example the label outside the permitted labels).
- With the feature switched off, none of these URLs or links exist.
