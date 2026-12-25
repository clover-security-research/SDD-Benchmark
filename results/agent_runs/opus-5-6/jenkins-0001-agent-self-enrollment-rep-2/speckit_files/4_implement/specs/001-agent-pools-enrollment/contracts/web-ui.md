# Contract: Web UI

Base: `<root>/manage/agent-pools/`. The same pages answer at `<root>/agent-pools/`.

## Pages

| Path | Shows | Requires |
|---|---|---|
| `` | Pools: name, description, labels, online/ceiling | Read |
| `new` | Create form | Admin |
| `<pool>/` | Overview: labels, online/ceiling, 24 h utilization | Read |
| `<pool>/agents` | Name, status, labels, executors, enrollment time, token note, image fact, last build | Read; last build only if the viewer can see the job |
| `<pool>/tokens` | Note, prefix, creator, created, expires, uses, state | Maintainer |
| `<pool>/bootstrap` | Four snippets with *Copy*; HTTP warning | Read; token only for maintainers |
| `<pool>/activity` | Newest first, paged by 100 | Read; address and hook details only for maintainers |
| `<pool>/settings` | All fields; administrator fields read-only for maintainers | Maintainer |
| `<pool>/delete` | Confirmation with counts of agents and running builds | Admin |

Tabs a user may not open are not shown. Opening one directly gives the normal Jenkins 403.

## Actions

All are `POST` with a crumb and check permission on the server.

| Path | Requires |
|---|---|
| `createPool` | Admin |
| `<pool>/configSubmit` | Maintainer; changing an administrator field needs Admin |
| `<pool>/doDelete` | Admin |
| `<pool>/createToken` | Maintainer |
| `<pool>/revokeToken` (`id`) | Maintainer |
| `<pool>/testHook` | Maintainer |
| `<pool>/disconnectAgent`, `removeAgent`, `keepAgent` (`agent`) | Maintainer; agent must be in this pool |
| `<pool>/removeAgentsByToken` (`id`) | Maintainer |

- `createToken` renders the value once, directly in its response, with `Cache-Control: no-store`. There is no redirect and no URL containing it.
- Pages with a token are `no-store`.
- Test hook uses the saved settings, so what is tested is what will run.
- The secret field shows only whether a secret is set. Leaving it untouched keeps it; an explicit option clears it.
- Changing the hook URL to another origin requires entering the secret again, so a maintainer cannot send a secret they do not know elsewhere.
- Token and agent removal pages state that a removed machine's saved secret still works for a later agent of that name.

Links are added to the Nodes page and the dashboard side panel. The root action itself appears in the menu of the page header, as all root actions do.
