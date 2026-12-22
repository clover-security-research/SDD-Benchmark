# Contract: Embeddable "What's new" widget and identify tokens

## Embed snippet (shown in Settings → Changelog → Widget)

Contains only the workspace slug and the **public** widget key (FR-038). The identify secret is never part of it.

```html
<script>
  window.PlaneChangelog = { workspace: "acme", key: "pcw_0123456789abcdef0123456789abcdef" };
</script>
<script async src="https://<space-host>/changelog-widget.js"></script>
```

Optional attributes on `window.PlaneChangelog`: `selector` (element to attach the badge to; default floating button), `theme` (`auto` | `light` | `dark`, overrides admin default).

## Loader JavaScript API (`apps/space/public/changelog-widget.js`)

| Call | Effect |
|---|---|
| `PlaneChangelog.identify(token)` | Forwards the identify token to the widget iframe via `postMessage` (target origin = Space origin). Passing `null` returns to anonymous. |
| `PlaneChangelog.open()` / `.close()` | Opens/closes the panel. |
| `PlaneChangelog.on("unread", (count) => …)` | Unread-count callback for custom badges. |

The panel is an iframe at `https://<space-host>/{slug}/changelog/widget?key=pcw_…`. Messages are accepted from the iframe only when `event.origin` equals the Space origin; the iframe accepts `identify` messages only from `window.parent`.

## Identify token (FR-040)

JWT, **HS256 only**, signed on the customer's **server** with the workspace's **identify secret** (`pcs_…`).

| Claim | Required | Rules |
|---|---|---|
| `sub` | yes | string ≤ 255; stable reader ID in the customer's system |
| `aud` | yes | exactly `plane-changelog:<workspace_slug>` |
| `iat` | yes | NumericDate |
| `exp` | yes | `exp − iat ≤ 86400` and `exp − now ≤ 86400` (30 s leeway) |
| `email` | for feedback | ≤ 255, valid email |
| `name` | for feedback | ≤ 255 |
| `audiences` | no | array of ≤ 50 audience keys; unknown or deleted keys are ignored |

Refused (reader becomes anonymous, no error to the browser): any `alg` other than `HS256` (including `none`), signed with the widget key or a rotated secret, expired, lifetime > 24 h, missing claims, wrong `aud`.

### Node example (server side)

```js
import jwt from "jsonwebtoken";

const token = jwt.sign(
  { sub: user.id, email: user.email, name: user.name, audiences: ["enterprise"] },
  process.env.PLANE_CHANGELOG_IDENTIFY_SECRET,
  { algorithm: "HS256", audience: "plane-changelog:acme", expiresIn: "12h" }
);
```

### Python example (server side)

```python
import datetime, os, jwt

now = datetime.datetime.now(datetime.timezone.utc)
token = jwt.encode(
    {"sub": str(user.id), "email": user.email, "name": user.name,
     "audiences": ["enterprise"], "aud": "plane-changelog:acme",
     "iat": now, "exp": now + datetime.timedelta(hours=12)},
    os.environ["PLANE_CHANGELOG_IDENTIFY_SECRET"],
    algorithm="HS256",
)
```

## Data the widget calls

See [public-api.md](./public-api.md): `GET /widget/entries/` (anonymous, cacheable), `GET /widget/me/entries/`, `POST /widget/me/seen/`, reactions, feedback, `GET /preview/widget/`.

## Browser storage (Space origin, inside the iframe)

| Key | Purpose |
|---|---|
| `plane-changelog:{slug}:anon-id` | random UUID v4 for anonymous reactions |
| `plane-changelog:{slug}:last-seen` | anonymous unread state |

No personal data about anonymous readers is stored server-side.
