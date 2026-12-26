# Management, exports and CLI

## Controller pages

Paths below are relative to the configured Jenkins context path. Link the dashboard, Nodes and Manage Jenkins to `/manage/agent-pools/`. An enabled fresh controller lists zero pools. Check Overall/Read at the managed entry point. A named maintainer is a current user or group member assigned to that specific pool. Use the security realm's user and group ID strategies and authenticated authorities. Administrators may perform every pool action. Apply the same checks during direct Stapler dispatch, form submission, CLI and export projection.

| Surface below `/manage/agent-pools/` | Readers | Additional maintainer operations |
| --- | --- | --- |
| Listing | Pool names, offered labels, online count and ceiling, links to pools | None at instance scope |
| `<pool>/` (Overview) | Description, labels, online members / ceiling, 24-hour utilization. Divide summed busy executor time by summed available executor time over the same window. When the denominator is zero show “No capacity observed.” | As reader |
| `<pool>/agents/` | Current members with name, status, labels, executors, enrollment time, token note, image fact and last build visible under existing job permissions | Disconnect, set or clear Keep, remove, authorize transfer to a destination, remove current members whose latest enrollment used a selected token ID |
| `<pool>/tokens/` | Restricted to maintainers and administrators | Issue, view metadata and revoke. Show six-character prefix, note, creator, issuance and expiry, used / allowed count and status. Reveal a new manual token once on issue. |
| `<pool>/bootstrap/` | Individually copyable cloud-init, Kubernetes DaemonSet, systemd and Windows PowerShell service snippets with placeholder token | Render the live current default in each snippet, with the external root and pool. Protect credential-bearing responses from caching. |
| `<pool>/activity/` | Latest 5,000 dated events per pool. Show safe enrollment provenance, reasons, safe facts and hook outcome and latency. | Additional sanitized hook diagnostics with up to the first 2 KB of sanitized diagnostic body for non-success or unparseable replies |
| `<pool>/settings/` | Restricted to maintainers and administrators | Change description, space-separated labels, executor default, platform-specific remote root, offline retention and hook URL, write-only secret and unreachable policy. Test hook displays sanitized results. |

Only Overall/Administer can create or delete pools, change ceilings or maintainer assignments, or establish label and hook destination authority. Changing a pool ceiling below existing occupancy preserves existing members. Form submissions recheck authority for every changed field. Use ordinary crumb-protected POST for every browser mutation and the hook test. Check current member and token ownership at execution, including bulk removal and transfer. Pool delegation leaves ordinary Computer permissions under their existing ACLs. On deletion, revoke all token generations and disconnect and remove all members.

All four bootstrap snippets post the machine attributes, parse a successful enrollment response, and launch the ordinary inbound WebSocket agent using its returned settings. Quote values for each target format, validate HTTPS, avoid logging credentials, and persist local connection settings so a service restart can reconnect. Document Swarm migration on Bootstrap. Map `-labels` to a JSON array of label atoms, `-name` to `name`, and `-executors` to a positive integer `executors`.

## Remote API

`GET /manage/agent-pools/<pool>/api/json` and `api/xml` use the standard Jenkins API with a caller-specific exported view. Default depth gives Overview. With `?depth=1` include authorized Agents, Bootstrap (always with placeholders) and Activity. Include token metadata only for token managers. Only include last-build references visible to the caller. All depths, tree selectors and XML selectors operate on the same already-filtered projection. Exclude reusable credentials, their verifiers, raw diagnostic buffers and webhook secrets at every depth and permission level. Render all machine or hook supplied content as text.

## CLI commands

Use the existing Jenkins CLI with its authenticated caller. Command syntax excludes the common Jenkins CLI launcher and authentication options.

| Command | Authority | Result |
| --- | --- | --- |
| `list-agent-pools` | Overall/Read | List visible pool names, one per line. Empty list succeeds. |
| `create-enrollment-token POOL [--uses N] [--ttl 1h\|24h\|7d] [--note TEXT]` | Named maintainer | Print the full manual token once to stdout. Defaults are one use, 24 hours and empty note. Enforce integer uses 1 through ceiling and reject zero TTL. |
| `revoke-enrollment-token POOL PREFIX` | Named maintainer | Revoke exactly one matching pool token. Unknown and ambiguous prefixes fail without mutation. Revoking the current default produces a replacement immediately. |
| `remove-pool-agent POOL NAME` | Named maintainer | Disconnect and remove the named current member. Fail on missing membership or wrong pool. |

Use normal CLI success status 0 and Jenkins CLI error handling with a nonzero status and a safe diagnostic on stderr. Token issuance is the only CLI response containing a credential. Revocation preserves current node connections. The feature switch `jenkins.agentpools.enabled=false` hides navigation and suppresses access to management, export, bootstrap and machine routes. CLI commands must reject execution when disabled.
