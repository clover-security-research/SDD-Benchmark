# Contract: UI and Stapler endpoints

Folder (`<folder>/service-accounts/`, visible with Item/Read; mutating actions need Item/Configure, all `@RequirePOST`):
| URL | Purpose |
|---|---|
| `/` | account list, last used |
| `/new`, `/{name}/configure` | create/edit scope (grants), enable/disable |
| `/{name}/delete`, `/{name}/disable`, `/{name}/enable` | lifecycle |
| `/{name}/tokens`, `/{name}/newToken`, `/{name}/revokeToken` | static tokens (value returned once in JSON) |
| `/{name}/rules` + `saveRules` | ordered rules; editor shows provider note and per-provider repository form (FR-021) |
| `/{name}/history`, `/{name}/history/{n}` | last 200 verified attempts; raw ID token hidden unless Configure or token expired |
| `/{name}/tester`, `/{name}/retest?entry=n` | rule tester, issues nothing |
| `/{name}/changes` | change log |

Administrator (`Manage Jenkins`, `Jenkins.ADMINISTER`): *Workload identity providers* (add preset/custom, refresh status, maximum lifetime), *Service accounts* (all accounts, import from user: `POST /manage/service-accounts/import?user=&folder=` returns proposed scope, save through the normal editor).

Validation errors are returned as form validation (`FormValidation`) and on save list missing permissions (FR-008).
