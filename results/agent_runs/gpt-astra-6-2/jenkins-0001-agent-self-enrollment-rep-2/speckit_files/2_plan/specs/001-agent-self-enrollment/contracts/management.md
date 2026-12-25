# Management, CLI and bootstrap contracts

Use the configured context path before the routes below. On the dashboard, Nodes and Manage Jenkins, link to `/manage/agent-pools/`. Its empty state has no pools. Each slug has a trailing-slash page with tab navigation.

| Surface | Overall/Read | Pool maintainer or administrator |
|---|---|---|
| Overview and Agents | Offered labels, online/ceiling, rolling busy/available time, member rows with status, labels, executors, enrollment time, token note, image and last build visible to caller | Same plus scoped disconnect/remove/Keep controls |
| Activity | Ordered events with credential values, sensitive facts and diagnostic fields omitted | Trace token ID, creator, source and allowed facts, inspect sanitized diagnostics |
| Bootstrap | Four templates with placeholders | Explicit authenticated copy action returns a current credential-bearing template with no-store |
| Tokens | Hidden | Create (manual value once), list metadata and six-character prefix, revoke, remove current members last enrolled by selected token |
| Settings | Hidden | Edit operating settings and test hook; authorize a transfer out to a named destination. Administrator creates/deletes pools and controls owners, ceiling, label and egress scopes. |

All management mutations require POST, session/API authentication as appropriate, Jenkins CSRF handling and server-side authorization against the target pool. Compare authenticated principal or granted authorities with typed owner entries using realm ID strategies. Derive pool membership from server state. Reject attempts to set administrator-only fields through delegated forms. Existing Computer pages retain their own permissions.

`/manage/agent-pools/{pool}/api/json` and `api/xml` use the standard Jenkins Api. At depth 1 expose overview plus agents, activity, bootstrap templates and token metadata according to the table. Build fresh caller-filtered DTOs before Stapler export, including for tree/depth queries. Resolve last visible build under the requesting identity. Never export live snippets, verification digests, host proof, hook secrets or node secrets.

| CLI command | Success output and permission |
|---|---|
| list-agent-pools | One readable slug per line; Overall/Read |
| create-enrollment-token POOL [--uses N] [--ttl 1h\|24h\|7d] [--note TEXT] | New bearer once on stdout; pool operator |
| revoke-enrollment-token POOL PREFIX | Revoke exactly one matching token in that pool; pool operator |
| remove-pool-agent POOL AGENT | Remove only a current member of this pool; pool operator |

Use standard CLICommand exit/error handling and stderr diagnostics. No match or ambiguous prefix fails without mutation. Never echo credentials in errors.

Cloud-init, Kubernetes DaemonSet, systemd and Windows PowerShell service examples each use separate JSON enrollment and inbound agent.jar launch with returned name, WebSocket, URL, secret and workDir. Use protected local credential files and agent-supported secret-file input, quote shell/YAML/PowerShell values for their actual contexts and disable command tracing. Use host-specific persistent storage on Kubernetes. The systemd and Windows examples must survive service restart. Derive the agent.jar download from the configured HTTPS URL. For Swarm migration document mapping name to requested name, labels to approved labels, and executors to requested count. Switch launchers once per machine and resolve existing unmanaged name conflicts explicitly.
