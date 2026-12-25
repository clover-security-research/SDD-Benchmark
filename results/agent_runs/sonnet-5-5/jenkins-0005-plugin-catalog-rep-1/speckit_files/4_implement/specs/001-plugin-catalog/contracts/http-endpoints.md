# Contract: HTTP endpoints

Root: `/plugin-catalog` (also a Manage Jenkins link when enabled). GET pages need Overall/Read, except that administrative pages (window, entries edit) show controls only with Administer. SystemRead sees controls disabled. All mutating endpoints are `@RequirePOST` and permission-checked server-side.

| Path | Method | Permission | Purpose |
|------|--------|-----------|---------|
| `/` , `/entries`, `/sites`, `/queue`, `/history`, `/requests`, `/request/{id}` | GET | Read (or SystemRead) | views |
| `/enable`, `/disable` | POST | Administer | FR-001 |
| `/entries/add`, `/entries/{id}/edit`, `/entries/{id}/remove` | POST | Administer | FR-004 |
| `/window/save`, `/window/applyNow` | POST | Administer | FR-022 |
| `/requests/file`, `/request/{id}/edit`, `/request/{id}/preview` | POST | Read (own request) | FR-014/15/17 |
| `/request/{id}/approve`, `/reject` | POST (param `revision`) | Plugins/Install or Administer | 409 on stale revision, 403 otherwise |
| `/request/{id}/export` | GET | Read | CSV/JSON approval history |
| `/sites/add`, `/sites/{id}/edit`, `/delete`, `/reorder`, `/testConnection`, `/convert` | POST | Plugins/Install (own) / Administer (any, convert) | FR-006..13 |
| `/sites/approveShadow` | POST | Administer | FR-037 |
| `/entries/{id}/queue` (install, upgrade, rollback, rollbackNow) | POST | Plugins/Install | FR-021/27 |

Errors: 403 permission, 400 validation (message in `FormValidation`), 409 stale revision. Tokens never appear in responses.
