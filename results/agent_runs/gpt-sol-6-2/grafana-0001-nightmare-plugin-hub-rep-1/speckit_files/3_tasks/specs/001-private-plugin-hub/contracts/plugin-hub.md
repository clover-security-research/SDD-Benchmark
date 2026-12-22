# Plugin Hub Interface Contract

Proposed Grafana JSON routes use `/api/plugin-hub/accounts/{accountId}`. Authenticate all callers, verify account membership and scope every stack operation to a stack owned by that account. Apply pagination to collections. Resolve release selections by provenance, plugin ID and version.

| Method and relative route | Permission | Request and result |
|---|---|---|
| GET `/catalog`, `/catalog/{provenance}/{pluginId}/{version}` | Account member | Unified catalog or one version including provenance, availability and safe template preview. Review-only entries require curation access. |
| POST `/submissions` | Submit | Registered source and artifact reference, expected plugin ID/version and optional template. Returns 201 with immutable submission metadata. |
| GET `/submissions/{id}` | Curate | Returns manifest summary, file and permission changes, baseline version when available and safe template preview. |
| POST `/submissions/{id}/approve`, `/submissions/{id}/revoke` | Curate | Returns updated review state and rollout ID when approval schedules deployments. |
| POST `/stacks/{stackId}/installs` | Stack install | Release selector and idempotency key. Returns 202 with operation ID and status. Replay returns the same operation. |
| PUT or DELETE `/stacks/{stackId}/plugins/{pluginId}/pin` | Stack install | Set the pin to the selected active eligible version or clear the pin and schedule reconciliation. Returns current deployment state. |
| GET `/stacks/{stackId}/deployments`, `/stacks/{stackId}/operations/{id}` | Authorized stack reader | Active version, pin, remediation and operation status. |
| GET `/rollouts/{id}` | Account admin | Counts and paginated target statuses with sanitized failure reasons. |
| GET or PUT `/policy`, `/stacks/{stackId}/policy` | Account admin | Read or change account policy or target automatic provisioning preference. |
| GET or POST `/sources`, PUT or DELETE `/sources/{id}` | Account admin | Manage registered distribution sources. Deletion disables further use and preserves historical references. |
| GET or POST `/keys`, POST `/keys/{fingerprint}/retire`, POST `/keys/{fingerprint}/revoke` | Account admin | List or add verification keys and change trust state. Verified public offline import is deployment-admin scoped. |
| GET `/audit` | Account admin | Paginated actor, action, time, version and account/stack context. |

Unavailable Hub and out-of-scope resources return 404. Insufficient authority within visible scope returns 403. Malformed requests return 400, invalid lifecycle transitions and duplicate releases 409, and semantic input errors 422. Asynchronous verification failures surface in operation status with stable reason codes and sanitized messages. Catalog, operation, audit and install responses omit credentials and protected reference identifiers.

## UI and product integrations

The Plugins administration view merges public and private entries with source labels and version selection. Account members see safe configuration and credential-presence indicators. Curators see the previous approval comparison and eligible actions. Stack admins preview an install, observe its status and manage pins. Account admins see trust, source, provisioning and audit controls. The server enforces authorization for every action.

Product adapters provide account eligibility and membership, stack membership and execution routing, and audit delivery. Only the authenticated target stack worker receives deployment intent scoped to its stack. It resolves credentials with service identity after validating account and template access. Offline mode uses permitted internal sources, performs no outbound content or telemetry calls and can use a locally supplied public listing.
