# Contract: UI routes, navigation and page behaviour

**Feature**: `001-support-center` | Frontend feature folder: `public/app/features/support-center/`

## Routes (`public/app/routes/routes.tsx`, only when `config.featureToggles.supportCenter`)

| Route | Component | Who | Notes |
|---|---|---|---|
| `/admin/support` | `OrgSupportPage` (tab **Bundles**) | `support.bundles:read\|create` in current org | Title "Support" under **Administration** |
| `/admin/support/recipes` | `OrgSupportPage` (tab **Recipes**) | `support.bundles:create` (apply) / `:read` (view runs) | |
| `/admin/support/publishers` | `OrgSupportPage` (tab **Trusted publishers**) | `support.bundles.publishers:read` | Add/remove need `:write` |
| `/admin/support/bundles/:uid` | `BundleViewer` (context `org`) | `support.bundles:read` | |
| `/support-bundles` | `InstanceSupportPage` (toggle on) / existing `SupportBundles` (toggle off) | Instance-eligible users | Page title **"Server admin → Support"** (FR-002). Existing URL is kept for bookmarks. Tabs: Bundles, Recipes, Trusted publishers (read-only list of builtin + instance). |
| `/support-bundles/create` | existing create page (toggle off) / redirects to `/support-bundles?new=1` (toggle on) | | Keeps old links working |
| `/support-bundles/:uid/view` | `BundleViewer` (context `instance`) | Instance-eligible | |
| `/support/share` | `SharePage` | **Anyone** | `chromeless: true`, no nav and no user menu. Token read from `location.hash`, then `history.replaceState` removes the hash from the address bar. |

## Navigation (`pkg/services/navtree/navtreeimpl`)

- Administration section: new item `support-center` → "Support" (`/admin/support`), shown when the toggle is on, `org_bundles_enabled` is true and the user has read or create in the current org.
- The existing Help → "Support bundles" item is kept. With the toggle on, it is titled "Support" and points to `/admin/support` for users who are not instance-eligible, and to `/support-bundles` for those who are.
- The server admin entry "Support" (`/support-bundles`) is listed among the server-admin pages of the Administration section (next to Settings and Stats) for instance-eligible users.

## Bundles tab

- The **New bundle** drawer has a collector checklist from `…/collectors`. Always-included collectors are checked and disabled, defaults are pre-checked. With connectivity selected, there is a data source multi-select (empty means all) and an "Additional endpoints" list (up to `connectivity_max_endpoints`). Validation runs client-side (http/https and absolute) and is repeated on the server. Server 400 messages appear next to the named entry.
- The list is newest first. Columns: state (spinner while pending, polling every 2 s while any bundle is pending), created, creator, size, expiry, collectors, share status ("2 active links"). The server admin list adds Scope and Org columns. Row actions: View (disabled with a tooltip if encrypted), Download, Share, Delete.
- **Share** modal: optional label. On create, the full URL is shown once with a copy button and the warning "This link will not be shown again". The links panel per row shows label, created, expires, downloads, last download and **Revoke**.

## Viewer (`BundleViewer`, also embedded in `SharePage`)

- Left: file tree from `…/files`. Right: a renderer chosen by `kind`:
  - `json` / `text`: read-only `CodeEditor` (Monaco) or `<pre>` with text nodes only.
  - `har`: request list (method, URL, status, time) plus a detail pane (headers, timings, TLS chain, body excerpt as text, base64 marked as binary with its size) and a **Copy as cURL** button.
  - `summary`: table (name, kind, result badge, status, DNS, IP, latency, cert expiry, reason).
- Encrypted bundles show `Alert` "This bundle is encrypted. It can only be downloaded and decrypted with the matching private key." with a Download button only.
- **Security**: no `dangerouslySetInnerHTML`, no iframes, no HTML preview (FR-023).

## Copy as cURL (`utils/curl.ts`)

`curl -X <METHOD> '<url>' -H '<name>: <value>' … --data-raw '<body>'`. Every argument is POSIX single-quoted, with `'` escaped as `'\''`. Redacted values stay `*********`. Pseudo-headers (`:authority` and similar) and `Content-Length` are dropped. Binary or base64 bodies are omitted, and a comment `# body omitted (binary, N bytes)` is added.

## Recipes tab

1. `RecipeInput`: a textarea plus "Upload file" (`.json`, ≤ 64 KB). **Verify** calls `…/recipes/verify`.
2. `RecipePreview`: the badge `Verified · <name>` (green). For `orgAdded`, the badge reads `Verified · <name> (added by an org admin)` in a neutral color, never the Grafana Labs style. The step list uses the server-provided `description`. Disallowed steps are shown with their reason, and **Apply** is disabled when `applicable=false`. If `alreadyRunning` is set, a link opens the existing card.
3. `RecipeRunCard`: publisher, applied by and when, a countdown per logging step (client-side from `endsAt`; refetch every 15 s), the propagation note, bundle step state, the share URL once (copy) or the share error, and **Stop now** (confirm modal).
4. A history list of runs (active first).

## Trusted publishers tab

A table of key ID, display name, kind badge (Built-in, Server configuration, Org admin), added by and when. **Add publisher** modal: display name + public key (textarea). Server errors (imitation name, invalid key, duplicate) are shown inline. Delete is available only for org publishers.

## Share page (`/support/share`)

- On load: read the token from the hash and clear the hash. If there is none, show "This link is not valid".
- Fetch `GET /api/public/support/share` with the header. A 404 shows one generic message: "This link is not valid or has expired". A 429 shows "Too many attempts, try again later".
- Shows the label, expiry and a Download archive button (fetch + Blob, filename `<uid>.tar.gz[.age]`), and the viewer for unencrypted bundles.
- `<meta name="referrer" content="no-referrer">`. External links in content are never made clickable.

## i18n and e2e selectors

All user-facing strings use `t()`/`<Trans>` (`make i18n-extract`). Interactive elements get `@grafana/e2e-selectors` entries under `pages.SupportCenter.*` (new bundle button, collector checkbox, share button, share URL field, revoke button, recipe textarea, verify, apply, stop now, publisher add).
