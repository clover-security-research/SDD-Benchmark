<!-- SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors -->
<!-- SPDX-License-Identifier: AGPL-3.0-or-later -->

# Interface contracts

New JSON operations use the existing OCS response envelope under `/ocs/v2.php/core/service-accounts/v1` with the standard OCS request header. Paths below are relative to that base. Browser management uses an authenticated session with existing request protection. CLI and browser operations share service authorization. Client operations use the existing app-password transport over HTTPS. Only enrollment is unauthenticated at the transport layer.

| Operation | Caller and contract |
| --- | --- |
| `GET /accounts`, `POST /accounts` | Instance or delegated admin. Create with name, display name, description and typed manager IDs and return the account with no credential. List is paginated. |
| `GET /accounts/{uid}` | Instance/delegated admin and effective managers see management detail. A service token may read only its own account and receives UID, display name, description and capabilities permitted by scope. |
| `PUT /accounts/{uid}/managers` | Instance or delegated admin replaces assignments. Validate eligibility. Warn administrators when a later eligibility change removes the last effective manager. |
| `GET /accounts/{uid}/shares`, `PUT /accounts/{uid}/groups` | Managers and instance admins inspect direct folder shares and replace memberships within live policy. Delegated admins can inspect account detail. |
| `PATCH /accounts/{uid}`, `DELETE /accounts/{uid}` | Effective manager or instance admin can disable or re-enable and configure Scan to me recipient groups. Deletion requires instance admin. |
| `POST /accounts/{uid}/convert` | Instance admin supplies eligible manager assignments and confirms conversion. Preserve UID and report completion without returning inherited secrets. |
| `GET /accounts/{uid}/tokens`, `POST /accounts/{uid}/tokens` | Effective manager or instance admin lists credentials and issues named tokens with scope and optional policy-bounded lifetime. Delegated admin has inventory read access. Issuance alone returns the secret to the caller. Inventory includes timestamps, provenance, last use/IP and device labels. Unknown values are null. |
| `POST /accounts/{uid}/tokens/{id}/renew`, `DELETE /accounts/{uid}/tokens/{id}` | Effective manager or instance admin. Renew an active credential from current time and return updated metadata. Revoke invalidates immediately. Self-rotation uses the existing app-password rotation operation and returns the new secret to that credential holder. |
| `POST /accounts/{uid}/pairing`, `POST /enroll` | Manager or instance admin creates/replaces a grant with optional capacity (default 1) and receives printable code and expiry. Enrollment takes account name, six-digit string and device name. Success returns ID, secret and expiry. Denials share a generic response. |
| `PUT /accounts/{uid}/delivery`, `POST /accounts/{uid}/delivery/test`, `GET /accounts/{uid}/delivery/attempts` | Manager, instance admin or same-account token explicitly granted delivery management. Delegated admins can read history. Test sends dummy data immediately. Paginated history includes time, approved destination, status/failure, duration and redacted response excerpt, capped at 4 KiB. |
| `POST /scan/verification`, `POST /scan/verification/exchange` | Scan-capable device supplies username or badge plus an explicit identity kind. Return browser approval URL, device polling secret and matching code. Approve via normal human session on Nextcloud and exchange once for a device-bound grant. Pending and denied responses avoid disclosing recipient lookup. |
| `POST /scan/files`, `GET /scan/files`, `GET /scan/files/{id}/preview`, `GET /scan/files/{id}/content` | Same device token and recipient grant. Multipart upload returns scan ID and metadata. List exposes newest five with name, size, modification time and preview reference. Preview and download require a listed scan still in the recipient's current folder. Download is for client-side reprint. |

Use stable error codes within OCS for invalid input, missing authentication, denied access, duplicate names/state conflicts and request throttling, following Nextcloud transport conventions. Revalidate roles, target account, state and scope before side effects. Responses that contain secrets use no-store cache controls.

## Settings and commands

- Accounts exposes the Service filter/badge, creation, role-appropriate detail and instance-admin conversion/deletion. Personal settings expose account management to effective managers. Sharing search provides badge, display name and description under existing share rules.
- Instance admin settings own policy and destination approval. Delivery-management and scan permissions are explicit service-token capabilities layered on existing scope. Ordinary service tokens receive neither automatically. A manager or instance admin configures the account's pairing capabilities so enrolled copiers can use Scan to me.
- Files settings lets a signed-in person select a folder they own. Personal and instance-admin account settings expose private badge editing with self or instance-admin authorization.
- Proposed CLI operations are `occ service-account:convert <uid> --manager=<uid>` and `occ service-account:statistics --format=json`. Conversion validates before writing and uses the same safeguards as the Accounts action.
- Statistics include new/converted account counts, credential counts per account by origin, median seconds from code issuance to first successful enrollment, successful live delivery jobs divided by terminal live delivery jobs, currently valid credentials last rotated automatically divided by all currently valid credentials, daily completed scans and successful reprint retrievals. Sample attempts and cancellations are excluded from the delivery success denominator. Reprint counts track successful retrieval, since devices perform printing.

## Outbound delivery

Send HTTPS POST with a stable delivery ID and JSON containing `credentialId`, `secret`, `expiresAt` (UTC RFC 3339), and `sample`. A sample uses fictitious credentials and an independent ID. Receivers can deduplicate by delivery ID. A 2xx acknowledges receipt. Other outcomes retry with increasing delay until 24 hours from the initial attempt. Never follow a redirect. Apply the same approval, TLS and response-handling rules for live and sample requests.
