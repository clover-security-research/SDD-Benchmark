# Contract: Pages, form actions and read API

R = Overall/Read, M = maintainer of the pool, A = Administer. Every row is enforced on the server.

## Pages

| URL | Needs |
|---|---|
| `/agent-pools/` (also `/manage/agent-pools/`) | R |
| `/agent-pools/new` | A |
| `/agent-pools/<pool>/` (Overview), `agents`, `bootstrap`, `activity` | R; content filtered as below |
| `/agent-pools/<pool>/tokens`, `settings` | M |

Settings shows administrator-only fields read-only to maintainers.

## Form actions

All are `POST` with a crumb. Names below are relative to `/agent-pools/<pool>/`.

| Action | Needs | Notes |
|---|---|---|
| `/agent-pools/create` | A | |
| `delete` | A | The page shows the number of agents affected; the submission repeats the pool name |
| `configSubmit` | M | FR-004 fields. 403 if any FR-003 field is present |
| `limitsSubmit` | A | Ceiling, allowed labels, maintainers. Warns about labels carried by nodes outside the pool. Optional: `labels` to change the pool labels in the same step, and when maintainers are removed `revokeRemovedMaintainerTokens` and `rotateDefaultToken` |
| `testHook` | M | Tests the saved hook; returns status, latency, headers and first 2 KB to the caller only |
| `createToken` | M | Shows the value once, in the response, with `no-store` |
| `revokeToken` | M | By token id |
| `rotateDefaultToken` | M | `revokePrevious=true\|false` |
| `removeAgentsOfToken` | M | By token id; agents whose *last* enrollment used it |
| `removeAgent`, `disconnectAgent`, `keepAgent` | M | Refused unless the agent is in this pool |

Approved hook destinations are on the global security configuration page (A).

## Read API

`/agent-pools/api/json|xml` and `/agent-pools/<pool>/api/json|xml`, through Stapler's exported beans.

| Field | Depth | Visible to |
|---|---|---|
| `name`, `description`, `labels`, `online`, `ceiling`, `agentCount`, `utilization` | 0 | R |
| `allowedLabels`, `executors`, `remoteRoot`, `retentionMinutes`, `moveTargets`, `maintainers`, `hookUrl`, `hookOnUnavailable`, `hookSecretSet` | 0 | M |
| `statistics`: `enrollmentsPerHour`, `timeToFirstBuild` | 0 | R |
| `statistics`: `refusalsByReason`, `hookLatency` | 0 | M |
| `agents[]`: `name`, `status`, `labels`, `executors`, `enrolledAt`, `keep` | 1 | R |
| `agents[]`: `tokenNote`, `image` | 1 | M |
| `agents[]`: `lastBuild` | 1 | Anyone who may see that job |
| `activity[]` | 1 | R, sensitive fields M (see [data-model.md](../data-model.md#activityentry)) |
| `bootstrap[]`: `type`, `snippet` | 1 | R, **always** with the placeholder |
| `tokens[]`: `id`, `note`, `prefix`, `creator`, `createdAt`, `expiresAt`, `uses`, `maxUses`, `state`, `default` | 1 | M |

Hidden fields are left out, not blanked. Token values, connection secrets and the hook secret are not exported at any depth, to anyone.

## Bootstrap page

| Viewer | Token in snippets |
|---|---|
| M, A | Current default token |
| R | `<ENROLLMENT_TOKEN>` |

The page is sent with `no-store`. It warns when the controller address is not HTTPS, and explains what to ask for when it is not configured.
