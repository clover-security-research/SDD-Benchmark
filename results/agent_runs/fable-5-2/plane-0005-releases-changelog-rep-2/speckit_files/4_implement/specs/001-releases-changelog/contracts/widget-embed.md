# Contract: Embed snippet, widget script and identity token

This is what a customer integrates against. It is shown in Settings → Changelog → Widget.

## Embed snippet

```html
<script async
        src="https://{space-host}{space-base-path}/changelog-widget.js"
        data-workspace="{workspace_slug}"
        data-key="{widget_key}"></script>
```

- `data-key` is the **widget key**. It is public: anyone who views the page can read it. It only tells Plane which changelog to load.
- The snippet never contains the identity signing secret.

## Script interface

The script defines `window.PlaneChangelog`:

| Call | Effect |
|---|---|
| `PlaneChangelog.identify(token)` | Supplies the signed-in user's identity token. Call again to refresh it. |
| `PlaneChangelog.reset()` | Forgets the identity (sign-out). |
| `PlaneChangelog.open()` / `.close()` | Opens or closes the panel. |
| `PlaneChangelog.mount(element)` | Optional: place the badge inside a given element instead of the default corner position. |

Behaviour:

- Shows a "What's new" badge with an unread count and a panel with the latest 20 entries the reader may see.
- Without `identify`, it loads public entries from the shareable endpoint.
- Renders inside a shadow root; follows the host page's light or dark preference.
- Sends no cookies (`credentials: "omit"`).
- Inserts only the sanitised `*_html` fragments from the API; every other value is inserted as text.

## Identity token

Created by the **customer's server** for its signed-in user, and passed to `identify`.

| Property | Requirement |
|---|---|
| Format | JWT, compact form |
| Signing | `HS256` with the changelog's **identity signing secret**. No other algorithm is accepted. |
| `sub` | Required. The user's id in the customer's system. String, ≤ 128 characters. |
| `iat` | Required. Issue time, not in the future. |
| `exp` | Required. At most 24 hours after `iat`. |
| `email` | Optional. Needed for feedback to carry a requester. |
| `name` | Optional. ≤ 255 characters. |
| `audiences` | Optional. Array of audience keys, ≤ 50. Keys not defined in the workspace are ignored. |

Example payload:

```json
{ "sub": "u_81723", "email": "dana@customer.example", "name": "Dana K",
  "audiences": ["enterprise"], "iat": 1800000000, "exp": 1800003600 }
```

**If verification fails** — wrong secret, wrong algorithm, missing or past `exp`, lifetime over 24 hours, malformed — the reader is treated as anonymous. The widget still works with public entries and no error is shown to the reader.

**A token signed with the widget key is not accepted.**

## The two values

| Value | Where it goes | Who can see it | Regenerating |
|---|---|---|---|
| Widget key (`plane_clw_…`) | Embed snippet, in the browser | Everyone | Old snippet stops returning entries immediately |
| Identity signing secret (`plane_cls_…`) | Customer's server only | Workspace admins in Plane | All tokens signed with the old secret become anonymous immediately |

## Preview in the widget

A workspace Member chooses "Preview in widget" in Plane and enters the address of a page that embeds the widget. Plane opens that page with a 15-minute preview token in the address fragment (`#plane-changelog-preview=…`). The widget keeps it for the browser session, removes it from the address bar, and shows unpublished releases with a "Preview" ribbon. Being signed in to Plane has no effect on the widget otherwise.

## Webhook event `release.published`

Sent once per release, at first publication, to workspace webhooks that have **Release** events turned on. It uses the existing webhook envelope, headers and signature:

```json
{
  "event": "release",
  "action": "published",
  "webhook_id": "uuid",
  "workspace_id": "uuid",
  "data": {
    "id": "uuid", "name": "Web", "version": "3.8.0", "slug": "3-8-0",
    "published_at": "2027-01-20T08:00:00Z",
    "reviewed": true,
    "public_url": "https://{space-host}/spaces/acme/changelog/3-8-0",
    "sections": [ { "name": "New", "entries": [ { "id": "uuid", "title": "…", "note_html": "<p>…</p>" } ] } ]
  }
}
```

`data.sections` contains public content only. `public_url` is `null` when the release has no public content.
