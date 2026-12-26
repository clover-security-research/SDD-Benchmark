# Contract: "What's new" Widget

## Embedding

```html
<script async src="https://<space-host>/changelog-widget.js"
        data-workspace="acme" data-key="pcw_…"></script>
```

| Attribute | Default | Meaning |
|---|---|---|
| `data-workspace`, `data-key` | required | |
| `data-theme` | `auto` | `auto`, `light`, `dark` |
| `data-target` | floating button | CSS selector of an element to attach the badge to |

```js
window.PlaneChangelog.identify(token); // token signed by the customer's backend; pass null to sign out
window.PlaneChangelog.preview(code);   // preview code, kept in sessionStorage
window.PlaneChangelog.open();
window.PlaneChangelog.close();
```

Calls made before the script loads can be queued: `(window.PlaneChangelog = window.PlaneChangelog || []).push(["identify", token])`.

**Guarantees to the host page**: one global name; UI inside a Shadow DOM; no cookies; `localStorage` keys start with `plane-changelog`; requests time out after 5 s; errors are caught and at most logged with `console.warn`; no Plane sign-in is used.

## API

Base: `/api/public/changelog/{workspace_slug}/widget/`

| Method and path | Body |
|---|---|
| `GET entries/` | |
| `POST read/` | Marks everything read (identified readers) |
| `PUT`, `DELETE entries/{entry_id}/reaction/` | `{emoji, reader_id?}` |
| `POST entries/{entry_id}/feedback/` | `{message}`; identified readers only |
| `POST events/` | `{metric: "widget_open"}` |

| Header | Notes |
|---|---|
| `X-Plane-Widget-Key` | Required. Wrong or replaced key: 403, checked before any content is read. |
| `X-Plane-Identify` | Optional identity token |
| `X-Plane-Preview-Code` | Optional. Returns only that release. Invalid, expired or revoked: 403. |

CORS: `Access-Control-Allow-Origin: *`, no credentials, preflight cached 24 h.
Cache: `Cache-Control: private, no-cache` with an ETag for the public view; `private, no-store` for identified and preview views.

```json
{
  "identity": "none",
  "entries": [{
    "id": "uuid", "title": "…", "html": "…", "section": "New",
    "release": { "name": "Web", "version": "3.8.0", "url": "https://…", "published_at": "…" },
    "reactions": { "🎉": 4 }, "my_reaction": null
  }],
  "unread_count": 3,
  "feedback_available": false,
  "theme": { "accent_color": "#3f76ff", "title": "What's new" }
}
```

- `entries`: the latest 20 the reader may see, by publish time and then section order.
- `identity`: `none`, `valid` or `invalid`. An invalid token gets the public view, and the widget logs one generic warning for developers.
- `reactions` is omitted for targeted entries. `release.url` is omitted when the release has no public content.
- `unread_count` is `null` for anonymous readers; the browser counts from its stored read time.
- A targeted release heading is included only for readers who can see one of its entries.

## Identity token

HS256 JWT signed with the identity secret (`pcs_…`), on the customer's server only.

| Claim | Rule |
|---|---|
| `sub` | Required, up to 255 characters |
| `aud` | Required, the workspace slug |
| `iat` | Required, no more than 60 s in the future |
| `exp` | Required, no more than 24 h after `iat` |
| `email`, `name` | Optional; needed for feedback |
| `audiences` | Optional list of keys; unknown ones are ignored |

Feedback without an `email` claim returns 400.
