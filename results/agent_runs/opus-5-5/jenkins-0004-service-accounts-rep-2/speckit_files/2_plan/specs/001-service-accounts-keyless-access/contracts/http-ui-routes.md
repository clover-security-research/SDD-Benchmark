# Contract: UI pages and management endpoints

**Requirements**: FR-001 – FR-010, FR-012 – FR-019, FR-034 – FR-043 | **Research**: R15, R17, R18

All pages are Jelly views; mutating endpoints are `POST` with a CSRF crumb (Stapler `@POST`), return to the page
with an inline error on validation failure, and are refused (`403`) when the current authentication is anonymous
or a `ServiceAccountAuthentication` (FR-001, FR-008). "Reader" = `Item/Read` on the folder; "Owner" =
`Item/Configure` on the folder (administrators included). Untrusted strings (claims, names) are always escaped.

## Folder tab — `ServiceAccountsAction` (URL name `service-accounts`)

Shown in the side panel of every folder ([research R2](../research.md#r2-what-a-folder-is-given-core-does-not-depend-on-the-folders-plugin)) to readers.

| Route | Method | Who | Purpose |
|---|---|---|---|
| `<folder>/service-accounts/` | GET | Reader | List: name, id, status, scope summary, rule count, token status, last used (FR-043). |
| `<folder>/service-accounts/new` | GET | Owner | Create form (name, scope editor). |
| `<folder>/service-accounts/create` | POST | Owner | Create; privilege check (FR-006), collision check (FR-003). |
| `<folder>/service-accounts/account/<name>/` | GET | Reader | Account page: scope, rules, static tokens metadata, active exchanged tokens metadata (from recent history), change log. |
| `…/account/<name>/configure` | GET | Owner | Scope editor (+ folder picker) and rules list. |
| `…/account/<name>/configSubmit` | POST | Owner | Save scope; `version` check; privilege check on added permissions per folder. |
| `…/account/<name>/disable`, `…/enable`, `…/doDelete` | POST | Owner | FR-007. Delete asks for confirmation (dialog). |
| `…/account/<name>/rules/new`, `…/rules/<rule>/configure` | GET | Owner | Rule editor; shows repository naming per selected provider (FR-017). |
| `…/account/<name>/rules/submit` | POST | Owner | Create/update rule; privilege check on rule's effective scope. |
| `…/account/<name>/rules/reorder` | POST | Owner | Body: ordered rule names + `version`. |
| `…/account/<name>/rules/<rule>/doDelete` | POST | Owner | |
| `…/account/<name>/tokens/generate` | POST | Owner | Body: `name`, `expiresInDays` (1–90). Response JSON `{"name","value","expiresAt"}` — the **only** time the value is returned. |
| `…/account/<name>/tokens/<uuid>/revoke` | POST | Owner | |
| `…/account/<name>/history/` | GET | Reader | Exchange history (relevant + other tabs, unverified counters). Entry detail: per-rule reasons, normalized claims, raw header/payload (masked). |
| `…/account/<name>/rule-tester/` | GET | Reader | Rule tester page. |
| `…/account/<name>/rule-tester/test` | POST | Reader | Body `{"id_token": …}` or `{"history_entry": "<id>"}` → JSON `{"verified": bool, "failure": …, "normalized": {…}, "matched_rule": …, "evaluations": [{rule, matched, reasons[]}]}`. Never issues a token; rate-limited 10/min/user. |
| `…/folder-picker?q=` | GET | Owner | JSON list of folders the current user can see (`Item/Read`), max 50 results. |
| `…/checkName`, `…/checkRepository`, `…/checkGlob` | GET/POST | Owner | `FormValidation` helpers. |

Concurrent-edit refusal message: "This service account was changed since you opened it. Reload to see the latest
version." Privilege refusal lists missing permissions per folder.

## Manage Jenkins — administrators (`Jenkins.ADMINISTER`)

| Route | Method | Purpose |
|---|---|---|
| `manage/configureSecurity` section "Workload identity providers" (`WorkloadIdentityConfiguration`) | GET/POST | Providers list (presets "Add GitHub Actions", "Add GitLab.com"; custom issuer form), max token lifetime. Save fetches discovery + JWKS; failure blocks save with a clear error (FR-014). |
| `…/descriptorByName/…WorkloadIdentityConfiguration/invalidateAll` | POST | "Invalidate all exchanged tokens" (confirmation dialog) → `invalidatedBefore = now`. |
| `manage/service-accounts/` (`ServiceAccountsManagementLink`, category SECURITY) | GET | All accounts: folder, id, status, scope, rules, last use; counters from `ServiceAccountMetrics`; links to each account page (admins can act as owners). |
| `manage/service-accounts/import` | GET/POST | Import from user (FR-041): pick user + folder → proposal (offered item permissions the user holds there; global permissions listed "not carried over") → review → create. Result page reminds to disable the old user. |

## Administrative monitors

- `ProviderKeyRefreshMonitor`: active while any provider's last refresh failed; links to the providers section.
- Rule-lifetime warnings are shown in the rule editor and on the account page, not as a monitor.

## Build cause rendering

`ServiceAccountCause/description.jelly`: "Started by service account `<id>`" + for exchanged tokens provider,
repository, branch, workflow, run id; all values escaped. Visible to anyone who can see the build.
