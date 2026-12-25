<!-- SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors -->
<!-- SPDX-License-Identifier: AGPL-3.0-or-later -->

# Files interfaces

## Signed-in Files API

Use JSON under the proposed Files app route prefix `/index.php/apps/files/api/v1`, generated through Nextcloud's URL generator. Require authenticated sessions or supported authenticated integration requests, normal CSRF protection for session writes and effective Upload for every folder action. Scope child IDs to their folder. Deny public share tokens even on file-drop shares. Return 403 for denied actions, 404 for invisible resources, 400 for invalid input and 409 for stale revision or name conflicts. Never return secret values in feed representations.

| Method and relative path | Input | Success |
|---|---|---|
| POST /folders/{id}/link-preview | URL and optional source sign-in. Validate destination before metadata lookup. | 200 with suggested name (Content-Disposition, then final URL path segment), host and optional size. A null suggestion requires manual input. |
| POST /folders/{id}/imports | URL, optional valid name, optional sign-in. Revalidate preview inputs. | 202 with run ID. |
| GET /folders/{id}/imports/{runId} | Requester's run in this folder. | 200 with state, actual bytes, optional total, final file ID or localized failure. |
| GET /folders/{id}/feeds | Folder-scoped query. | 200 with current capabilities and feed summaries. |
| POST /folders/{id}/feeds | URL, name, schedule, optional auth and signing configuration. | 201 with summary and first queued run ID. |
| PATCH /folders/{id}/feeds/{feedId} | Expected revision and changed fields. Validate URL even when retaining credentials. | 200 with updated summary. |
| POST /folders/{id}/feeds/{feedId}/{action} | Action is pause, resume or run. | 200 with new state for pause/resume, 202 with run ID for run. |
| DELETE /folders/{id}/feeds/{feedId} | Current revision. | 204. File survives. |

A summary exposes ID, revision, name, source host, creator, schedule and zone, last time/result/size, next due if applicable, state/reason, sign-in type and signing-configured flag. Eligible members can copy the private URL only for trigger-only feeds. Treat the copy response as sensitive and disable caching. Edit accepts a replacement URL. Never prefill a secret-bearing URL. Empty credential fields retain saved values on the same origin. An explicit clear removes them. On origin changes clear old credentials unless explicitly replaced. Never forward them across origins. Use ordinary Files validation for every name.

## Private trigger

`POST /index.php/apps/files/feeds/trigger/{capability}` accepts an empty body or a JSON object containing only optional string fields `url` and `name`. Overrides expire with that run. The saved name applies again next run. Require an active trigger-only feed, enabled switches and eligible creator. Admission checks use a shared rolling limit of 30 calls per minute for a resolved feed. When signing is enabled compare `X-Nextcloud-Signature` with `sha256=` plus the lowercase hexadecimal HMAC-SHA256 of the exact raw bytes, including an empty body. Verify before parsing/enqueueing. Queue once per admitted request and return a plain JSON response.

| Status | Meaning |
|---|---|
| 202 | Exactly `{"run":"queued"}`. |
| 400 | Invalid input, name or destination. |
| 401 | Missing or incorrect required signature. |
| 404 | Missing, paused, disabled or non-trigger feed. |
| 429 | Per-feed rate exceeded. |

No error queues work. Suppress capability-bearing paths in access logs, proxy logs, traces and error reports. Redact URL userinfo, query values and sensitive path material from audit records. Log a safe origin plus vetted path information where available. Reject embedded URL credentials and use dedicated sign-in fields.

## Files and administration

Expose New → Add from link for signed-in writable folder contexts. Offer Keep this up to date only where recurring feeds are enabled and supported. Show a requester-scoped progress placeholder outside the Files namespace. Reconcile terminal progress with the ordinary file listing and notify success/failure after navigation. Share actions and capability checks with standalone sidebars, Smart Picker and reference widgets when a writable folder is selected. Suppress import and feed controls in public pages. The Feeds tab shows only that folder's feeds, all member actions and takeover consequences. Use “Saved — leave empty to keep” for protected edit fields.

Admin settings → Files validates master and feeds switches (both default on), internal hosts (empty by default), maximum size (2 GB, 1 MB–50 GB), daily bytes (10 GB, zero unlimited) and minimum interval (one hour, up to one week). Use binary byte multiples consistently in UI and worker. Match exact canonical hostnames or wildcard subdomains on label boundaries, one pattern per line. Enforce HTTP(S), TLS verification, actual destination checks and up to five redirects on previews and transfers. Pin authorized addresses. Where a proxy resolves the final host, require equivalent enforceable destination restrictions or refuse the request. Return “This address can't be reached from Nextcloud” on policy denial.

## Events

Publish actor-attributed Activity for one-off publication, feed create/edit/pause/resume/delete and file changes. Include feed, file and creator references and a member-visible run outcome. Recheck visibility when rendering. Notify the responsible creator on failure and budget skip, folder members on access-loss pause, and creator plus folder owner on failure-threshold pause. Audit changes by actor and field name, including “sign-in changed”. Record every run's nullable feed ID, safely redacted source, bytes, result, method and manual actor or trusted trigger IP. Telemetry requires explicit opt-in and contains aggregate links, feed counts by schedule, daily run count, median size, unchanged share and the SC-005 repeat-upload rate.
