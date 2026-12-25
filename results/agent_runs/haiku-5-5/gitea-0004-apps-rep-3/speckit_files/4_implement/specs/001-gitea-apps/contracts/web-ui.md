# Contract: web pages for apps

**Feature**: `001-gitea-apps` | Covers US1, US3, US4, US5, US8, US9, US10, FR-026 to FR-032

Pages follow the existing settings layout: `routers/web/user/setting/applications.go` for
owners' apps, `routers/web/org/setting` for organization settings, `routers/web/repo/setting`
for repository settings and `routers/web/admin` for site administration. Simple pages are Go
templates; the key and install forms use the existing fetch-action helpers (`docs/guidelines-frontend.md`).

| Page | Path | Who | Content |
| :--- | :--- | :--- | :--- |
| Your apps | `/user/settings/apps` | Signed-in user | Register an app; list your apps (US3). |
| App settings | `/user/settings/apps/{slug}` | App owner | Edit name, homepage, description, logo, webhook, callbacks, visibility, permissions, events (FR-029); keys (generate once, list by fingerprint, delete); recent deliveries with redeliver (FR-017); installations. |
| Organization apps | `/org/{org}/settings/apps` | Organization owner | Register an app under the organization (FR-001); list. |
| Install page | `/apps/{slug}/install` | Owner of the target account | Plain-language permissions and events (SC-001); "All repositories" or "Selected repositories" (US1). Hidden or refused for members who are not owners (US1 scenario 4). |
| Installation page | `/{account}/settings/installations/{id}` | Account owner | Repository selection, suspend, unsuspend, uninstall (FR-027). Changed permissions and events marked "Updated" (FR-029, US9). |
| Repository Apps tab | `/{owner}/{repo}/settings/apps` | Repository admin | Installations covering the repository, and a "Request" action for apps not installed on the owner (FR-028, US8). |
| Authorization page | `/login/oauth/authorize` (existing) | Signed-in user | States what the app will do on the user's behalf and asks for approval (FR-011, US7). |
| Site admin apps | `/-/admin/apps` | Site administrator | All apps, install counts (not public, per Assumptions), instance-wide suspend and lift (FR-030, US10). |
| Manifest confirm | `/apps/new-from-manifest` (from the developer's site) | Signed-in user | See `manifest.md`. |

## Rules

- Only the account's owners can change a selection, suspend, unsuspend or uninstall (FR-027).
- Ordinary users cannot register apps when `[app] ALLOW_USER_APP_REGISTRATION` is false, and
  organization owners still can (FR-032).
- The whole feature is hidden and its routes refuse requests when `[app] ENABLED` is false (FR-032).
- The UI says "app" and "bot account" (spec Assumptions, terminology).
- A private app's install page is refused to any account other than its owner's (FR-026).
- Owner removed from the organization: installations stay, but only current owners can change them
  (edge case).
