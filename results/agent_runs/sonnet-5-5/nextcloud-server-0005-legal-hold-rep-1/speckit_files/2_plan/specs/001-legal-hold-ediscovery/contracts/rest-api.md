# Contract: REST API (OCS, `/ocs/v2.php/apps/legal_hold/api/v1`)

All endpoints require authentication and CSRF/OCS headers. Every endpoint runs `CaseAccess` first. A caller who cannot see a case gets the same `404` as for a missing case. A closed case returns `409` for mutating calls. Mutations append to the case log. Bodies are JSON. Free text is plain text, with limits: name 255, matter 64, description and notice 4,000.

Role legend: **M** = eDiscovery manager or admin (create), **O** = owner or admin, **T** = any case team member (owner, member, admin).

| Method and path | Role | Purpose (FR) |
|---|---|---|
| `POST /cases` | M | Create case (FR-001/002). Body: `name`, `matterNumber`, `description`, `defaultHoldType`, `noticeText`. |
| `GET /cases` | any | Cases visible to caller (FR-005). |
| `GET /cases/{id}` | T | Case detail. |
| `POST /cases/{id}/close`, `DELETE /cases/{id}`, `POST /cases/{id}/handover` | O | Close, delete, hand over (FR-003). Handover target must be a manager. |
| `GET/POST/DELETE /cases/{id}/members[/{uid}]` | O (write) / T (read) | Case team. |
| `GET /accounts/search?query=` | T | Custodian picker, includes disabled accounts (FR-006). |
| `GET/POST /cases/{id}/custodians`, `PATCH/DELETE …/{uid}` | T | Add, change hold type, release (FR-007, 013). |
| `POST /cases/{id}/custodians/{uid}/acknowledge` | custodian | Acknowledge notice. It requires being that custodian and works while the case is open. |
| `GET /cases/{id}/search-sources` | T | Installed providers and filter definitions (FR-017). |
| `POST /cases/{id}/searches`, `GET …/{sid}`, `POST …/{sid}/rerun`, `DELETE …/{sid}` | T | Searches (FR-017–019). |
| `GET /cases/{id}/searches/{sid}/results?cursor=` | T | Items grouped by custodian, with incomplete flags. |
| `GET /cases/{id}/items/{itemRef}` | T | Item detail JSON (FR-021/022). |
| `GET /cases/{id}/items/{itemRef}/download` | T | Original (FR-023). |
| `GET/POST/DELETE /cases/{id}/tag-defs` and `PUT/DELETE /cases/{id}/items/{itemRef}/tags/{tag}` | T | Review tags (FR-024). |
| `POST /cases/{id}/exports`, `GET …`, `GET …/{eid}`, `GET …/{eid}/download`, `GET …/{eid}/report` | T | Exports (FR-025–027). Body: `{source: resultSet\|refs, searchId?, tag?, refs?: string[]}`. More than 50,000 refs gives `400`. |
| `GET/POST/PUT/DELETE /cases/{id}/destinations[/{did}]`, `POST …/{did}/test` | T | Destinations. Credentials are write-only (FR-028/030). |
| `POST /cases/{id}/exports/{eid}/deliveries`, `GET …` | T | Deliveries (FR-031). |
| `GET /cases/{id}/log` | T | Case log (FR-032). |

Web pages (non-OCS): `GET /apps/legal_hold/cases/{caseId}/items/{itemRef}` renders the viewer (same authorisation as the API). `GET /apps/legal_hold/acknowledge/{token}` renders the acknowledge page.

Admin (delegated, `#[AuthorizedAdminSetting]`): `GET/PUT /admin/settings` (default hold type, notice template, reminder intervals, export retention, approved hosts), `GET /admin/preservation-usage`.

Error shape: standard OCS `{ocs:{meta,data:{message}}}`. A custodian whose silent hold blocks a write only sees a generic failure from Files.
