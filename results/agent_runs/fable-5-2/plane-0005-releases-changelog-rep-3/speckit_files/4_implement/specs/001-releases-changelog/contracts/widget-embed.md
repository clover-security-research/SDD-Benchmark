# Contract: Widget embed, identify and preview

## Snippet (shown in Settings → Changelog → Widget)

```html
<script async src="https://<space-host>/changelog/widget.js"
        data-workspace="<workspace_slug>"
        data-key="pcw_0123456789abcdef0123456789abcdef"></script>
```

The snippet contains the workspace and the **widget key** only. The identity secret never appears in it (FR-067, FR-070).

## Host-page API

```js
window.PlaneChangelog.identify(token)   // token minted by the customer's backend
window.PlaneChangelog.reset()           // back to anonymous
window.PlaneChangelog.open() / .close()
```

## What the loader does on the host page

- Adds one badge button and one `<iframe>` (the panel) whose document is `https://<space-host>/{workspace_slug}/changelog/widget`.
- Reads nothing from the host page except its own `<script>` attributes and, for preview, the URL fragment key `plane-changelog-preview` (which it removes from the address bar after reading).
- Sends nothing about the host page to Plane (FR-076).

## Messages between loader and frame

All messages are objects `{ source: "plane-changelog", type, ... }`. The loader posts only to the Space origin; the frame accepts messages only from `window.parent`, records the parent's origin from the first handshake message (`event.origin`), and posts back only to that origin.

| Direction | `type` | Payload |
|---|---|---|
| host → frame | `init` | `key` |
| host → frame | `identify` / `reset` | `token` |
| host → frame | `preview` | `token` |
| host → frame | `open` / `close` | — |
| frame → host | `unread` | `count` |
| frame → host | `resize` / `closed` | size |

## Identity token (FR-070, FR-071)

JWT signed by the **customer's backend** with the changelog's **identity secret** (`pcs_…`, shown to workspace admins only).

| Item | Value |
|---|---|
| Algorithm | `HS256` only. Tokens with any other algorithm, or none, are rejected. |
| `sub` | the user's id in the customer's product (required) |
| `email`, `name` | used as requester for feedback |
| `audiences` | list of audience keys; unknown keys are ignored |
| `iat`, `exp` | required; `exp − iat` ≤ 24 hours |

A token that is expired, longer-lived than 24 hours, signed with anything other than the current identity secret (including the widget key), or malformed is ignored and the reader is treated as anonymous.

### Node

```js
import jwt from "jsonwebtoken";

const token = jwt.sign(
  { sub: user.id, email: user.email, name: user.name, audiences: ["enterprise"] },
  process.env.PLANE_CHANGELOG_IDENTITY_SECRET,
  { algorithm: "HS256", expiresIn: "1h" }
);
```

### Python

```python
import os, time, jwt

now = int(time.time())
token = jwt.encode(
    {"sub": user.id, "email": user.email, "name": user.name,
     "audiences": ["enterprise"], "iat": now, "exp": now + 3600},
    os.environ["PLANE_CHANGELOG_IDENTITY_SECRET"],
    algorithm="HS256",
)
```

Sign on the server only. Never ship the identity secret to a browser.

## Preview in the widget (FR-062)

1. A workspace admin lists the site's origin under trusted preview sites.
2. A Member or Admin chooses "Preview in widget" in Plane and picks that site. Plane opens `https://<trusted-site>/#plane-changelog-preview=<token>` (token valid 15 minutes, bound to that person, the workspace and the origin).
3. The loader passes the token to the frame. The API returns preview content only if the token is valid, the person is still a Member/Admin, the origin is still listed and it equals the origin of the page embedding the frame.

On any other site, and for anyone without such a token, the widget returns published content only. A Plane session has no effect on widget responses on any site.
