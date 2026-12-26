# Contract: Web Pages

| Path | Who | Purpose |
|---|---|---|
| `/user/settings/apps`, `/org/{org}/settings/apps` | account owner | register, edit, keys, secrets, recent deliveries, delete |
| `/user/settings/installations`, `/org/{org}/settings/installations` | account owner | list, selection, suspend, approve or decline, uninstall, app requests |
| `/user/settings/applications` | user | existing page; authorized apps are listed and revoked with the OAuth2 grants |
| `/-/apps` | signed in | directory of public apps with owner |
| `/-/apps/{slug}` | as FR-019, otherwise 404 | app page |
| `/-/apps/{slug}/install?account=` | account owner | review and install, or redirect to the existing installation |
| `/-/apps/manifest` | see [manifest](manifest.md) | create from a manifest |
| `/{owner}/{repo}/settings/apps` | repository admin | covering installations, request an app |
| `/-/admin/apps` | site administrator | all apps, suspend and unsuspend |

- Pages are Go templates with existing form helpers. TypeScript is limited to the repository picker, the slug preview and the manifest repost.
- Private keys and client secrets are shown once in the response that created them, never in a flash message, URL or session.
- **Suspend** is on the installation page and takes one confirmation (SC-003).
- *contents: write* is described as "Read and change code, including workflow files".
- After installation the browser goes to the first registered callback URL with `installation_id` added; without one, to the installation page.
- Installation pages and the admin list flag apps whose owner is deactivated. Such apps keep working.
- App requests are limited to public apps.
- Text is added only to `locale_en-US.json`. The interface says "bot account".
