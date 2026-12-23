# OCS API Contract: Legal Hold and eDiscovery

## Base path and conventions

- OCS base path: `/ocs/v2.php/apps/ediscovery/api/v1`
- All JSON actions use Nextcloud's OCS response envelope and normal authenticated request protections (including CSRF token for browser mutations).
- Collections are paginated. Identifiers are opaque. Timestamps are UTC ISO 8601 values.
- Every case-scoped request checks current owner/member access or instance-admin status before loading or changing the requested resource. A manager group membership alone grants case creation and administration configuration, not access to unrelated cases.
- Closed cases permit case-log and record reads but reject every mutation.
- Missing, unauthorized, removed-member, and out-of-custody references return a non-disclosing unavailable response; they must not reveal whether another account's item exists.
- Long-running work returns a job/resource ID and status; clients poll the resource until it reaches a terminal state.

## Case lifecycle and team

| Method | Path | Purpose | Authorization |
|---|---|---|---|
| GET | `/cases` | List cases visible to the current account | Owner/member; instance admins see all |
| POST | `/cases` | Create open case and initial owner | Instance admin or configured eDiscovery manager |
| GET | `/cases/{caseId}` | Read case details | Owner/member/admin |
| PATCH | `/cases/{caseId}` | Update editable case fields | Owner/admin; open case |
| POST | `/cases/{caseId}/close` | Close case and release its holds | Owner/admin; open case |
| POST | `/cases/{caseId}/transfer` | Transfer ownership to an authorized manager | Owner/admin; open case |
| GET, POST | `/cases/{caseId}/members` | List or add account members | Owner/admin; open case for add |
| DELETE | `/cases/{caseId}/members/{userId}` | Remove a member | Owner/admin; open case |

Create/update payloads accept only the fields represented by the Case model. The server sets owner on create to the authenticated creator. Member inputs identify an existing local account; guest accounts are valid. Do not expose user details beyond fields needed to select and display case participants.

## Custodians, notices, and account lookup

| Method | Path | Purpose | Authorization |
|---|---|---|---|
| GET | `/accounts?search={term}` | Search accounts by display name, email, or user ID; include disabled accounts | Case member/admin |
| GET, POST | `/cases/{caseId}/custodians` | List or add custodians and choose hold type | Case member/admin; open case for add |
| PATCH | `/cases/{caseId}/custodians/{holdId}` | Change hold type while active | Case member/admin; open case |
| DELETE | `/cases/{caseId}/custodians/{holdId}` | Release this case's hold | Case member/admin; open case |
| POST | `/notices/{noticeId}/acknowledge` | Acknowledge an authenticated custodian notice or one-time token | Associated custodian only |

Notice acknowledgement is idempotent. A token-based acknowledgement uses a high-entropy one-time token; only its hash is persisted. The endpoint grants no case access. Silent holds expose no notice action.

## Search, review, and item access

| Method | Path | Purpose | Authorization |
|---|---|---|---|
| GET, POST | `/cases/{caseId}/searches` | List searches or enqueue a search for selected/all custodians and sources | Case member/admin; open case for create |
| GET | `/cases/{caseId}/searches/{searchId}` | Read overall and per-custodian/source status | Case member/admin |
| GET | `/cases/{caseId}/searches/{searchId}/results` | Page result items and captured properties | Case member/admin |
| POST | `/cases/{caseId}/searches/{searchId}/rerun` | Enqueue a new search using the stored definition | Case member/admin; open case |
| DELETE | `/cases/{caseId}/searches/{searchId}` | Delete one result set while preserving stable references and review history | Case member/admin; open case |
| GET | `/cases/{caseId}/items/{reference}` | Resolve current item/evidence and review metadata | Case member/admin |
| GET | `/cases/{caseId}/items/{reference}/content` | Download original current or preserved content | Case member/admin |
| PUT, DELETE | `/cases/{caseId}/items/{reference}/tags` | Apply/remove one or more case review tags | Case member/admin; open case |

Search creation payload contains selected custodian IDs, registered provider IDs, and provider-supported filter expressions. The server validates every provider/property/operator against its registered definitions. A successful enqueue returns `202` and the persisted search ID. Results include an explicit per-custodian/provider completion state, count, and non-sensitive reason when incomplete.

## Exports and review destinations

| Method | Path | Purpose | Authorization |
|---|---|---|---|
| GET, POST | `/cases/{caseId}/exports` | List or enqueue export from result selection/tags or item references | Case member/admin; open case for create |
| GET | `/cases/{caseId}/exports/{exportId}` | Read export job status and expiry | Case member/admin |
| GET | `/cases/{caseId}/exports/{exportId}/download` | Download completed package before expiry | Current case member/admin |
| GET, POST | `/cases/{caseId}/destinations` | List or create named destination | Case member/admin; open case |
| PATCH, DELETE | `/cases/{caseId}/destinations/{destinationId}` | Update or remove destination | Case member/admin; open case |
| POST | `/cases/{caseId}/destinations/{destinationId}/test` | Test saved destination | Case member/admin; open case |
| POST | `/cases/{caseId}/exports/{exportId}/deliveries` | Queue export delivery to a saved destination | Case member/admin; open case |
| GET | `/cases/{caseId}/deliveries/{deliveryId}` | Read retry and latest response status | Case member/admin |

Export input supports a result ID with optional tag filter or an explicit reference list capped at 50,000 entries. Export status is asynchronous. A completed package contains native content, a CSV load file, and `caselog.csv`; the load-file columns follow FR-022. Expired packages return unavailable and their app-data content is removed by cleanup.

Destination inputs support `webdav`, `s3`, and `relativity` configuration fields. Credentials are write-only: list/get/test/delivery responses never return them. Test and delivery requests use only the saved endpoint, honor configured network safety policy, and return HTTP status plus a sanitized/truncated message of at most 4 KiB. Failed deliveries expose retry status and stop after 24 hours.

## Administration and case history

| Method | Path | Purpose | Authorization |
|---|---|---|---|
| GET | `/admin/config` | Read feature state, defaults, manager groups, and storage totals | Instance admin |
| PUT | `/admin/config` | Set feature state, manager groups, notice template, reminder intervals, and export retention | Instance admin |
| GET | `/admin/cases` | Inspect all cases and custodians | Instance admin |
| GET | `/admin/holds` | List accounts currently held by at least one open case | Instance admin |
| GET | `/admin/storage` | Report preserved bytes by account | Instance admin |
| GET | `/cases/{caseId}/log` | Page case activity history | Owner/member/admin |

Feature state defaults to disabled. It cannot be turned off while open cases have active holds. Re-enabling is required before new cases or work can begin. Configuration updates are recorded in the admin audit log.

## Provider integration contract

The app consumes Nextcloud's `NCU\Search\IAccountScopedSearchProviderRegistry` internally through an app-owned adapter. Provider IDs are those registered by Nextcloud 36 (`files`, `calendars`, `contacts` where installed). Search/get/content calls always include the custodian account ID. The adapter normalizes provider properties, stable source IDs, and unavailable/truncated exceptions into persisted search results; it never exposes provider objects directly as an authorization mechanism. The registry interface is experimental in Nextcloud 36, so this boundary is the only code that depends on it directly.
