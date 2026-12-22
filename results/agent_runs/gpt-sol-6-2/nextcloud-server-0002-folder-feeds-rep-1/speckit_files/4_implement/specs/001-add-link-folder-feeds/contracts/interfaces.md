<!--
  - SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors
  - SPDX-License-Identifier: AGPL-3.0-or-later
-->

# Files and Trigger Contracts

## Authenticated Files API

Use the Files OCS controller conventions and a versioned route namespace under `/ocs/v2.php/apps/files/api/v1`. The table lists HTTP status and response semantics. Use the standard OCS envelope. Require authenticated Files access and normal request protections. Resolve folder IDs in the requesting member's current scope before any inspection, submission or read. Use the folder's canonical identity internally.

| Route | Request | Response |
| --- | --- | --- |
| POST /folders/{folderId}/link-inspection | Source URL, optional sign-in | 200 with safe suggested filename and source host, or a policy/authentication/metadata error |
| POST /folders/{folderId}/link-imports | Source URL, optional filename and sign-in | 202 with run ID and pending state |
| GET /folders/{folderId}/link-imports/{runId} | Import requester only | 200 with pending/running/result and safe error code or final node ID and filename |
| GET /folders/{folderId}/feeds | Current Upload permission | 200 with feed summaries |
| POST /folders/{folderId}/feeds | Display name, URL, filename, schedule and optional sign-in and signing secret | 201 with feed summary and initial run ID |
| PATCH /folders/{folderId}/feeds/{feedId} | Changed fields and known revision | 200 with updated summary |
| POST /folders/{folderId}/feeds/{feedId}/pause or /resume | Known revision | 200 with updated summary |
| POST /folders/{folderId}/feeds/{feedId}/runs | No overrides | 202 with run ID |
| POST /folders/{folderId}/feeds/{feedId}/trigger-rotation | Known revision | 200 with replacement trigger URL |
| DELETE /folders/{folderId}/feeds/{feedId} | Known revision | 204 |

Feed summaries include ID, revision, display name, source host, configured filename, schedule and time zone, creator, state and pause reason, last run time/result/size, next run and applicable copyable trigger URL. Return only a presence indicator for source sign-in and signing secret. Editable source information must exclude embedded credentials and secret query values from read responses. Allow members to replace the entire URL, including editing the path for a known source. Keep, replace or clear source sign-in explicitly. Reject origin changes that retain saved sign-in. Accept no sign-in, basic username/password or bearer token. Validate names with the Files filename validator and fall back to a safe generated name when no explicit filename was supplied. Use private, no-store responses for status and management data.

Use 400 for invalid input, 401 for unauthenticated requests, 403 for current permission failures, 404 for unavailable or mismatched resources, and 409 for stale revisions or state conflicts. Return localized actionable error codes in Files. An asynchronous failure clears the pending row and notifies the requester. A successful import replaces the pending row through the regular list refresh. The folder tab uses current capabilities and permissions to offer only available actions.

## External trigger

`POST /index.php/apps/files/feeds/trigger/{token}` accepts an empty body or a JSON object of up to 16 KiB containing optional string members `url` and `filename`. Reject unknown keys. Authorization is the opaque, high-entropy capability token. Where configured, require `X-Nextcloud-Feed-Signature: sha256=<hex>` with HMAC-SHA256 over the exact request body bytes, including a zero-length body. Compare in constant time. A successful signature is valid for that raw body until secret or token rotation. Keep trigger tokens out of app logs and redact the route at ingress. Require HTTPS for externally supplied trigger URLs.

After capability and signature verification, admit through the per-feed rolling limit. Recheck feed eligibility and validate same-origin override, filename and current address policy before enqueue. Resolve and enforce the address policy again during execution. Responses are JSON with a stable code and no secret or reflected input.

| Status | Code | Meaning |
| --- | --- | --- |
| 202 | queued | Durable run accepted, returns run ID |
| 401 | unauthorized | Unknown/rotated capability or missing/invalid required signature |
| 409 | unavailable | Authorized but paused, disabled or otherwise ineligible |
| 400 | invalid_input | Invalid body, URL, filename or override policy |
| 429 | rate_limited | Admission would exceed 30 per feed in the trailing minute. Include Retry-After. |

## Administrator and reporting surfaces

Use the Files administration form for master and feed switches, approved internal hosts, maximum bytes, daily budget and minimum scheduled interval. Defaults are enabled/enabled, empty list, 2 GB, 10 GB and one hour. Use decimal MB and GB for the 1 MB to 50 GB input range and allow zero for unlimited daily budget. Accept schedule minima from one hour to one week. Display policy-blocked schedules until edited. Configuration failures leave effective settings intact.

Show folder Activity entries for import, feed changes, run outcomes and updates with initiating member or attributed creator as appropriate. Admin audit records setting and feed changes and one terminal record per run with run/feed identity, redacted source, actual bytes, outcome, initiation method and manual actor or trusted caller IP. Notifications link to the imported file, current folder or feed as applicable and include actionable failure, pause or budget reasons. Notifications, audit, and telemetry payloads omit source credentials, signing secrets and trigger URLs.
