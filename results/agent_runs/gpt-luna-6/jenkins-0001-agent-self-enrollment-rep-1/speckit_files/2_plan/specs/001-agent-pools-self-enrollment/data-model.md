# Data Model: Agent Pools and Self-Enrollment

## Agent pool

Instance-wide owner of enrollment policy and associated machines.

| Field | Type | Rules |
|---|---|---|
| `id` | URL-safe string | Immutable, unique on the controller; used as the pool URL segment. |
| `description` | string | Optional operator-facing description. |
| `labels` | Jenkins label expression/string | Pool-provided labels are merged with report and admission labels for each enrolled node. |
| `defaultExecutors` | positive integer | Defaults to 1; used when the machine report omits executor count. |
| `linuxRemoteDirectory` | absolute path | Defaults to `/home/jenkins/agent`. |
| `windowsRemoteDirectory` | absolute path | Defaults to `C:\jenkins\agent`. |
| `agentCeiling` | positive integer | Administrator controlled; accepted agents plus in-flight reservations must never exceed it. |
| `offlineRetention` | duration | Defaults to 10 minutes. An agent marked Keep is not removed by this policy. |
| `maintainerIds` | set of Jenkins user IDs | Only administrators can change the set. |
| `admission` | optional Admission configuration | Contains endpoint, encrypted shared secret, timeout (10 seconds), and fail-open/fail-closed choice. Redirects are not followed. |
| `tokens` | collection of Enrollment token | Owned by this pool; token values are never persisted. |
| `agents` | collection of Pool agent metadata | References nodes in the Jenkins node registry; never replaces native node records. |
| `activity` | ordered collection of Activity entries | Most recent 5,000 entries retained per pool. |
| `createdAt`, `updatedAt` | timestamp | Controller timestamps. |

**Relationships**: One pool owns zero or more enrollment tokens and pool-agent metadata records, plus up to 5,000 recent activity entries. A pool-agent record references exactly one current pool; moving an agent updates membership in both pools and appends activity to both.

**Lifecycle**: A pool is created by an administrator and can be edited by administrators or maintainers within their authority. Deletion disconnects/removes its member nodes, invalidates all tokens, and removes pool data. Disabling the instance feature hides pool UI and rejects enrollment without deleting existing configuration.

## Enrollment token

Credential that authorizes enrollment into exactly one pool.

| Field | Type | Rules |
|---|---|---|
| `id` | random identifier | Internal identifier, distinct from the secret value. |
| `digest` | cryptographic digest | Derived from a cryptographically random secret; compared in constant time. The cleartext is returned once at creation and then discarded. |
| `prefix` | string | First six characters used to identify the token in metadata views. |
| `note` | string | Maintainer-supplied purpose; displayed in token and agent views. |
| `creatorId` | Jenkins user ID | Captured at creation; retained after user changes. |
| `createdAt`, `expiresAt` | timestamp | Expiry is one hour, 24 hours, or seven days in the UI; CLI may explicitly request zero lifetime. |
| `useLimit`, `successfulUses` | integer | Use limit is positive and no greater than pool ceiling; in-flight reservations count toward admission to avoid races. Failed enrollment does not consume a successful use after reservation release. |
| `revokedAt` | optional timestamp | If present, no new request can use the token. Existing agents are unaffected. |
| `isBootstrapDefault` | boolean | At most one current Bootstrap default per pool; replaced one day before expiry while the previous token remains valid until expiry. |

**State transitions**: `ACTIVE -> EXPIRED`, `ACTIVE -> EXHAUSTED`, or `ACTIVE -> REVOKED`. The state is derived from timestamps, uses, and revocation metadata; transitions are terminal except that Bootstrap rotation creates a new token.

## Pool agent metadata

Pool ownership and enrollment facts attached to a normal Jenkins node.

| Field | Type | Rules |
|---|---|---|
| `nodeName` | Jenkins node name | Globally unique in Jenkins; references an ordinary inbound `DumbSlave`. Existing non-pool nodes cannot be claimed. |
| `poolId` | pool identifier | Current pool membership. |
| `tokenId` | token identifier | Token used for the most recent successful enrollment; token note and creator are retained for display/audit. |
| `enrolledAt`, `lastEnrolledAt` | timestamp | First successful enrollment and most recent refresh. |
| `facts` | string-keyed JSON-compatible map | Latest report facts; replace on each successful enrollment. Source may contain sensitive operational data and is protected with pool read authorization. |
| `reportedLabels` | set of labels | Latest machine-provided labels; stale report labels are removed on refresh. |
| `image` | optional string | Conveniences the Agents view when the machine reports an image fact. |
| `keep` | boolean | When true, bypasses pool offline retention cleanup. |
| `enrollmentToFirstBuildMillis` | optional duration | Derived when the native node's first build is observed; not set until that event. |

**Relationships**: One metadata record exists for each node enrolled through a pool. The node's native `Node` and `Computer` objects remain the source of truth for executor count, labels, status, workspace, connection, permissions, and build history. Metadata is reconciled against the node registry at load and maintenance time.

## Machine report (request value object)

Transient input for one enrollment attempt; not a separately persisted object.

| Field | Type | Rules |
|---|---|---|
| `name` | optional string | Preferred requested node name. |
| `hostname` | optional string | Fallback name if `name` is absent. |
| `operatingSystem`, `architecture`, `javaVersion` | optional strings | Added to generated labels when supplied. |
| `labels` | optional string/list | Machine-reported capabilities; validated as Jenkins labels. |
| `executors` | optional positive integer | If present, overrides pool default. |
| `facts` | optional JSON object | Arbitrary machine facts; refreshed on each successful enrollment. Entire JSON request body is limited to 64 KiB to bound untrusted input and retained activity size. |

Name resolution order is requested name, hostname, then a unique pool-prefixed generated name. Jenkins-invalid characters are normalized to hyphens. If normalization conflicts with any existing non-pool node, enrollment returns a conflict and leaves that node untouched.

## Admission configuration and result

The configuration belongs to a pool. Each result belongs to one enrollment attempt and is summarized in the corresponding activity record.

| Result field | Type | Rules |
|---|---|---|
| `outcome` | enum | `APPROVED`, `REFUSED`, `UNAVAILABLE`, `INVALID_RESPONSE`, `REDIRECT`, or `NOT_CONFIGURED`. |
| `reason` | optional string | Returned or derived decision reason; included in enrollment error and activity where safe. |
| `labels` | set of strings | Applied only after approval and validated as Jenkins labels. |
| `status`, `headers` | optional HTTP response metadata | Stored for authorized activity readers; strip authentication and hop-by-hop headers. |
| `bodyPreview` | optional string | For unsuccessful or unparseable response, retain only the first 2 KiB. |
| `latencyMillis` | duration | Measured for metrics and audit. |

Admission runs with a ten-second timeout. Redirects are not followed. Unreachable, malformed, and redirect outcomes use the pool's configured failure choice, which defaults to refuse. A denial is always refused. The shared secret is encrypted at rest and excluded from read-only output.

## Pool activity entry

Append-only event while retained, with oldest entries discarded once the per-pool maximum of 5,000 is exceeded.

| Field | Type | Rules |
|---|---|---|
| `timestamp` | timestamp | Controller time. |
| `eventType` | enum | Enrollment success/refusal, admission result, token create/revoke, agent disconnect/remove, pool move, or pool settings change. |
| `actorId` | optional Jenkins user ID | Present for user or CLI actions. |
| `nodeName`, `hostname` | optional string | Associated machine when relevant. |
| `tokenId`, `tokenPrefix`, `tokenNote`, `tokenCreatorId` | optional token metadata | Never contains token cleartext. |
| `sourceAddress` | optional string | Captured from the request as visible to the controller. |
| `facts` | optional map | Relevant report facts, subject to access controls and serialized-size bounds. |
| `reason` | optional string | Clear result for refusal, removal, or admission failure. |
| `admission` | optional summary | Outcome, latency, status, safe headers, and bounded body preview. |
| `durationMillis` | optional duration | Used for request and admission latency metrics. |

## Enrollment attempt state

`RECEIVED -> AUTHENTICATED -> RESERVED -> ADMISSION_CHECK -> COMMITTED` on success. A refusal or failure transitions to `REJECTED` and releases its in-flight reservation. Name conflict, disabled feature, bad credentials, and quota conflict reject before creating or modifying a node. No controller-wide lock or quota lock is held during the admission call.
