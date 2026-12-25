# Machine and operator interfaces

## Enrollment

POST `/agent-pools/<pool>/enroll` relative to the configured Jenkins context path. Require HTTPS at the external endpoint, Authorization: Bearer and application/json. Only this exact POST is crumb-exempt. Ignore session authentication here. Bound request size, facts count, string lengths and label count before admission. Reject invalid types, empty normalized names, nonpositive executors and malformed JSON.

Example body (the client supplies its own secret machineProof):

```json
{"requestId":"68e724ab-7179-4220-b221-b24d2a665890","requestedName":"helix-07","hostname":"worker07","os":"linux","architecture":"amd64","javaVersion":"21","capabilityLabels":["cuda"],"executors":2,"facts":{"cloud":"private","instanceType":"gpu","image":"gpu-v2"},"machineProof":"<protected local credential>"}
```

All machine descriptions are optional. Choose requestedName, then hostname, then pool slug plus a hyphen and eight random lowercase hex digits. Replace invalid Jenkins name characters with hyphens and validate the final name and scope. Retry only generated collisions. Treat capability, OS, architecture, hook and pool labels as literal atoms. Reject unauthorized claims.

Success returns 200 JSON with name, secret, controllerUrl, webSocket (true) and workDir. Use the configured external HTTPS URL including context path. Send Cache-Control: no-store on credential responses. A protected local file holds connection settings for ordinary reconnects. Launch the controller-supplied agent.jar with its existing -url, -name, -secret, -webSocket and -workDir options. Keep credential files accessible only to the service identity.

Errors use `{"code":"POOL_FULL","message":"Pool is full"}`.

| Status | Codes |
|---|---|
| 400 | INVALID_INPUT, LABEL_OUT_OF_SCOPE |
| 401 | INVALID_TOKEN for unknown, wrong-pool, revoked or expired credentials |
| 403 | HOOK_DENIED (sanitized explicit reason), MOVE_FORBIDDEN |
| 409 | TOKEN_EXHAUSTED, POOL_FULL, IDENTITY_CONFLICT, POLICY_CHANGED |
| 503 | HOOK_UNAVAILABLE, STORAGE_UNAVAILABLE |

## Inventory

POST a bounded JSON object with the descriptive enrollment fields, pool slug and token note. Omit bearer, proof, request credentials and connection secret. Set X-Jenkins-Pool-Secret only for its configured origin. A 200 response must contain boolean allow; optional reason is text, labels an array of atoms. An admin-trusted inventory integration may return a verified subject bound to its issuer. Only treat it as verified when inventory independently authenticates the machine. Denial takes precedence over failure-open. Timeouts, invalid bodies and unavailable service follow the configured failure policy (default refuse). Failure-open confers no inventory identity or labels.

Use administrator-approved schemes, hosts, ports and resolved network destinations, deny by default. Enforce approved addresses at connection time or via a trusted enforcing proxy. Reject userinfo, unsafe redirects and HTTPS downgrades. Revalidate each redirect and strip shared secret permanently on origin change. Only follow redirects preserving POST semantics. Use a single ten-second deadline across DNS, redirects, connect and bounded response read. Test Hook uses the same path and sample data, and skips admission/accounting. Display allowlisted headers and sanitized text; remove secrets, cookies, authorization material and sensitive facts before retaining at most 2 KiB of failed response. Escape external content in every view.

## Operator surfaces

Manage Jenkins → Agent Pools supports admin create/edit/delete. Dashboard and Nodes link to the collection. At `/manage/agent-pools/<pool>/`:

| Tab | Overall/Read | Pool maintainer or administrator |
|---|---|---|
| Overview | Description, offered labels, online count/ceiling, preceding 24h utilization and aggregate metrics | Same |
| Agents | Name, status, labels, executors, enrollment, safe token note, image, visible last build | Keep, disconnect, remove, remove current members by token |
| Tokens | Restricted | Custom issue (show value once), metadata and revoke, including defaults |
| Bootstrap | Four templates with credential placeholder | Current default prefilled with external URL and pool |
| Activity | Sanitized public summary | Attributed events, source IP, safe facts and redacted diagnostic |
| Settings | Restricted | Operating defaults, labels within grant, hook URL/secret/failure policy/test and authorized moves; admin-only ceiling, maintainers and routing scope |

Render per-caller projections before handing them to Stapler Api for api/json and api/xml, including depth=1, larger depth, tree and XPath. Export the same authorized sections at depth one. Never export stored secrets, live snippets with credentials, machine proofs or unrestricted model getters. Credential-bearing Bootstrap copy is an explicit authorized operation. Filter last-build links by job read permission. Require server-side checks and POST with crumb for browser mutations. Resolve membership against current node identity for every delegated action.

CLI commands mirror page authority. list-agent-pools requires Read. create-enrollment-token POOL [--uses N] [--ttl 1h|24h|7d] [--note TEXT] prints the credential once to stdout. revoke-enrollment-token POOL PREFIX requires exactly one match. remove-pool-agent POOL AGENT requires current membership. Mutating commands require pool maintenance or admin, fail with nonzero status and safe stderr on errors. The disabled feature omits links, returns unavailable routes and rejects all four commands.

Ship cloud-init, Kubernetes DaemonSet, systemd and Windows PowerShell service snippets with platform-safe quoting, TLS verification, protected credential storage and restart behavior. Use host-specific durable storage for DaemonSet proof and connection data. Swarm migration maps -labels to capabilityLabels (within admin scope), -name to requestedName and -executors to executors.
