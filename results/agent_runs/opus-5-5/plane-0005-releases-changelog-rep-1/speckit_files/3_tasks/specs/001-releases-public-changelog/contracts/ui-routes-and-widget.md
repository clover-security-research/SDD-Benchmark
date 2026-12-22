# Contract: UI routes, embed snippet & email

## Web app (`apps/web`, registered in `apps/web/app/routes/core.ts`)

| Route | Page | Notes |
|---|---|---|
| `/:workspaceSlug/releases` | Releases list | Filters for status, project, owner and target date. Sorted per FR-008. Hidden from Guests and when the feature is off |
| `/:workspaceSlug/releases/:releaseId` | Release editor | Sections, item rows (FR-013), paste dialog, audience picker, workflow bar, activity tab, publish log |
| `/:workspaceSlug/settings/changelog` | Settings → Changelog | Admin only (FR-041, FR-050–FR-053, US8) |
| Work-item detail and peek | "Release note" block below the description | Rich text with a 0/2,000 counter (FR-012) |
| `/:workspaceSlug/settings/webhooks/*` | Existing webhook form | New "Releases" event checkbox |

## Space (`apps/space`, registered in `apps/space/app/routes.ts`)

| Route | Type | Data source |
|---|---|---|
| `/:workspaceSlug/changelog` | Page (SSR) | 🌐 `GET /` server-side, without forwarding cookies. After hydration, 🔒 `GET preview/` adds ribboned previews for signed-in members |
| `/:workspaceSlug/changelog/:releaseSlug` | Page (SSR) | 🌐 `GET releases/{slug}/`. The loader follows `301` and maps 404 to the shared not-found page |
| `/:workspaceSlug/changelog/feed.xml` | Resource route | Proxies 🌐 `GET feed.xml` and passes on `Content-Type` and `Cache-Control` |
| `/:workspaceSlug/changelog/widget` | Page (iframe target) | `?key=&theme=light|dark`. Sends `X-Frame-Options`/CSP `frame-ancestors *` only on this route |
| `/:workspaceSlug/changelog/confirm/:token` | Page | POSTs `subscribe/confirm/` |
| `/:workspaceSlug/changelog/unsubscribe/:token` | Page | POSTs `unsubscribe/` on load (one click) |

## Embed snippet (FR-050)

```html
<script async src="https://{SPACE_HOST}/widget/changelog.js"
        data-workspace="{workspace_slug}" data-key="pcw_0123456789abcdef0123456789abcdef"></script>
<!-- optional: identify a logged-in user (token minted by your backend) -->
<script>window.PlaneChangelog = window.PlaneChangelog || []; PlaneChangelog.push(["identify", "<JWT>"]);</script>
```

Loader API (`window.PlaneChangelog`): `identify(token)`, `reset()`, `open()`, `close()`, `on("unread", cb)`. A badge element is placed into `[data-plane-changelog-badge]` if one exists, and otherwise floats in a corner.

`postMessage` protocol between the loader and the iframe. Both sides check `event.origin` exactly against the expected origin:
- loader → iframe: `{type: "plane-changelog:identify", token}`, `{type: "plane-changelog:theme", theme}`, `{type: "plane-changelog:reset"}`
- iframe → loader: `{type: "plane-changelog:unread", count}`, `{type: "plane-changelog:close"}`, `{type: "plane-changelog:ready"}`

## Subscriber email

- Subject: `{changelog title}: {release name} {version}`.
- Body: public snapshot content (sanitized HTML plus a plain-text alternative), a link to the release page, and a one-click unsubscribe link.
- Headers: `List-Unsubscribe: <https://{SPACE_HOST}/{slug}/changelog/unsubscribe/{token}>`, `List-Unsubscribe-Post: List-Unsubscribe=One-Click`.
