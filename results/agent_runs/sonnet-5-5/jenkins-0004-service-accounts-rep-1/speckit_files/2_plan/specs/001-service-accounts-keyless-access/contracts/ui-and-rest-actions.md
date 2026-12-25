# Contract: UI and Stapler Actions

All mutating actions are `@RequirePOST`, require Item/Configure on the folder (or Administer), and are refused for `ServiceAccountAuthentication` (FR-007). Read views require Item/Read (FR-034).

| URL (under `{folder}/`) | Method | Permission | Purpose |
|---|---|---|---|
| `service-accounts/` | GET | Item/Read | list accounts (last used) |
| `service-accounts/create` | POST | Configure | create (FR-001/002) |
| `service-accounts/{name}/` | GET | Read | overview, scope, rules, active token metadata |
| `…/saveScope`, `…/saveRules` | POST | Configure + FR-006 check | edit |
| `…/disable`, `…/enable`, `…/delete` | POST | Configure | lifecycle |
| `…/tokens/create`, `…/tokens/{uuid}/revoke` | POST | Configure | static tokens (≤ 90 d, value shown once) |
| `…/history` | GET | Read | last 200 attempts; live identity token hidden from non-owners |
| `…/tester/test` | POST | Read | verify pasted token, no issuance |
| `…/audit` | GET | Read | change log |

Global: *Manage Jenkins » Security » Workload identity providers* (Administer; add/edit/remove/presets, max lifetime) and *Manage Jenkins » Service Accounts* (Administer; list all, **Import from user**).
