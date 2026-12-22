# Contract: Embeddable "What's new" widget

The widget is a customer-facing integration contract. It covers the embed snippet, the browser JS API, the identify token format and the widget HTTP endpoints.

## Embed snippet (shown in Settings → Changelog → Widget)

```html
<script async
  src="https://plane.example.com/spaces/changelog-widget/v1.js"
  data-workspace="acme"
  data-key="pcw_0123456789abcdef0123456789abcdef"></script>
```

- **Attribute format**: `data-key` must match `^pcw_[0-9a-f]{32}$` (FR-035).
- **Optional attributes**:
  - `data-target="#whats-new-button"`: attaches the badge to an existing element instead of the floating launcher.
  - `data-position="bottom-right|bottom-left"`.
- **What the snippet never contains**: the identify secret.

## Browser API (`window.PlaneChangelog`)

| Method | Effect |
|---|---|
| `identify(token: string): Promise<void>` | Stores the token in memory only (never in `localStorage`) and reloads the personal state |
| `logout(): void` | Drops the token; the reader becomes anonymous |
| `open() / close()` | Shows or hides the panel |
| `on("unread", (count) => …)` | Event hook for host-rendered badges |

- **Anonymous reader id**: `localStorage["plane_changelog_reader"]` holds a random UUID v4, sent as `X-Plane-Changelog-Reader`.
- **Preview**: when the host page URL contains `plane_changelog_preview=<token>`, it is sent as `X-Plane-Changelog-Preview` and the panel shows the ribbon.

## Identify token (created by the customer's backend)

- **Algorithm**: JWT, `alg: HS256`, signed with the workspace **identify secret**. That secret is shown only to workspace admins and is distinct from the widget key.
- **Claims**:

| Claim | Type | Required | Rule |
|---|---|---|---|
| `sub` | string ≤ 200 | yes | stable reader id |
| `email` | string | for feedback | requester email on Intake |
| `name` | string ≤ 200 | no | requester name |
| `audiences` | string[] ≤ 50 | no | audience keys |
| `iat` | number | yes | |
| `exp` | number | yes | `exp - iat ≤ 86400`, and `exp > now` |

- **Rejected tokens**: any other `alg` (including `none`), a bad signature (including one signed with the widget key), expiry, or a missing claim. A rejected token makes the request behave as anonymous: no error is shown to the reader, no targeted content is returned, and feedback is refused (FR-037, US6-3).

## HTTP endpoints (`/api/public/changelog-widget/{slug}/`)

**Common rules:**

- Every endpoint requires `?key=<widget_key>`. A wrong or rotated key returns 404.
- Every endpoint is CORS `Access-Control-Allow-Origin: *` with no credentials, and has its own `OPTIONS` handler.
- **Allowed request headers**: `Authorization`, `X-Plane-Changelog-Reader`, `X-Plane-Changelog-Preview`, `Content-Type`.

| Method & path | Auth | Cache | Response |
|---|---|---|---|
| `GET config/` | key | Public (60 s) | `{title, accent_color, feedback_enabled, reactions: ["👍","🎉",…]}` |
| `GET entries/` | key | Public (60 s). Sharable only because no identify token or preview token is honoured here. | up to 20 latest public entries: `[{release_slug, release_name, version, published_at, url, sections:[{name, items:[{id, note_html, reaction_counts}]}]}]` (FR-036) |
| `GET me/` | key + optional `Authorization: Bearer <identify token>` + optional preview header | **Personal** (`no-store`) | `{identified: bool, targeted_entries: Entry[], preview_entries: Entry[], unread_count, my_reactions: {entry_key: emoji}}`. `targeted_entries` holds only the entries visible to the token's audiences that are not in the public list; the server-side cache key is the audience-set hash (FR-032). |
| `POST seen/` | key + reader | Personal | `204`; updates `last_seen_published_at` |
| `POST reactions/` | key + reader (identified, or anonymous via header) | Personal | `200 {reaction_counts, my_reaction}`; one per reader per entry; throttled |
| `POST feedback/` | key + **valid identify token** | Personal | `{release_slug, entry_key, text}` with `text` as plain text, 1–5,000 characters. Returns `201 {"status":"received"}`. Anonymous readers get `401 {"code":"IDENTIFY_REQUIRED"}`; with no feedback project the response is 404. Throttled. |

- **Feedback result**: an Intake issue titled `Feedback on <release name> <version> — <entry title or "release">` in the feedback project, with source `CHANGELOG_WIDGET`, `source_email` from the token's `email`, and the requester name in `extra`. A link to the release page is attached (FR-039).
