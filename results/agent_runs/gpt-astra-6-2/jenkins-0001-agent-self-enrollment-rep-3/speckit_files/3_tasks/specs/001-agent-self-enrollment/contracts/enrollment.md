# Machine enrollment and inventory

## Machine to controller

Send `POST /agent-pools/<pool>/enroll` relative to the configured external HTTPS Jenkins root (including its context path). Set `Content-Type: application/json` and `Authorization: Bearer <pool token>`. The sole anonymous Stapler route accepts this POST without a crumb, browser session or user account. Scope the crumb exclusion to this exact route and method. The bearer token is always required. Never accept credentials in query parameters. With agent pools disabled the endpoint returns 404.

The request body is a JSON object. All fields are optional. For example:

```json
{"hostname":"helix-07","os":"linux","arch":"amd64","java":"21","labels":["docker"],"executors":2,"facts":{"image":"worker-v3"}}
```

| Field | Interpretation |
| --- | --- |
| `name`, `hostname` | Strings. Select the first nonblank name, then hostname, else generate the pool name followed by a hyphen and eight random hex digits. Replace invalid node-name characters with hyphens and validate the result against Jenkins node naming rules. Apply identity checks to the normalized candidate. |
| `os`, `arch`, `java` | Strings. OS and architecture contribute label atoms. Java is descriptive. |
| `labels` | Array of individual label strings. Combine with OS, architecture, pool defaults and hook labels. Validate every effective atom, including the implicit node name, against the destination pool's administrator-defined label policy. |
| `executors` | Positive integer. Omission uses the current pool default. |
| `facts` | Object mapping named attributes to JSON scalar values. Facts are untrusted. Reader projections include only explicitly approved fields. |

A returning machine can present its existing pooled inbound secret in the optional `X-Jenkins-Agent-Secret` header. This proves continuity only for the matching current pooled incarnation. Alternatively, a trusted inventory verifier can confirm an already bound machine identity. A move requires the destination bearer, independently proven continuity, and an unexpired source maintainer or administrator grant bound to that member and destination. An inventory allow decision alone grants admission only. Fail closed on collision with controller, unmanaged node, unproven identity or missing source authorization.

Return HTTP 200 only after the admission commits. Use `Content-Type: application/json` and `Cache-Control: no-store`. For example:

```json
{"name":"helix-07","secret":"<machine credential>","url":"https://ci.example/jenkins/","webSocket":true,"workDir":"/home/jenkins/agent"}
```

The client passes these five settings to the existing inbound launcher. Persist the received machine credential with OS access restricted to the agent service account. A service restart reconnects with its saved settings. A deliberate refresh enrolls again and counts as a new successful use. The external URL comes from controller configuration, independently of request Host or forwarded headers.

Every application-level failure returns `{"code":"...","message":"..."}` and leaves token uses and membership unchanged. A refusal can append a sanitized Activity event. Codes and safe messages must give the same result for missing, wrong-pool and invalid credentials. A collision does not disclose another member's pool, identity or connection settings.

| HTTP | Stable codes | Condition |
| --- | --- | --- |
| 400 | `invalid_request` | Malformed body, invalid types, bounds or unusable name. |
| 401 | `invalid_token` | Missing, unknown, wrong-pool, revoked or expired credential. |
| 403 | `admission_denied`, `label_denied` | Explicit inventory refusal (include safe reason) or requested routing outside pool authority. |
| 409 | `token_exhausted`, `pool_full`, `identity_conflict` | Use allowance spent, extra place unavailable, or unauthorized name reuse or transfer. Same-pool refresh needs no extra place. |
| 503 | `inventory_unavailable`, `controller_unavailable` | Required inventory unavailable or controller unable to complete admission, including missing external HTTPS root. |

## Controller to inventory

POST the machine JSON fields, `pool` (pool name) and `tokenNote` (issuer's descriptive note) as JSON to the configured HTTP(S) endpoint. Jenkins supplies the pool and token metadata itself. Exclude inbound authorization, continuity headers, cookies and the node credential. Supply the optional configured `X-Jenkins-Pool-Secret` only at its authorized origin.

HTTP 200 with a JSON object containing boolean `allow` is a decision. Optional `reason` is plain text and optional `labels` is an array of label atoms. A response of `{"allow":true,"labels":["rack-12"]}` approves those additional labels within the pool's authority. A redirect is transport, never an allow decision. An explicit denial always refuses. Timeout, malformed or invalid replies and other non-200 outcomes use the pool's unreachable policy. Fail-open admits without hook labels or identity attestation, subject to all local checks.

Only an administrator-designated verifier may additionally return an opaque `machineId` after independent verification of this requester. Bind it to its configured issuer and pool membership on successful admission. A value derived solely from self-reported names or facts cannot establish continuity. Test hook uses sample attributes through the same delivery path. It displays sanitized status, headers and body to the authorized operator and never consumes a token use or changes membership.

Enforce the administrator's permitted origin and resolved-address rules on the actual connection for the initial request and every redirect, honoring controller proxy selection, exclusions and proxy credentials. Disable automatic redirects. Follow only permitted HTTP(S) locations that preserve the JSON POST and whose body may be disclosed to that destination. Drop the shared secret on origin change. Use one monotonic 10-second deadline for DNS, connection, redirects and reading the response. Destination policy violations always prevent transmission. Explicitly bounded reads, cancellation and redaction apply equally to live and test calls.
