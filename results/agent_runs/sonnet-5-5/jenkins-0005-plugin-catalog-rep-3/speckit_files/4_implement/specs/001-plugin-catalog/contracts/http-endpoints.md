# Contract: HTTP endpoints (Stapler, under `/plugin-catalog`)

All POST endpoints are `@RequirePOST` (crumb enforced, FR-044). When the catalog is off, mutating endpoints other than enable and admin read pages return 404/403 with an explanatory message and no catalog action is offered (US2-4).

Permissions: **R** = Overall/Read, **SR** = SystemRead (read-only views), **I** = Plugins/Install, **A** = Administer (implies I).

| Method & path | Permission | Purpose |
|---|---|---|
| GET `/` , `/entries`, `/requests`, `/queue`, `/sites`, `/audit` | R (SR read-only) | Pages |
| GET `/request/<id>` | requester, I, A, SR | Request page (FR-019/020) |
| GET `/request/<id>/export.json`, `/export.html` | same as request page | History export (FR-024) |
| POST `/enable`, `/disable` | A | Toggle (FR-001) |
| POST `/entry/add`, `/entry/<plugin>/edit`, `/entry/<plugin>/remove` | A | Entries (FR-004) |
| POST `/window/save`, `/applyNow` | A | Cron schedule, run queue (FR-026) |
| POST `/request/file` | R, authenticated, not anonymous | File request (FR-016) |
| POST `/request/<id>/edit` | requester, request pending | Edit (FR-021) |
| POST `/request/<id>/approve`, `/reject` | I | Review (FR-022); reject needs `comment` |
| POST `/request/<id>/comment` | requester, I, A | Comment |
| POST `/request/preview` | R | Fetch preview for a URL (no persistence) |
| POST `/entry/<plugin>/install`, `/upgrade`, `/rollback`, `/rollbackNow` | I | Queue actions (FR-025/034) |
| POST `/site/add` | I | Register site (FR-008) |
| POST `/site/<id>/test` | owner, A | Test connection (FR-011), no state change |
| POST `/site/<id>/edit`, `/delete` | owner with I, A | FR-012 |
| POST `/site/<id>/move` (`to` index) | owner with I for own, A for any | Reorder (keyboard and drag) |
| POST `/site/convert` | A | Convert custom site (FR-014) |

Errors: 403 for missing permission, 400 for validation (message is escaped, token never echoed), 409 when a window is running or a duplicate active queue entry exists.
