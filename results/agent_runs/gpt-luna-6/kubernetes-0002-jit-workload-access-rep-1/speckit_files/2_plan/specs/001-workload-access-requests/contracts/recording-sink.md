# Recording and Notification Sink Contract

Kubernetes has no durable blob store for large session recordings. The alpha API server therefore uses an operator-configured HTTPS sink. This contract describes the minimum service Kubernetes needs; the sink service and its storage backend are external to this repository. The API server authenticates with mutual TLS. Sink URLs must use HTTPS, and credentials and payloads must not be written to Kubernetes audit events or application logs.

## Recording service

The base URL and client certificate/key/CA are configured on every API server. Required operations:

| Method and path | Request/response | Semantics |
|---|---|---|
| `GET /healthz` | `200` when storage can accept, read, and delete recordings | Readiness check. API servers fail closed for new sessions when unhealthy. |
| `POST /v1/recordings` | JSON metadata `{sessionUID, requestUID, format, createdAt}`; `201` returns `{recordingID}` | Reserves a unique recording before admitting a stream. |
| `PUT /v1/recordings/{recordingID}/content` | Streaming NDJSON frames; `200` after complete, durable ingest | Accepts ordered event frames with timestamp, stream kind, and base64 payload. Stream kinds include `stdin`, `stdout`, `stderr`, and `resize`. Server failure or an interrupted response means the recording is incomplete and the Kubernetes stream must close. |
| `POST /v1/recordings/{recordingID}/finalize` | JSON `{endedAt, bytes, sha256, result}`; `200` | Marks a recording replayable only after the sink confirms durable storage and digest. Failed/partial recordings remain unavailable for replay and are eligible for deletion. |
| `GET /v1/recordings/{recordingID}/content` | Streaming the stored NDJSON frames | Used only through the Kubernetes request-scoped replay endpoint; API server authorizes the reader before fetching. |
| `DELETE /v1/recordings/{recordingID}` | `204` when removed; repeated deletion is idempotent | Called by retention cleanup after the configured period. |

Each frame has `{timeUnixNano, stream, data}`. `data` is base64 encoded bytes. Frames are persisted in order and replayed using timestamps. The sink must not return success from finalize until content is durable and integrity metadata has been checked. It must enforce retention cleanup requests, idempotent creation by session UID, and authorization of API-server clients. The API server streams data with bounded buffering; it does not buffer a complete session in memory.

Port-forward sessions do not send application payload through this contract. Kubernetes stores their start/end times, ports, and byte counts in session metadata.

## Kubernetes server configuration

The control-plane implementation exposes these settings:

- `--workload-access-recording-sink-url`: required when the feature gate is enabled.
- `--workload-access-recording-sink-ca-file`, `--workload-access-recording-sink-client-cert-file`, and `--workload-access-recording-sink-client-key-file`: trust and client identity for mTLS.
- `--workload-access-recording-retention`: duration after request end, default `720h` (30 days).
- `--workload-access-notification-webhook-url`: optional lifecycle event destination; configured with the sink's mTLS trust/client identity.

Invalid configuration prevents the API server from reporting the feature ready. Sink unavailability returns `503 Service Unavailable` before session admission. If the content stream fails after admission, Kubernetes closes the client/kubelet stream, records a failed session, and does not expose the partial recording as replayable.

## Notification webhook

The optional endpoint receives `POST /v1/events` with JSON containing event UID, request UID/name/namespace, event type/time, actor UID/name when applicable, and sanitized transition fields. It receives no credential or terminal content. A `2xx` acknowledges delivery. Non-`2xx` responses are retried with bounded exponential backoff from persisted event state; failed delivery never changes an access decision. Sev1 escalation is an ordinary `Escalated` event with a ten-minute due time and is never an approval.
