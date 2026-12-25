# Delivery contract

POST the original JSON bytes to the source's single generated URL, `/api/change-events/ingest/{uid}/{capability}`. All setup guides use this URL. The random, independently replaceable capability is confidential. Suppress the path at application and ingress access logs, traces and error reporting. Show the URL only to authorized owning-org source managers over TLS. Replacing the capability immediately invalidates the previous URL for all tools.

Resolve the source and capability, then return 410 for a disabled or retained deleted source. Unknown or invalid capability returns 404. Read a bounded body once. Choose the first matching row. A failed credential check returns 401 and ends processing.

| Format selector, in priority order | Authentication | Supported mapping |
|---|---|---|
| X-GitHub-Event present | Verify X-Hub-Signature-256 using HMAC-SHA256 on original bytes | deployment → deploy.started. deployment_status maps in_progress, success and failure/error to started, finished and failed. Use deployment.id. Default-branch push → config.change. Published release → custom. |
| X-Gitlab-Event present | Constant-time check of X-Gitlab-Token | Deployment Hook uses deployment_id and lifecycle status (running, success, failed). Default-branch Push Hook → config.change. Release Hook → custom. |
| Argo CD notifications user-agent prefix or top-level app object | Verified confidential URL | Template includes trigger, app.metadata.name and sync revision. on-sync-running → started, on-sync-failed → failed, on-sync-succeeded and on-deployed → finished. Encode name and revision as a collision-free pair. |
| Otherwise Generic | X-Change-Timestamp is Unix seconds within ±300 seconds. X-Change-Signature is sha256= followed by lowercase hex HMAC-SHA256 of ASCII timestamp, a literal period and the original bytes. | Required kind and message, optional deploymentId, time (RFC3339), labels (string map), commits (repository and revision), links (title and URL). |

Use current signing secret or the immediately previous one while server time is strictly before rotation plus 24 hours. Validate supported kinds against the seven values in FR-007. Validate types, bounded lengths, usable HTTP(S) links and reserved tag names. Missing IDs permit markers. Use receipt time if time is absent. Unsupported authenticated triggers, non-default pushes and workflow_run return 202 with `{"result":"ignored"}`. Malformed supported payloads return 400, oversized bodies 413, admission throttling 429 with Retry-After and unavailable durable storage 503. None enqueue work. Successful commit returns 202 with `{"eventId":"…","result":"accepted"}`. Retries within processing retain that ID across all destinations.

Test delivery generates a signed, labeled sample and submits it to this endpoint. For replay return original bytes separately from the pretty JSON view, include only format-selecting headers, and have the command read the current URL and signing credentials locally. Compute a fresh Generic timestamp and signature. Encode the body losslessly for shell transport and never interpolate payload text as shell code.
