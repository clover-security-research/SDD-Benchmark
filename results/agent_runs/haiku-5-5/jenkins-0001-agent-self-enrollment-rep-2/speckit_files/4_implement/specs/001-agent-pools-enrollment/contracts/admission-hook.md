# Contract: Admission hook

**Feature**: [spec.md](../spec.md) | **Plan**: [plan.md](../plan.md) | **Enrollment contract**: [enrollment-http.md](./enrollment-http.md)

The controller calls the pool's hook URL before admitting a machine (FR-030). The hook is owned by the team, so this contract is what its implementers must follow.

## Request

```text
POST {hookUrl}
Content-Type: application/json
X-Jenkins-Pool-Hook-Secret: <hookSecret>    (only when a shared secret is configured)
```

Body:

```json
{
  "pool": "arcadia-linux",
  "tokenNote": "nightly scale-out 2026-12-24",
  "enrollment": {
    "name": "build-17",
    "hostname": "build-17.internal",
    "os": "linux",
    "arch": "amd64",
    "javaVersion": "21.0.4",
    "labels": ["docker"],
    "executors": 2,
    "facts": { "cloud": "aws", "instanceType": "g5.xlarge", "image": "ubuntu-24.04-cuda12" }
  }
}
```

- `enrollment` is the machine's `EnrollmentRequest` as received (enrollment-http.md).
- `tokenNote` is included; the token value is never sent (NFR-004).
- The **Test hook** action sends the same shape with a sample `enrollment` (`name: "hook-test"`, `os: "linux"`, `arch: "amd64"`, `javaVersion: "test"`). No agent is created and no token is used (FR-033).
- Timeout: 10 seconds for the whole exchange (FR-032). Redirects are followed.

## Response

Expected: `200 OK` with a JSON document:

```json
{
  "allowed": true,
  "reason": "host in CMDB, rack B4",
  "labels": ["rack-b4"]
}
```

| Field | Type | Rules |
|---|---|---|
| `allowed` | bool | required |
| `reason` | string | required when `allowed` is false; shown to the machine in the 403 message; optional otherwise |
| `labels` | array of string | optional; added to the agent's labels (FR-022); reserved labels are subject to FR-029 |

## Classification (FR-031, FR-037)

| Outcome | Result for the enrollment |
|---|---|
| `200` and valid JSON with `allowed: true` | allowed; hook labels applied |
| `200` and valid JSON with `allowed: false` | refused, 403 `hook_refused` with `reason` |
| Any other HTTP status | refusal: 403 `hook_refused`, with status and first 2 KB of body in Activity (see note below) |
| Timeout, connection failure, or unparseable body | unreachable: 503 `hook_unreachable` under the `REFUSE` policy, or allowed without hook labels under `ALLOW` |

**Note on non-200 answers**: FR-031 says that any answer other than 200 with a document is a refusal *when the hook answered*, and unreachable when the call failed. A non-200 response is therefore an answer, so it is a refusal (403), and its status and bounded body are recorded in Activity. An unparseable `200` body is unreachable (the spec's Edge Cases).

## Settings and limits

- `hookUnreachablePolicy`: `REFUSE` (default, 503) or `ALLOW` (enrollment proceeds without hook labels).
- Response body read is capped at 2 KB for Activity; larger bodies are read and discarded beyond that cap.
- Response headers are shown only in the Test hook output (FR-033) and are not persisted in Activity.
- A slow or failing hook affects only the request that called it (NFR-003).

## Test hook output (FR-033)

The Settings tab shows: the status code, the response headers, and the response body, bounded to 2 KB. Test hook does not create an agent, does not use a token, and does not write an enrollment Activity entry. It writes a `HOOK_CALLED` Activity entry marked as a test, so its result is still traceable.

## Security notes

- The URL can be any http or https destination the controller can reach (spec Assumptions). Restricting internal destinations is not in v1 and is an open risk for the security review (research R-6).
- The shared secret is stored as `Secret` and never displayed after it is saved.
