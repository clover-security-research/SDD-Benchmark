# OCS API Contract: Legal Hold and eDiscovery

This contract defines the app's authenticated OCS API surface. Exact OCS envelope fields follow the Nextcloud OCS response convention; JSON is the canonical format for app clients. Routes are versioned under `/ocs/v2.php/apps/legalhold/api/v1`. Every route requires an authenticated Nextcloud session or supported OCS token. Authorization is checked server-side before case metadata, search results, preserved content, or export files are resolved.

## Common behavior

- Responses use the standard OCS envelope and HTTP status conventions. Long-running operations return an operation resource with its ID and current state; clients poll that resource.
- IDs are opaque. An item reference identifies a source, custodian account, and source-native item ID but does not grant access by itself.
- Case resources are visible to the owner, case members, and instance administrators. Unrelated users receive the same not-found response for absent and unauthorized case IDs.
- Owner-only operations are membership changes, ownership transfer, case closure, and eligible empty-case deletion. Case members may perform case work. Administrators may oversee all cases and use administrative settings.
- Closed cases are read-only. Invalid or inaccessible export item references are reported without returning protected item metadata.
- Destination tests and deliveries return a response status and a bounded response summary of no more than 4 KB; secrets are never returned.
- Errors use stable app error codes: `case_not_found`, `forbidden`, `case_closed`, `invalid_request`, `invalid_reference`, `source_unavailable`, `operation_not_ready`, `destination_error`, and `deletion_refused`.

## Resources and operations

| Method | Resource | Access | Contract |
| --- | --- | --- | --- |
| `GET`, `POST` | `/cases` | Authenticated; create requires eDiscovery manager/admin | List only cases visible to the caller; create a case with name, matter number, description, and default hold type. Creator becomes owner. |
| `GET`, `PATCH`, `DELETE` | `/cases/{caseId}` | Case team; mutation owner/admin | Read or update case details. Deletion succeeds only when no custodians, searches, exports, or deliveries exist. |
| `PUT`, `DELETE` | `/cases/{caseId}/members/{accountId}` | Owner/admin | Add or remove an on-instance account, including guest accounts. |
| `POST` | `/cases/{caseId}/ownership` | Owner/admin | Transfer ownership to an eDiscovery manager. |
| `GET` | `/accounts/search` | Case team | Find enabled or disabled account identities by display name, email, or account ID; return only identity fields needed for selection. |
| `GET`, `POST` | `/cases/{caseId}/custodians` | Case team | List holds or add a custodian with optional per-custodian hold type. Add activates preservation immediately. |
| `PATCH`, `DELETE` | `/cases/{caseId}/custodians/{custodianId}` | Case team | Change hold type or release this case's hold. Return notice state without exposing another case's hold. |
| `POST` | `/cases/{caseId}/custodians/{custodianId}/acknowledgement` | Held custodian, notified hold only | Acknowledge the notice. Silent holds do not expose this operation. |
| `POST`, `GET` | `/cases/{caseId}/searches` | Case team | Start an asynchronous search or list saved searches. Request includes selected custodians, sources, and source-supported filters. |
| `GET`, `DELETE` | `/cases/{caseId}/searches/{searchId}` | Case team | Read state or delete the result set, subject to audit retention rules. |
| `POST` | `/cases/{caseId}/searches/{searchId}/rerun` | Case team | Queue a new search using the saved query. |
| `GET` | `/cases/{caseId}/searches/{searchId}/results` | Case team | Return paginated snapshots and per-custodian completeness/status reasons. |
| `GET` | `/cases/{caseId}/items/{itemReference}` | Case team | Resolve current state, available details, file versions/sharing, and this case's review tags. Resolve held deleted file content through the preservation service. |
| `GET` | `/cases/{caseId}/items/{itemReference}/download` | Case team | Stream the authorized original/current or preserved native item. Append an item-download case log entry. |
| `PUT`, `DELETE` | `/cases/{caseId}/items/{itemReference}/tags/{tag}` | Case team | Apply or remove a standard or case-defined review tag for this case only. |
| `POST`, `GET` | `/cases/{caseId}/exports` | Case team | Queue an export from a result set or up to 50,000 item references; list export status. Optional tag filter supported. |
| `GET`, `DELETE` | `/cases/{caseId}/exports/{exportId}` | Case team | Read status or delete an export package subject to active delivery state and audit requirements. |
| `GET` | `/cases/{caseId}/exports/{exportId}/download` | Case team | Download a completed, unexpired package containing native items, load-file CSV, and case-log CSV. |
| `GET`, `POST` | `/cases/{caseId}/destinations` | Case team | List or configure a WebDAV, S3-compatible, or Relativity destination. Credentials are write-only. |
| `POST` | `/cases/{caseId}/destinations/{destinationId}/test` | Case team | Test connectivity and return status plus at most 4 KB response summary. |
| `POST`, `GET` | `/cases/{caseId}/exports/{exportId}/deliveries` | Case team | Queue delivery to a configured destination or inspect delivery history and retry status. |
| `GET` | `/cases/{caseId}/log` | Case team/admin | Return paginated case log entries; closed case logs remain readable. |
| `GET`, `PATCH` | `/admin/settings` | Instance administrator | Read or update default hold type, notice template, reminder intervals, export retention, and destination policy. |
| `GET` | `/admin/cases`, `/admin/holds`, `/admin/usage` | Instance administrator | Inspect all cases, custodians/active holds, and per-account preserved storage usage. |

## Asynchronous operation states

- Search: `queued`, `running`, `completed`, `completed_with_errors`, or `failed`. Result resources include complete/incomplete/unavailable/truncated custodian status and a bounded reason.
- Export: `queued`, `running`, `completed`, `completed_with_errors`, `failed`, or `expired`. A completed package is retained for configured duration.
- Delivery: `queued`, `running`, `retrying`, `succeeded`, or `failed`. Failed attempts retry with backoff for at most 24 hours.

## Export load-file fields

The CSV has one row per successfully exported item and includes item reference, custodian, source, path, original name, size, SHA-256 checksum, created date, modified date, and review tags. A separate CSV in the package contains the case log. Invalid/inaccessible item references are reported in export outcomes without disclosing protected metadata.
