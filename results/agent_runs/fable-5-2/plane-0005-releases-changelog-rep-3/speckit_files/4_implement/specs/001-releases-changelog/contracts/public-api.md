# Contract: Public surfaces (changelog page, feed, widget, email links)

## Space routes (what readers open)

| Address on the Space host | Content |
|---|---|
| `/{workspace_slug}/changelog` | Changelog page, newest first |
| `/{workspace_slug}/changelog/{version-slug}` | One release |
| `/{workspace_slug}/changelog/feed.xml` | RSS 2.0; `?type=atom` for Atom |
| `/{workspace_slug}/changelog/widget` | Widget frame (the only route that may be framed by other sites) |
| `/{workspace_slug}/changelog/confirm/{token}` · `/unsubscribe/{token}` | Subscription pages |

Space server rendering calls the API below without forwarding cookies or request headers; the HTML is the anonymous response for everyone. Preview is added in the browser (see "Preview").

## Public API

Base: `/api/public/workspaces/{slug}/changelog/` — no Plane session is required. Unless stated, `authentication_classes = []`.

**Rules for every endpoint**

- Checked first, on every request, before any cache lookup: feature on, workspace exists, changelog enabled. If any fails: `404` with the same body as an unknown address (FR-054, FR-085).
- Only the current published snapshot is read. Unpublished, archived and unknown releases are indistinguishable: `404` (FR-044).
- Audience-targeted releases, sections, entries, their images and counts are removed on the server before the response is built (FR-057, FR-073).
- Throttled per source with dedicated scopes (research R15).

### Anonymous reads

| Method & path | Response | Caching |
|---|---|---|
| `GET meta/` | title, logo, accent color, back link, whether subscription is offered | shared (see below) |
| `GET releases/?cursor=` | published releases with public sections, entries, image addresses, reaction counts for public entries | shared |
| `GET releases/{version_slug}/` | one release; previous addresses resolve to the same release with the current slug in the body; no public content → `404` | shared |
| `GET feed/rss/` · `GET feed/atom/` | 50 most recently published releases, full public notes, entry date = actual publish time, published only (FR-060) | shared |
| `GET images/{token}/` | image bytes with verified type, `nosniff`, sandbox CSP; only while its release is published (FR-050) | shared |

"Shared" = served from Plane's Redis cache for up to 300 s, keyed by the workspace's cache generation, which changes on publish, edit of a published release, archive, enable/disable and key regeneration (FR-058). HTTP header: `Cache-Control: no-cache` by default; `public, s-maxage=N` (N ≤ 300) only when the operator has enabled edge caching (research R7). Responses are identical for every anonymous reader.

### Widget

| Method & path | Request | Response |
|---|---|---|
| `GET widget/entries/?key=pcw_…` | optional `Authorization: Bearer <identity token>`; optional `X-Changelog-Preview: <preview token>` with `X-Changelog-Embed-Origin` | latest 20 entries the reader is entitled to; `identified: true/false`; `feedback_enabled` |
| `POST widget/seen/?key=…` | identity token | marks entries seen (identified readers) |
| `POST widget/entries/{entry_id}/reaction/?key=…` | body `emoji`, and `reader` (anonymous browser id) or identity token | current counts for that entry |
| `POST widget/entries/{entry_id}/feedback/?key=…` | identity token required; body `text` ≤ 2,000 | `201`; `403` for anonymous; `404` when no usable feedback project |

- `key` is required and must be the current widget key of the workspace in the path; missing, wrong, old or another workspace's key → `403`, checked before anything else and before any cache (FR-067, FR-069).
- The key is never accepted as an identity or as a signing secret (FR-068).
- Identity token: verified as described in [widget-embed.md](./widget-embed.md). Any failure → treated as anonymous, no error detail. `entry_id` must belong to a published release of this workspace and the reader must be entitled to it, otherwise `404`.
- Caching: a request **without** identity and preview headers may be answered from the shared anonymous cache. A request **with** either never reads or fills that cache and is answered with `Cache-Control: private, no-store` and `Vary: Authorization, X-Changelog-Preview` (FR-059).
- A Plane session cookie is ignored by these endpoints (FR-062).
- Reactions and feedback are refused on preview content (FR-063).

### Subscriptions

| Method & path | Notes |
|---|---|
| `POST subscribe/` | Body `email`. Always `202` with the same body, whatever the state of the address (FR-066). Limited per address and per source; over the limit no email is sent and the answer is unchanged. |
| `POST subscribe/confirm/` | Body `token`. Single use, 48 h (FR-064). Invalid/expired → `400`, same message for both. |
| `POST unsubscribe/` | Body `token`. Works without sign-in; also the target of the `List-Unsubscribe-Post` one-click header (FR-065). Repeating it is harmless. |
| `GET o/{open_token}.gif` | 1×1 image; counts an email open. No reader data returned. |

### Preview (signed-in workspace members)

Authentication: `BaseSessionAuthentication`. The caller must be an active **Member or Admin of this workspace**; Guests, members of other workspaces and signed-out callers get `404` (FR-061).

| Method & path | Response |
|---|---|
| `GET preview/releases/` | draft, in-review, approved and scheduled releases rendered like a snapshot, each flagged `preview: true` |
| `GET preview/releases/{release_id}/` | one unpublished release |
| `GET preview/images/{token}/` | image of an unpublished release |

Always `Cache-Control: private, no-store`, `Vary: Cookie`; never read from or written to any shared cache. Read-only: no reaction, feedback, email, webhook, feed entry or counter is produced (FR-063).
