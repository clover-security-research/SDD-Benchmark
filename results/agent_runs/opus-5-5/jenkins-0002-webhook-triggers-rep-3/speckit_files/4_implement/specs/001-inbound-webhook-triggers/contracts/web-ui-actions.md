# Contract: Web UI pages and actions

**Covers**: FR-001 … FR-012, FR-040 … FR-046, FR-050, FR-052, FR-053. All pages are Jelly views under
`core/src/main/resources/jenkins/webhooks/`; all mutating actions are Stapler `@POST` web methods protected by
Jenkins' crumb (CSRF) and an explicit `checkPermission`. When `jenkins.webhooks.enabled=false`, none of these
URLs exist (404) and no links/banners are rendered.

| URL (relative to job) | Method | Permission | View / effect |
|---|---|---|---|
| `webhooks/` | GET | `Item.READ` | Hook list: name, preset, URL (copy button), events, ref pattern, enabled, owner, last delivery outcome. "Add webhook" button if `CONFIGURE`. Tab bar: **Webhooks** \| **Deliveries**. |
| `webhooks/new` | GET | `Item.CONFIGURE` | Form: name, preset (radio), events (multi-select / free text for Generic), ref pattern, mappings (repeatable, prefilled), also start (job-name autocompletion), callback URL, allowed destinations, require timestamp (Generic), GitLab: "use my own token" field. |
| `webhooks/create` | POST | `Item.CONFIGURE` | Validates (≤ 20 hooks, FR-010 with actor as owner). On success **renders** `secret.jelly` (no redirect) showing URL + secret once with `l:copyButton` and a "I have copied the secret" link. |
| `webhooks/deliveries` | GET | `Item.READ` | All hooks' recent deliveries (time, IP, event, delivery ID, outcome, reason, builds (links), skipped (reasons), callback outcome), then rejected attempts per hook with suppressed count. Rows expand (`detail.jelly`) to masked headers, query string, body (`<pre>`, escaped, truncated display at 1 MB with download link) and mapped parameters with notes. |
| `webhooks/<hook-id>/` | GET | `Item.READ` | Hook details (no secret), example request (Generic, FR-053), history (FR-007), conversion warning if converted. |
| `webhooks/<hook-id>/configure` | GET | `Item.CONFIGURE` | Edit form (preset immutable). Shows notice: "Saving changes that affect execution makes you the owner of this hook" when actor ≠ owner. |
| `webhooks/<hook-id>/configSubmit` | POST | `Item.CONFIGURE` | Applies `OwnershipGuard` (FR-009/010). Error page names job + missing permission. |
| `webhooks/<hook-id>/regenerateSecret` | POST | `Item.CONFIGURE` | New secret, rendered once; old invalid immediately; history `SECRET_REGENERATED`. |
| `webhooks/<hook-id>/takeOwnership` | POST | `Item.CONFIGURE` | Owner := actor after FR-010 check; history `OWNERSHIP_CHANGED`. |
| `webhooks/<hook-id>/enable`, `…/disable` | POST | `Item.CONFIGURE` | Enable is execution-affecting → ownership rule applies. |
| `webhooks/<hook-id>/doDelete` | POST | `Item.CONFIGURE` | Confirmation dialog; deletes hook + sidecar directory. |
| `webhooks/<hook-id>/deliveries/` | GET | `Item.READ` | Single-hook delivery list. |
| `webhooks/<hook-id>/deliveries/<delivery-id>/` | GET | `Item.READ` | Delivery detail; **Redeliver** button only if `Item.BUILD`. |
| `webhooks/<hook-id>/deliveries/<delivery-id>/redeliver` | POST | `Item.BUILD` | Creates `<id>-r<n>`, redirect to it. |
| `convertToWebhook` | POST | `Item.CONFIGURE` | From banner (`jobMain.jelly`, shown when `getAuthToken() != null` and actor has CONFIGURE). Creates Generic hook (old token as secret), shows regenerate recommendation. |

Global configuration section on **Manage Jenkins → System** ("Webhooks"): worker count, history size per hook, callback timeout, callback allowed hosts, allow link-local callbacks; `Jenkins.ADMINISTER`.

Metrics page `manage/webhooks/` (`Jenkins.SYSTEM_READ`), linked from the global configuration section.

Build page: `WebhookCause` renders "Started by webhook *name* (delivery *id*) on behalf of *user* from *ip*" with links to the hook and delivery (links shown only to users with Read on the hook's job).

Form validation endpoints (`doCheck*`, `@POST`, `Item.CONFIGURE`): `checkName`, `checkRefPattern`, `checkPath`, `checkAlsoStart` (warns on unknown job / owner lacking Build), `checkCallbackUrl`, `checkAllowedCallbackDestination`, `checkSecret` (GitLab length).
