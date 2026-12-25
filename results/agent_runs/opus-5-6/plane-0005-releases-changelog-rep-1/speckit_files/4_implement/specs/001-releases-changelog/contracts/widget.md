# Contract: Widget, reader identity and preview pass

## Embed snippet

```html
<script async src="https://<space host>/changelog/widget.js"></script>
<script>
  window.PlaneChangelog = window.PlaneChangelog || { q: [] };
  PlaneChangelog.q.push(["init", {
    workspace: "corvid",
    key: "pcw_…",                 // public
    target: "#whats-new",         // element that receives the badge
    theme: "auto",                // "auto" | "light" | "dark"
    locale: "en",                 // default: the browser's language
    identity: () => fetch("/changelog-token").then((r) => r.text()), // optional
    previewPass: undefined        // optional, for staging
  }]);
</script>
```

- `identity` is a token or a function returning one. The function is called again when the token has expired or been rejected.
- Commands: `init`, `identify`, `open`, `close`, `destroy`.
- The widget never throws into the host page. If Plane is unreachable, it shows no badge.
- Strict content-security policies must allow the Space host for scripts and the API and storage hosts for connections and images. The settings page lists the exact values.
- Settings show the snippet with the widget key only. The signing secret is on a separate panel, with a warning.

## API

Base path `/api/public/changelogs/<slug>/widget/<widget_key>/`. No cookies, `Access-Control-Allow-Origin: *`, no credentials header.

| Method and path | Caller | Purpose |
|---|---|---|
| `GET entries/` | Anyone | Latest 20 entries the reader may see |
| `POST read/` | Identified | Marks everything as read |
| `PUT, DELETE entries/<entry_id>/reaction/` | Anyone who can see the entry | `{emoji, reader_token?}` |
| `POST entries/<entry_id>/feedback/` | Identified | `{text}`, 1 to 2,000 characters |

Request headers: `X-Changelog-Identity` (reader token) and `X-Changelog-Preview` (preview pass), both optional.

- A wrong key, or a key that belongs to another workspace, returns `403` with code `invalid_key`. An old key is refused as soon as it is replaced.
- An entry the reader cannot see returns `404`, the same as one that does not exist.

**`GET entries/`** returns the release objects from [public-api.md](./public-api.md), holding at most 20 entries in total, plus:

```json
{
  "releases": [],
  "unread_count": 2,
  "identity": "accepted",
  "can_send_feedback": true
}
```

- `identity` is `none`, `accepted` or `rejected`. A rejected identity still returns `200` with public entries. No reason is given.
- `unread_count` is `null` for anonymous readers. The widget counts locally from the last opening time in `localStorage`.
- Previewed releases have `"is_preview": true` and come first.
- Image addresses in targeted or previewed entries carry a time-limited `token`.

## Identity token

JWT, `HS256`, signed on the customer's server with the identity signing secret.

| Claim | Required | Rule |
|---|---|---|
| `sub` | Yes | Customer's user id, 1 to 255 characters |
| `aud` | Yes | Workspace slug |
| `iat`, `exp` | Yes | Not expired. `exp` at most 24 hours after `iat`, and at most 24 hours from now. 60 seconds of clock tolerance |
| `audiences` | No | List of audience keys. Unknown keys are ignored |
| `email`, `name` | For feedback | Used only when feedback is sent |

Any other algorithm, including `none`, is rejected. A token signed with the widget key is rejected like any other bad signature.
