# Contract: Web routes

| Route | Who | Purpose |
|-------|-----|---------|
| `/apps` | any signed-in user | App directory of public apps (no install counts) |
| `/apps/{slug}` | per visibility | App page, "Install" button |
| `/apps/{slug}/installations/new` | account owner | Choose account, review plain-language permissions/events, pick repositories, confirm; redirects to primary callback with `installation_id` |
| `/user/settings/apps`, `/org/{org}/settings/apps` | app owner | List, create, edit, keys, deliveries, delete |
| `/user/settings/installations`, `/org/{org}/settings/installations` | account owners | Installations: repositories, suspend/unsuspend, uninstall, approve **Updated** changes |
| `/{owner}/{repo}/settings/apps` | repo admins | Covering installations; request an app |
| `/user/apps/new`, `/org/{org}/settings/apps/new` (POST manifest) | signed-in | Manifest confirmation |
| `/-/admin/apps` | site admin | All apps, suspend/unsuspend |
| `/login/oauth/authorize` (existing) | user | Authorizes app-linked client with "act on your behalf" wording |

Notes: forms are CSRF-protected except the manifest receipt page, which changes nothing. UI strings go to `options/locale/locale_en-US.json`. Changed UI needs before/after screenshots in the PR per `AGENTS.md`.
