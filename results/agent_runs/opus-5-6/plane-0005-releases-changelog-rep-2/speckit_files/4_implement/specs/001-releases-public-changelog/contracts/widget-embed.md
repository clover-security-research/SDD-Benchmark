# Contract: Widget embed and reader identity

## Snippet

```html
<script async src="https://sites.example.com/spaces/changelog-widget/v1/loader.js"
        data-widget-key="pcw_0123456789abcdef0123456789abcdef"></script>
<script>
  window.PlaneChangelog = window.PlaneChangelog || [];
  // Optional. The token must come from your own server.
  window.PlaneChangelog.push(["identify", tokenFromYourServer]);
</script>
```

| Command | Effect |
|---|---|
| `["identify", token]` | Uses a reader identity. May be called again to refresh it |
| `["reset"]` | Back to anonymous, for example on sign-out. Clears content from the frame first. A widget preview that is running stays active |
| `["open"]`, `["close"]` | Controls the panel |
| `["attach", element]` | Uses the page's own button instead of the default badge |

The badge says "What's new". `data-label` on the script element replaces the text, for example with a translation.

Commands pushed before the script loads are replayed. No command throws. If Plane cannot be reached within 5 s, nothing is shown.

## Identity token

JWT signed with **HS256** and the workspace's identity secret.

| Claim | Required | Rule |
|---|---|---|
| `sub` | Yes | The customer's user id, a string of 1 to 255 characters |
| `exp` | Yes | In the future, at most 24 hours ahead when presented |
| `audiences` | No | List of audience keys, up to 50. Unknown keys are ignored |
| `name`, `email` | No | Used only for feedback |

Any other algorithm (including `none`), a missing claim, a wrong type, a bad signature or more than 4 KB means the reader is anonymous.

The settings page shows equivalent Node and Python examples, with this warning: *Keep the identity secret on your server. Anyone who has it can claim to be any user or audience. The widget key is public and cannot sign identities.*

```python
import time, jwt
token = jwt.encode({"sub": str(user.id), "email": user.email, "name": user.name,
                    "audiences": ["enterprise"], "exp": int(time.time()) + 3600},
                   os.environ["PLANE_CHANGELOG_IDENTITY_SECRET"], algorithm="HS256")
```

## Messages between loader and frame

Every message carries `protocol: "plane-changelog"`; others are ignored.

- The loader accepts messages only when `event.origin` is the Space origin **and** `event.source` is its own iframe. It sends with the Space origin as target.
- The frame accepts messages only when `event.source === window.parent`. It sends the parent only the messages below, which contain no entry content.

| Direction | Type | Data |
|---|---|---|
| Loader → frame | `init` | `identity?`, `previewToken?` |
| Loader → frame | `identify`, `reset`, `opened`, `closed` | `identity` for `identify` |
| Frame → loader | `ready` | – |
| Frame → loader | `unread` | `count`. Sent once content is loaded; the badge appears with the first one |
| Frame → loader | `close`, `resize` | `height` for `resize` |

A preview token is taken from `#plane-changelog-preview=…`. The loader removes it from the address bar with `history.replaceState` and passes it to the frame, which keeps it in memory only.
