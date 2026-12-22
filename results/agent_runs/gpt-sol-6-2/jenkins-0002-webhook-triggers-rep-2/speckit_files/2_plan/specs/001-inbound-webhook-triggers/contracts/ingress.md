# Sender Ingress Contract

POST `/webhook/<hook-id>/` relative to the Jenkins context path. Submit a UTF-8 JSON object with `Content-Type: application/json`. GitHub additionally accepts `application/x-www-form-urlencoded` with one `payload` field containing the JSON object. For HMAC presets sign the original transmitted body bytes, including form encoding where applicable. The signature is a `sha256=` prefix followed by the hexadecimal HMAC-SHA256. The GitLab token is sent directly in its header.

| Preset | Credential header | Event | Provider ID | Ref selector |
| --- | --- | --- | --- | --- |
| GitHub | X-Hub-Signature-256 | X-GitHub-Event | X-GitHub-Delivery | `$.ref` |
| GitLab | X-Gitlab-Token | X-Gitlab-Event | X-Gitlab-Event-UUID | `$.object_attributes.target_branch` |
| Bitbucket Cloud | X-Hub-Signature | X-Event-Key | X-Request-UUID | `$.push.changes[0].new.name` |
| Generic | X-Jenkins-Signature | Body `event`, default `trigger` | X-Jenkins-Delivery | `$.ref` |

| HTTP status | Meaning |
| --- | --- |
| 202 | Durably accepted, duplicate, or authenticated and disabled. JSON body `{"delivery":"<id>"}`. Read job history for the result. |
| 400 | Authenticated input is malformed or required metadata is missing or invalid. |
| 403 | A known hook failed authentication, including disabled hooks. |
| 404 | Unknown hook or globally disabled feature. |
| 405 | Method other than POST. |
| 413 | Request body exceeds 5 MiB. |
| 415 | Unsupported content type. |
| 503 | Admission capacity or storage is temporarily unavailable. Retry using the same provider ID. |

Missing provider IDs generate independent IDs. A supplied ID must be a bounded nonblank string without control characters. A duplicate returns the same provider ID and records a separate attempt. Filtering and scheduling occur asynchronously. The hook's ref glob matches the full extracted ref, using a case-sensitive wildcard match. A missing ref fails a configured glob. An empty event list matches any supported incoming event.

Mappings support `$`, dot fields, quoted bracket fields, and nonnegative bracket array indices. Scalar results become strings. Objects and arrays use compact JSON. Missing or null values preserve job defaults. Oversized mapped values are invalid for affected targets. The last query value for a key overrides the mapping. Reserve `callback_url` for callback selection.
