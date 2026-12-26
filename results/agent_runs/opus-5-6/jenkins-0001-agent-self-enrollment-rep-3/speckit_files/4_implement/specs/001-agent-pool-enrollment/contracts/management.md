# Contract: Management UI, Remote API and CLI

All interfaces use the same `PoolAccess` checks. **M** = the pool's maintainers and administrators, **A** = Overall/Administer, **R** = Overall/Read. M and A also need R.

## Pages

| Path under `/agent-pools` | Access |
|---|---|
| `/` pool list; `/<pool>/` Overview; `/<pool>/agents`, `/<pool>/activity` | R; dropped labels and hook bodies M only |
| `/<pool>/bootstrap` | R; token M only, otherwise `<ask-a-pool-maintainer>` |
| `/<pool>/tokens`, `/<pool>/settings` | M |
| `/new` | A |

Someone without R gets the same response whether or not the pool exists.

## Actions

All are POST with a crumb.

| Path | Access | Notes |
|---|---|---|
| `/create` | A | |
| `/<pool>/configSubmit` | M | 403 for the whole form if an administrator field changes without A |
| `/<pool>/doDelete` | A | Confirmation shows agent and running build counts |
| `/<pool>/createToken` | M | `note`, `ttl` (`1h`, `24h`, `7d`), `uses`; the value is shown once in this response |
| `/<pool>/revokeToken` | M | `id` |
| `/<pool>/removeTokenAgents` | M | `id`; agents whose latest enrollment used it |
| `/<pool>/disconnectAgent`, `/<pool>/removeAgent`, `/<pool>/keepAgent` | M | `name`; 404 unless it is an agent of this pool |
| `/<pool>/testHook` | M | See [admission-hook.md](admission-hook.md) |

When a maintainer is removed, the save response lists that person's valid tokens and the default token, with an option to revoke them.

## Remote API

`/agent-pools/api/json` and `/agent-pools/<pool>/api/json` (also `xml`).

| Depth | Property | Access |
|---|---|---|
| 0 | `name`, `description`, `labels`, `onlineCount`, `agentCount`, `ceiling`, `utilization` | R |
| 1 | `agents[]`: `name`, `online`, `labels`, `executors`, `enrolledAt`, `tokenNote`, `image`, `keep`, `lastBuild` | R; `lastBuild` only if the caller can read the job |
| 1 | `agents[].droppedLabels` | M |
| 1 | `tokens[]`: `id`, `prefix`, `note`, `creator`, `createdAt`, `expiresAt`, `uses`, `maxUses`, `state` | M |
| 1 | `bootstrap[]`: `type`, `snippet` | R; always with the placeholder, even for M |
| 1 | `activity[]`: fields from the data model | R; `hookBody` and `droppedLabels` M |
| 1 | `settings`: maintainer and administrator fields | M; `hookSecretSet` boolean instead of the secret |

Parts the caller may not see are absent. No token value, hash or secret is ever exported.

## CLI

| Command | Access | Output |
|---|---|---|
| `list-agent-pools` | R | One line per pool: name, online/ceiling, labels, tab-separated |
| `create-enrollment-token <pool> [--uses N] [--ttl 1h\|24h\|7d] [--note TEXT]` | M | Only the token value on stdout; details on stderr |
| `revoke-enrollment-token <pool> <token-prefix>` | M | Accepts the displayed prefix or the start of the identifier |
| `remove-pool-agent <pool> <agent>` | M | Warns on stderr if a build is running |

- Any other `--ttl`, including `0`, is refused with a message naming the 7-day maximum.
- An ambiguous prefix revokes nothing and asks for a longer prefix or identifier.
- Exit codes follow `CLICommand`: 2 bad argument, 3 not found, 6 access denied.

## Monitoring

JMX beans in domain `jenkins.agents.pools`:

- `type=AgentPool,name=<pool>`: `Agents`, `OnlineAgents`, `Ceiling`, `Enrollments`, `RefusalsByReason`, `HookCalls`, `HookMillisTotal`, `HookMillisMax`, `FirstBuilds`, `FirstBuildMillisTotal`, `FirstBuildMillisMax`.
- `type=AgentPools`: `UnrecognizedTokenAttempts`, `HookCallsInProgress`.

Counters restart with the controller.

## System property

`jenkins.agentpools.enabled` (default `true`), read at startup.
