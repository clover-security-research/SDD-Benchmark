# UI Contract: Plugin Hub

The UI appears only when `config.featureToggles.pluginHub` is true and the backend API group is available. Every page also checks permissions through `contextSrv.hasPermission` using the actions in [rbac.md](./rbac.md). Strings use `t()`/`Trans`. Interactive elements get selectors from `@grafana/e2e-selectors` (`pages.PluginHub.*`).

| Route | Location | Audience | Must show / do |
|---|---|---|---|
| `/plugins` (existing Browse) | `public/app/features/plugins/admin/pages/Browse.tsx` | all | Approved private entries merged with public plugins (FR-018), with an **origin** badge (Private / Public) and a **signature level** badge (grafana / commercial / private / internal). A filter for origin. |
| `/plugins/:pluginId` (existing detail) | `.../admin/pages/PluginDetails.tsx` + new `PluginHubTab` | all; actions need `installations:write` | Install button (one action, SC-005). Template preview: non-secret settings, and secret fields listed by **name** with a "configured" chip, never values (US4 AS1). An "Apply configuration template" checkbox (FR-064). Pin and unpin controls. Banners for a major update being available, the plugin being revoked (with the security-critical state), and the pin being invalid. A replace confirmation modal when the plugin is installed outside the Hub (FR-047). |
| `/plugins/hub/submissions` | `public/app/features/plugins/hub/pages/Submissions.tsx` | `entries:submit` | Submit form (artifact URL only). The user's own submissions with their status and rejection reason. |
| `/plugins/hub/review` | `.../hub/pages/ReviewQueue.tsx` | `entries:curate` | Entries in the `submitted` state and templates in the `pending` state. |
| `/plugins/hub/review/:name` | `.../hub/pages/ReviewDetail.tsx` | `entries:curate` | Manifest summary, file list with hashes and the diff (added, removed, modified), requested permissions and their diff, a **prominent backend-code warning** (FR-044), external assets, and Approve, Reject (reason required), and Revoke (reason and a security-critical checkbox). The Approve button is disabled, with an explanation, when the viewer is the submitter. The approval confirmation modal repeats the backend-code warning. |
| `/plugins/hub/settings` | `.../hub/pages/HubSettings.tsx` | `settings:write` | Allowed sources editor (scheme fixed to https, host, port), internal plugin IDs, air-gapped toggle, and signing keys (create, rotate, retire, copy the public key, sign a build). The private key is never displayed. |
| `/plugins/hub/stack` | `.../hub/pages/StackSettings.tsx` | `installations:write` | Auto-provision opt-in. Installed Hub plugins with their state, pin, and last result. |

Data access uses the generated RTK Query client `public/app/api/clients/pluginhub/v0alpha1`. Async installs are tracked by polling or watching `Installation.status.state`.
