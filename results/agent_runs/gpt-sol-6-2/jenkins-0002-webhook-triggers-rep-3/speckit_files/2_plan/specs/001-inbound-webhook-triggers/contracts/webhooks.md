# Webhook Interfaces

Paths are relative to the Jenkins context root. Use Jenkins' standard nested job URL for jobs inside folders.

## Inbound delivery

`POST /webhook/<hook-id>/` requires proof of the hook secret. The route accepts JSON objects, plus GitHub form-encoded requests with a single JSON `payload` field. HMAC validation covers the raw HTTP body.

| Preset | Authentication | Event | External delivery ID |
|---|---|---|---|
| GitHub | X-Hub-Signature-256 | X-GitHub-Event | X-GitHub-Delivery |
| GitLab | X-Gitlab-Token | X-Gitlab-Event | X-Gitlab-Event-UUID |
| Bitbucket Cloud | X-Hub-Signature | X-Event-Key | X-Request-UUID |
| Generic | X-Jenkins-Signature | JSON event, defaults to trigger | X-Jenkins-Delivery |

HMAC headers use `sha256=<hex>` with HMAC-SHA256. Generate an ID if the preset header is missing. Compare credentials in constant time. Evaluate unknown hooks before authentication, and authenticate before payload or enabled-state classification. Return an authenticated duplicate's original delivery ID and record its separate attempt.

| Status | Result |
|---|---|
| 202 | JSON `{"deliveryId":"…"}` after durable acceptance, including disabled and duplicate attempts |
| 400 | Authenticated malformed payload within the body limit |
| 403 | Known hook with invalid authentication |
| 404 | Unknown hook or globally disabled ingress |
| 413 | Authenticated body exceeds 5 MiB |
| 503 | Intake capacity or durable storage unavailable. Include Retry-After when available. |

Event and ref paths follow FR-007 and FR-012–013 in the [specification](../spec.md). Ref extraction for Bitbucket pull requests uses `$.pullrequest.source.branch.name`. Empty event sets match all events. A configured ref glob fails on absent refs. Selectors support root, properties, quoted properties and nonnegative numeric array indices. Use compact JSON for structured values and truncate to 4 KiB at a UTF-8 boundary. Last query value wins and overrides mapping. Bind only declared valid job inputs and apply ordinary defaults. Reserve `callback_url` for callback selection.

## Job management

- Item/Read exposes the Webhooks action and `GET /job/<name>/webhooks/api/json`. Return safe hook metadata including ID, URL, name, preset, owner and enabled state. Exclude secret material.
- Item/Read exposes `GET /job/<name>/webhooks/<hook-id>/deliveries/api/json?depth=1`. Return the visible attempts, safe request fields, mapped parameters, target outcomes, readable build references and callback diagnostics. Apply the same projection in UI and API. Mask credentials, signatures, cookies and sensitive fields. Omit replay inputs.
- Item/Configure governs creation, update, enablement, secret replacement, transfer to the current user, conversion and deletion. Mutations use POST with normal Jenkins CSRF rules. Issue the new secret once. Audit each configuration change by actor and time.
- `POST /job/<name>/webhooks/<hook-id>/deliveries/<attempt-id>/redeliver` requires Item/Read and Item/Build on the primary job and a retained authenticated original. Return 202 and the new delivery ID `<original>-r<n>`. Rejected, duplicate and replay rows are ineligible. Assign target access using current permissions of both owner and requester. A disabled hook can record the replay as disabled.
- CLI commands are `list-webhooks <job>`, `create-webhook <job> --preset <preset> --name <name>`, `delete-webhook <job> <hook-id>` and `redeliver-webhook <job> <delivery-id> [--hook <hook-id>]`. Apply the UI permissions and fail ambiguous replay lookups unless hook-qualified. Creation prints the secret once. List output omits it.
- The global feature switch suppresses navigation and disables operations. Controller settings require Overall/Administer. XML-backed operations use the protected Jenkins Secret representation and normal job authorization.

## Callback

POST JSON with `hook` (UUID), `delivery` (external ID), `builds` (entries with `job`, `number`, `result`, `url`) and `result` (worst Jenkins Result). Resolve destination in query, mapped field, hook default order. Check approval at every hop and preserve POST on approved redirects. Use Jenkins proxy settings. Apply the configured timeout and up to three retries after the initial request for connection failures or 5xx. The `hook` and `delivery` pair identifies the logical notification across transport retries.
