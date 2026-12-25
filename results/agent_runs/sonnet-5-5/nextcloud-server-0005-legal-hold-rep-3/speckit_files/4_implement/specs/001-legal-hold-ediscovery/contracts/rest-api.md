# Contract: HTTP API

Base `/ocs/v2.php/apps/legal_hold/api/v1` (OCS JSON, CSRF-protected like other app APIs; documented in `apps/legal_hold/openapi.json`). Every endpoint checks case access first; outsiders and unknown resources both return 404 with an identical body. "Owner" endpoints require owner or instance admin; others require member, owner or admin. Closed cases reject all mutating calls with 409 except export download.

| Method & path | Access | Purpose (spec) |
|---|---|---|
| `GET /cases` | any | Visible cases only (FR-005) |
| `POST /cases` | admin or eDiscovery manager | Create (FR-001) |
| `GET /cases/{id}` | member | Detail incl. preservation limits text (FR-015) |
| `POST /cases/{id}/close`, `DELETE /cases/{id}`, `POST /cases/{id}/handover` | owner | FR-003, FR-007 |
| `GET/POST/DELETE /cases/{id}/members` | owner (write) / member (read) | FR-003 |
| `GET /cases/{id}/custodian-candidates?search=` | member | Picker over all accounts incl. disabled (FR-009) |
| `GET/POST /cases/{id}/custodians`, `PATCH/DELETE /cases/{id}/custodians/{uid}` | member | Add, change hold type, remove (FR-010, FR-017, FR-027) |
| `POST /cases/{id}/acknowledge` | custodian only (not case team role) | Acknowledge own notice (FR-024); returns 404 for silent or non-custodian |
| `GET/POST /cases/{id}/searches`, `GET/DELETE /cases/{id}/searches/{sid}`, `POST .../rerun`, `GET .../results` | member | FR-028..030 |
| `GET /cases/{id}/sources` | member | Installed sources and properties (US5.5) |
| `GET /cases/{id}/items/{ref}`, `GET .../items/{ref}/download` | member | Viewer data and original (FR-032..034) |
| `PUT/DELETE /cases/{id}/items/{ref}/tags/{tag}`, `GET/POST /cases/{id}/tags` | member | FR-035 |
| `GET/POST /cases/{id}/exports`, `GET /cases/{id}/exports/{eid}`, `GET .../download` | member | FR-036..038; >50,000 refs → 400 |
| `GET/POST/PUT/DELETE /cases/{id}/destinations`, `POST .../{did}/test` | member | FR-039, FR-041; credentials write-only |
| `POST /cases/{id}/exports/{eid}/deliveries` | member | Deliver (FR-041) |
| `GET /cases/{id}/log` | member | FR-042 |
| `POST /admin/destinations/{did}/approve-onprem`, `GET/PUT /admin/settings`, `GET /admin/preservation` | instance admin | FR-040, FR-045 |

Error model: 400 malformed input, 401/403 not authenticated, 404 no access or not found, 409 closed case or duplicate custodian, 413 too many references.
