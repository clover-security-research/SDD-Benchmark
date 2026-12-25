# UI/HTTP Contract

Base: `<jenkins>/plugin-catalog/`. When the catalog is off, everything except read-only history returns 404. All state-changing endpoints are `@POST`, CSRF-protected, and call `checkPermission`. Permissions per FR-036: R = Overall/Read, S = Plugins/Install, A = Overall/Administer; SysRead gives read-only views.

| Path | Method | Permission | Purpose |
|------|--------|-----------|---------|
| `/` , `/entries` | GET | R/SysRead | Catalog list |
| `/entries/add|edit|remove` | POST | A | Entry management (FR-004) |
| `/window/configure`, `/applyNow` | POST | A | Schedule, Apply now |
| `/toggle` (Security page) | POST | A | On/off (FR-001) |
| `/request/new`, `/request/<id>` | GET | R | File and view a request |
| `/request/submit`, `/request/<id>/edit` | POST | R (requester) / A | File, edit |
| `/request/<id>/approve|retract|reject` | POST | S or A | Review; reject needs `comment` |
| `/request/<id>/preview` | POST | R | Refresh preview |
| `/request/<id>/export` | GET | R | Approval history (JSON/HTML) |
| `/sites`, `/sites/add|edit|delete|reorder|test|convert` | GET/POST | S (own) / A (any) | Private sites (FR-007–013); token field is write-only |
| `/queue`, `/queue/api/json` | GET | R | Queue, machine-readable (see queue-json.md) |
| `/queue/<id>/confirmSource` | POST | A, or S not owning the site | FR-014 |
| `/entries/<id>/install|upgrade|rollback|rollbackNow` | POST | S | Stewards act only on entries (FR-006); no uninstall (FR-030) |

Error conditions: 403 no permission, 404 catalog off, 400 validation (invalid PEM/expired, missing justification, rejection without comment, unknown version).
