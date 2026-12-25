# Contract: Web pages

Labels are English source strings for `options/locale/locale_en-US.json`. All changing requests are `POST` with cross-origin protection. When the feature is off, all pages return `404` and links to them are hidden.

## Pages

| Path | Who | Purpose |
|---|---|---|
| `/-/apps` | Signed-in users | Directory of public apps; search by name; paginated |
| `/-/apps/{slug}` | Public app: signed-in users. Private: its owner | Description, permissions, events, **Install**; or a link to the existing installation |
| `/-/apps/{slug}/install?target={account}` | Owners of the account | Review and choose repositories |
| `/-/app-manifests`, `/-/app-manifests/{key}` | See [manifest.md](./manifest.md) | Create from a manifest |
| `/user/settings/apps`, `/org/{org}/settings/apps` | The owner | Apps owned: list, **New app** |
| `…/apps/{slug}` with tabs *General*, *Permissions & events*, *Keys*, *Deliveries* | The owner | Settings, client credentials, logo, key rotation, delete |
| `/user/settings/installations`, `/org/{org}/settings/installations` | Owners of the account | Installed apps and pending requests |
| `…/installations/{id}` | Owners of the account | Selection, approval, suspend, uninstall |
| `/user/settings/applications` (existing) | The user | Authorized apps with **Revoke**, beside OAuth2 applications |
| `/{owner}/{repo}/settings/apps` | Repository admins | **Apps** tab: covering installations; request an app |
| `/-/admin/apps` | Site administrators | All apps; suspend and unsuspend |

An app's owner that the viewer may not see is shown as "a hidden account" in the directory and on the app page (FR-007). Install counts appear only under `/-/admin/apps`.

## Install page

1. Permissions and events, each as a sentence, for example *contents: write* as "Read and change code, branches, tags and commits, including Actions workflow files".
2. *All repositories* ("including ones created later") or *Selected repositories* with a search box. Neither is preselected, and the button stays disabled until one is chosen; the server checks it as well.
3. **Install**. The form carries the version of the permissions shown; if they changed, the page is shown again with a notice.

After success the browser goes to the first callback URL with `installation_id`, or to the installation page if there is none.

## Installation page

- **Suspend** is at the top and takes two actions at most: button, confirm (SC-004). It becomes **Unsuspend**.
- Changed lines are marked **Updated**, with the old and new level. If approval is needed, the page says "Waiting for your approval" with **Approve** and **Decline**.
- An app suspended by the site administrator says so; **Unsuspend** is unavailable.
- **Uninstall** states what ends and what remains.

## Attribution

Content created with a user token shows the user as author, followed by the badge **via ReleaseDesk** that links to the app page if the viewer may see it. It appears on commits made through the API, issues, comments, reviews and releases. Content by the app itself shows `releasedesk[bot]` with the existing bot label.

## Branch protection

User pickers for push, force push, merge and bypass allowlists include the bots of installations that cover the repository with *contents: write*. The approvals allowlist does not include them.

## Notifications

| Event | Recipients | In-app and email text |
|---|---|---|
| Permissions or events changed | Owners of each account with the app installed | What changed, and whether approval is needed |
| App requested | Owners of the repository's account | Who requests which app for which repository |

## Accessibility and safety

Controls have labels and work with the keyboard; states are not shown by colour alone. Private keys and client secrets are shown or downloaded once, on a page with `Cache-Control: no-store`. App names and descriptions are plain text.
