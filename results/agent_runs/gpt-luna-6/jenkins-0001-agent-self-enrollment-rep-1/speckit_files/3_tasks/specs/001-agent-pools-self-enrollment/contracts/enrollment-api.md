# Agent Pools Interface Contract

This contract describes the userless enrollment interface and the authenticated management interfaces. Jenkins serves all paths beneath its configured context/root URL; clients must not assume the controller is deployed at `/`.

## Enrollment

### `POST /agent-pools/{poolId}/enroll`

Submit one machine enrollment and receive details for connecting it as a normal Jenkins inbound agent.

**Authentication**: HTTPS request with `Authorization: Bearer <token>`. No Jenkins user, browser session, or crumb is required. The token must belong to `{poolId}`. Never put the bearer token in a URL, query parameter, or request body.

**Request**: `Content-Type: application/json`

```json
{
  "name": "linux-builder-12",
  "hostname": "linux-builder-12.internal",
  "operatingSystem": "linux",
  "architecture": "amd64",
  "javaVersion": "21",
  "labels": ["linux", "docker", "jdk21"],
  "executors": 2,
  "facts": {
    "image": "builder-2026.12",
    "region": "us-east-1"
  }
}
```

All fields are optional. `facts` is a JSON object. `executors`, when supplied, must be a positive integer. The complete JSON body is limited to 64 KiB; a larger request receives HTTP 413 `REQUEST_TOO_LARGE`. The endpoint applies name precedence (`name`, `hostname`, generated pool-prefixed name), replaces invalid name characters with hyphens, and refuses a collision with a node that is not already managed by Agent Pools. A successful refresh of a pool agent with the same resolved name keeps its node identity and build history.

**Success response**: `201 Created` for a new agent and `200 OK` for a refresh or move; `Content-Type: application/json`.

```json
{
  "name": "linux-builder-12",
  "controllerUrl": "https://jenkins.example/ci/",
  "agentUrl": "https://jenkins.example/ci/",
  "agentSecret": "<native-inbound-agent-secret>",
  "connection": {
    "protocol": "inbound-agent",
    "webSocketSupported": true
  },
  "labels": ["team-linux", "linux", "docker", "jdk21", "amd64"]
}
```

The response contains connection material for the agent whose enrollment was just authorized. Clients must protect it like a credential and must not log it. `controllerUrl` comes from the configured Jenkins root URL; the response does not infer a public URL from an untrusted request `Host` header. The `agentSecret` is never included in later pool pages or data API responses.

### Enrollment errors

All error responses use `Content-Type: application/json` and the shape:

```json
{
  "error": {
    "code": "POOL_CAPACITY_REACHED",
    "message": "The agent pool has reached its configured capacity."
  }
}
```

| HTTP status | Error code | Meaning |
|---|---|---|
| `400` | `INVALID_REQUEST` | Invalid JSON, invalid machine fields, or malformed request. |
| `413` | `REQUEST_TOO_LARGE` | JSON body exceeds 64 KiB. |
| `401` | `UNKNOWN_TOKEN`, `TOKEN_EXPIRED`, `TOKEN_REVOKED` | Token authentication failure; distinguish these codes in the response. |
| `403` | `ADMISSION_REFUSED` | Admission service explicitly refused the request; include its safe reason when supplied. |
| `409` | `TOKEN_USE_LIMIT_REACHED` | No remaining token uses. |
| `409` | `POOL_CAPACITY_REACHED` | Pool ceiling reached, counting active agents and in-flight reservations. |
| `409` | `NODE_NAME_CONFLICT` | Resolved name belongs to a non-pool node. |
| `503` | `ADMISSION_UNAVAILABLE` | Required admission decision could not be obtained or understood and the configured failure choice refused enrollment. |
| `503` | `FEATURE_DISABLED` | Instance-wide feature is disabled. |

Every refusal is recorded in pool activity without recording the bearer token. If the configured admission failure choice allows an enrollment despite an unavailable/unparseable admission response, the successful response includes only labels from the pool and machine report; no labels are taken from a malformed response.

## Authenticated pool data and management

Pool pages are exposed beneath `/agent-pools/{poolId}/`. Jenkins' standard `/api/json` and `/api/xml` endpoints expose caller-authorized pool data, with expanded depth able to include agents, token metadata, Bootstrap examples, and activity. JSON/XML output includes token prefix, note, creator, dates, uses, and revocation state; it never includes a token digest or cleartext token. `Overall/Read` may read pool overview data. Management mutations require the pool's manage permission or administrator rights, with administrator-only operations remaining administrator-only.

Mutating web actions require `POST`, Jenkins' normal CSRF protections for authenticated users, and an explicit permission check. The token-authenticated enrollment route is the sole userless mutation and does not require a crumb.

The management UI and corresponding authenticated actions support:

| Operation | Route/action | Authorization |
|---|---|---|
| Create, edit, delete pool | Pool management action | Administrator for create/delete, ceiling, and maintainers; administrator or pool maintainer for other settings. |
| Create token | `POST /agent-pools/{poolId}/tokens` | Administrator or pool maintainer. Request includes note, use limit, and lifetime; full value appears only in the creation response. |
| Revoke token by identifier/prefix | `POST /agent-pools/{poolId}/tokens/{prefix}/revoke` | Administrator or pool maintainer. |
| Remove agents enrolled with a token | `POST /agent-pools/{poolId}/tokens/{prefix}/agents/remove` | Administrator or pool maintainer, plus applicable Computer delete permission. |
| Disconnect/remove pool agent | `POST /agent-pools/{poolId}/agents/{nodeName}/disconnect` or `/remove` | Administrator or pool maintainer, plus applicable Computer permission. |
| Test admission service | `POST /agent-pools/{poolId}/admission/test` | Administrator or pool maintainer; invokes the configured hook but creates no agent. |
| Read pool metrics | `GET /agent-pools/api/metrics` | Same pool visibility as the matching overview; JSON and XML supported. |

## Pool metrics representation

The read-only metrics API reports per-pool and instance totals:

| Metric | Definition |
|---|---|
| `enrollmentsPerMinute` | Successful enrollments in the trailing five minutes divided by five, with the same window exposed in metadata. |
| `refusalsPerMinute` | Refused enrollment attempts in the trailing five minutes divided by five. |
| `admissionLatencyMillis` | Count, mean, and max for admission requests in the trailing five minutes. |
| `agents` | Current total, online, offline, and configured ceiling. |
| `enrollmentToFirstBuildMillis` | Count, mean, and max across agents that have started at least one build. |

Metrics are derived from bounded in-memory rolling observations and current Jenkins node/build state; rates and admission latency reset after controller restart. Metrics output excludes tokens, secrets, request facts, and source addresses.

## CLI operations

The CLI uses Jenkins' authenticated CLI transport and checks the same pool permissions as the web UI:

| Command | Purpose |
|---|---|
| `agent-pool-list` | List pools visible to the caller. |
| `agent-pool-token-create POOL --note NOTE --uses COUNT --lifetime 1h\|24h\|7d\|0` | Create token with note, use limit, and supported lifetime; `0` creates a non-expiring token only through this CLI command. Print the full value once. |
| `agent-pool-token-revoke POOL PREFIX` | Revoke a token by prefix. |
| `agent-pool-agent-remove POOL NAME` | Remove a pool agent, subject to pool and Computer permissions. |

## Bootstrap clients

Cloud-init, Kubernetes DaemonSet, systemd, and Windows service examples must use the configured controller URL, selected pool ID, and current default token. Each example submits a JSON enrollment request over HTTPS, reads the returned connection details, and starts the supported Jenkins inbound agent. Bootstrap output must escape values for its target syntax and must not print the token into logs or command output.
