# Contract: Web pages

`{settings}` is `/user/settings` or `/org/{org}/settings`. Pages are Go templates with existing components and `fetch-action` forms; all text is in `locale_en-US.json`.

| Page | Path | For |
|---|---|---|
| App directory | `/explore/apps` | Audience of the Explore pages |
| App page | `/-/apps/{slug}` | Same; private apps return 404 unless owned or installed by the viewer's account |
| Install and review | `/-/apps/{slug}/install` | Signed-in users; accounts they own only |
| Manifest | `/-/apps/manifest/{value}` | The user who opened it |
| Owned apps | `{settings}/apps`, `/apps/new`, `/apps/{id}` | App owner |
| Keys, secrets, deliveries | sections of `{settings}/apps/{id}` | App owner |
| Installed apps | `{settings}/app-installations`, `/{id}` | Account owner |
| Authorized apps | in `/user/settings/applications` | The user |
| Repository **Apps** tab | `/{owner}/{repo}/settings/apps` | Repository admin |
| Site administration → Apps | `/-/admin/apps` | Site administrator |

## Behavior

- **Permission review** (install, approve, manifest) uses one shared template: owner, every permission and event in plain language, repository selection. *Contents: write* states that workflow files are included.
- **Suspend** is on the installation page itself, with one confirmation.
- **Pending changes** are marked **Updated** beside the affected permission or event, with **Approve** and **Decline**.
- **Private key** is the response to generating it, as a file download. It is not stored in the session or shown on a later page.
- **After installing**, redirect to the requested callback if registered, else the first one, with `installation_id` and `state`. Without a callback, show the installation.
- **App already installed**: go to the existing installation.
- **Badges**: bots use the existing bot label; user content made through an app shows "via <app>" linking to the app page, or without a link once the app is gone.
- **Consent page** names the app and says it will act on the user's behalf within the repositories where it is installed.
- **Repository tab** shows approved permissions and suspension, without controls. **Request an app** is offered to repository admins who are not owners.
- **Admin page** lists app, owner, installation count and state, with suspend and unsuspend.

Interface changes in pull requests need before and after screenshots, as `AGENTS.md` describes.
