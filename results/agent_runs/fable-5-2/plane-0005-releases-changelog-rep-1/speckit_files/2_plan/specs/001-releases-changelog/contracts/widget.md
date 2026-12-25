# Contract: "What's new" widget

What a customer integrates with: the embed snippet, the identity token their server issues, and the behaviour of the loader. Server endpoints are in [public-api.md](./public-api.md#widget).

## Embed snippet

Shown to workspace admins in changelog settings. It contains the workspace slug and the **widget key** and nothing secret.

```html
<script async
        src="https://{space-host}{space-base-path}changelog/widget.js"
        data-workspace="{workspace_slug}"
        data-key="plane_cl_pub_…"></script>
```

Optional attributes: `data-selector` (CSS selector of an element to turn into the badge instead of the default floating button), `data-position` (`bottom-right` default, `bottom-left`).

## Identifying a reader (optional)

```html
<script>
  window.PlaneChangelog = window.PlaneChangelog || [];
  window.PlaneChangelog.push(["identify", "{token made by your server}"]);
</script>
```

`["identify", null]` returns to unidentified. Unknown commands are ignored.

### Identity token

A JWT signed by the **customer's server** with the workspace's **identity secret** (`plane_cl_sec_…`, shown only to workspace admins, never placed in a page).

| Part | Requirement |
|---|---|
| Algorithm | `HS256` only |
| `sub` | Required. The user's id in the customer's system (string, ≤ 255 chars) |
| `iat` | Required |
| `exp` | Required; in the future; `exp − iat ≤ 86400`; not more than 24 h from now |
| `email`, `name` | Optional; needed only for feedback |
| `audiences` | Optional array of audience keys; keys the workspace has not defined are ignored |

A token failing any check is treated as absent: the reader sees public entries only and cannot send feedback. The widget key cannot be used to sign tokens. Regenerating the identity secret invalidates all tokens at once.

## Loader behaviour (`widget.js`)

- Dependency-free; adds one global (`PlaneChangelog`) and one element.
- Renders the badge in a **closed shadow root**; text is set as text, never as HTML.
- On first open, creates an iframe to the Space route `/{workspace_slug}/changelog/widget` with `sandbox="allow-scripts allow-popups allow-popups-to-escape-sandbox"` and `referrerpolicy="no-referrer"`. The frame has no access to the host page, its cookies or its storage, and cannot navigate it.
- Stores only two values in the host page's `localStorage`, namespaced by workspace: the anonymous reader id (random) and the anonymous last-seen timestamp.
- Follows the host's `prefers-color-scheme`.
- Loads nothing but the script and the frame from the Space host; makes no request to third parties.

### Loader ↔ frame messages

`postMessage` with a fixed envelope `{ "source": "plane-changelog", "v": 1, "type", "payload" }`. The loader accepts messages only when `event.source` is its own frame; the frame accepts messages only from its parent.

| Direction | `type` | `payload` | Notes |
|---|---|---|---|
| loader → frame | `init` | `{ workspace, key, token?, anonymousId, lastSeenAt, theme }` | Sent after the frame reports `ready`. The token is passed here, never in the frame URL. |
| loader → frame | `identify` | `{ token | null }` | |
| frame → loader | `ready` | — | |
| frame → loader | `unread` | `{ count }` | Loader coerces to an integer 0–99 before display |
| frame → loader | `seen` | `{ at }` | Loader stores the anonymous last-seen value |
| frame → loader | `close` | — | |
| frame → loader | `resize` | `{ height }` | Clamped by the loader |

The loader never inserts anything received from the frame into the host document other than the clamped count.

## Widget frame (Space route)

- Minimal layout: no Plane user store, no session lookup; all API calls are sent without credentials and carry the widget key (query parameter on `GET`, body field on `POST`).
- Renders entries with the shared `@plane/blocks/changelog` components from already-sanitised HTML.
- The only Space route that permits being framed by other sites; the changelog page and every other Space route keep their existing framing policy.
- Links in notes open in a new tab with `rel="noopener noreferrer"`.

## In-app preview (not part of the embed)

Members preview unpublished entries in the widget layout inside the Plane web app, on the release page, using `GET /api/workspaces/{slug}/releases/{release_id}/preview/`. The embedded widget on any other site never uses a Plane sign-in and never shows unpublished content.

## Guarantees to test

| Scenario | Expected |
|---|---|
| Wrong, missing or regenerated key | Nothing returned (generic refusal) |
| Token signed with the widget key, or with any other secret | Treated as unidentified |
| Token with no `exp`, expired, or lifetime > 24 h | Treated as unidentified |
| Token with audience `beta`; section targeted to `enterprise` | Section absent, no indication it exists |
| Two readers in different audiences, one after another, same network | Neither receives the other's entries (`no-store`, separate URL from the cached anonymous response) |
| Signed-in Plane member visits a third-party page embedding the widget | Sees exactly the anonymous entries |
| Note containing `<script>`, event handlers, `style`, `iframe`, `form` | Removed before publication; and the frame is sandboxed regardless |
