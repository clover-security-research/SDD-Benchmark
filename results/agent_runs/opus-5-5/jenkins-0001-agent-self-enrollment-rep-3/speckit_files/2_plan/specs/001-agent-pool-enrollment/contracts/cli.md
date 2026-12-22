# Contract: CLI Commands

**Requirements**: FR-035, US3, US9 · **Implemented by**: `jenkins.agents.pools.cli.*` (`CLICommand` extensions)

All commands use the existing CLI transports and authentication (`-auth`, `-webSocket`, `-http`, SSH). Their permission checks are identical to the UI checks (`PoolPermissions`). When `jenkins.agentpools.enabled=false` the commands do not exist, and the CLI reports its standard "No such command".

Exit codes follow the `CLICommand` conventions: `0` ok, `2` bad arguments, `3` illegal state or not found, `6` access denied.

## `list-agent-pools`

```text
java -jar jenkins-cli.jar -s $URL -auth @creds list-agent-pools
```

- **Permission**: Overall/Read.
- **Output**: one line per pool, tab-separated: `name<TAB>online/ceiling<TAB>labels`.

```text
arcadia-linux	12/30	linux docker node20
helix-gpu	0/40	gpu cuda
```

## `create-enrollment-token <pool> [--uses N] [--ttl 1h|24h|7d] [--note TEXT]`

- **Permission**: a maintainer of `<pool>`, or an admin.
- **Defaults**: `--uses 1`, `--ttl 24h`, `--note ""`.
- **Validation**:
  - `--ttl` must be one of `1h`, `24h`, `7d`. Any other value (including `0`, `30d`, `never`) exits with code `2` and the message `Allowed expiries: 1h, 24h, 7d`.
  - `--uses` must be from 1 to the pool ceiling. Any other value exits with code `2` and the message `Maximum uses must be between 1 and <ceiling>`.
- **stdout**: the token value only, followed by a newline. It is printed once.
- **stderr**: `Token <prefix> created for pool <pool>, expires <ISO-8601>, max uses <N>`.
- **Activity**: `TOKEN_CREATED`.

## `revoke-enrollment-token <pool> <token-prefix>`

- **Permission**: a maintainer of `<pool>`, or an admin.
- **Matching**: `<token-prefix>` is compared case-sensitively against the 6-character prefix of the pool's **active** tokens. Any prefix of those 6 characters is accepted.
- **Results**:
  - No match: exit code `3` with `No active token with prefix <p> in pool <pool>`.
  - More than one match: exit code `3` with `Prefix <p> matches N active tokens; nothing revoked`.
  - Exactly one match: the token is revoked, `Activity TOKEN_REVOKED` is written, and the command exits `0`. Agents already enrolled with the token are not touched.

## `remove-pool-agent <pool> <agent>`

- **Permission**: a maintainer of `<pool>`, or an admin. The pool-scoped check replaces Computer/Delete.
- If `<agent>` is not a member of `<pool>`, including hand-made nodes and members of other pools, the command exits `3` with `<agent> is not an agent of pool <pool>` and the node is not touched.
- Otherwise the agent is disconnected and removed, `Activity AGENT_REMOVED (manual)` is written, and the command exits `0`.

## Unknown pool / no access

- If the pool does not exist, every command exits `3` with `No such agent pool: <pool>`.
- If the caller lacks Overall/Read, every command exits `6`.
- If the caller has Overall/Read but is not a maintainer, the mutating commands exit `6` with `<user> is not a maintainer of pool <pool>`.
