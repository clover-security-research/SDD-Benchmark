# Contract: Public Changelog (Space app and public API)

**Feature**: `001-releases-changelog` | **Plan**: [../plan.md](../plan.md) | **Research**: D3, D10

Served by the Django API under `/api/public/changelog/` and rendered by the Space app under the Space base path `/spaces/` (D3). Pages are HTML; feeds and JSON are listed below.

## Viewer classes

| Viewer | How identified | Sees |
|---|---|---|
| Anonymous | No session cookie, no identity token | Published releases, untargeted content only |
| Guest | Session cookie, guest role | Same as anonymous (FR-059, FR-036) |
| Member or admin | Session cookie with a workspace role | Published releases, plus preview releases they may open, marked "Preview" (FR-036) |
| Identified reader | Identity token in `Authorization: Bearer <token>` (widget) | Published, plus entries targeted to any audience in the token (FR-045) |

Targeted content is never served on the public page, feed, or email, whatever the viewer (FR-052).

## Caching headers (D10)

| Response contains | `Cache-Control` | `Vary` |
|---|---|---|
| Anonymous public content only | `public, max-age=60` | `Cookie, Authorization` |
| Any preview content, or any identity-token content | `private, no-store` | `Cookie, Authorization` |

Every changelog response carries `Vary: Cookie, Authorization`.

## Endpoints

### GET `/api/public/changelog/{workspace_slug}/`

Changelog page data (JSON, used by the Space app loader).

- **404** if the changelog is not enabled, the workspace does not exist, or the instance flag is off (FR-065, US5-5).
- **200** body: `{ branding, releases: [ { id, name, version, version_slug, published_at, sections: [ { key, title, intro_html, items: [...] } ], reaction_counts, preview: false } ], next_cursor }`. Newest first. Paginated (Assumptions, feed length).
- Empty state when no release is published: `releases: []`, not an error (Edge Cases).
- Preview releases appear only for a member's session, with `preview: true` (FR-036).

### GET `/api/public/changelog/{workspace_slug}/releases/{version_slug}/`

- **200** release body as above, for the latest `ready` publication (D7). Archived or unknown: **404** (FR-013, US5-3).
- Snapshot content only; live work items are never read (FR-028).
- A preview request from a member returns `preview: true` and is `private, no-store`.

### GET `/api/public/changelog/{workspace_slug}/feed.xml`

- RSS 2.0 or Atom 1.0 (`?format=atom` selects Atom; RSS is the default). Built with `django.utils.feedgenerator`.
- Contains the 50 most recent published releases, newest first, each with full sanitised HTML notes (FR-034, US5-4).
- Never contains scheduled, approved, in-review or draft releases (FR-035).
- `Content-Type: application/rss+xml; charset=utf-8` or `application/atom+xml; charset=utf-8`.

### POST `/api/public/changelog/{workspace_slug}/subscriptions/`

Body: `{ "email": string }`.

- **202** always, to avoid revealing whether an address is subscribed.
- Sends a confirmation email with a link valid for 48 hours (FR-038).
- Rate-limited by the existing throttles (`plane/throttles`).

### POST `/api/public/changelog/{workspace_slug}/subscriptions/confirm/`

Body: `{ "token": string }`.

- **200** on success. **400** if the token is unknown or expired (US6-1).

### GET `/api/public/changelog/{workspace_slug}/unsubscribe/?token=...`

- **200** and immediate effect. Single-click, no login (FR-039).

### PUT `/api/public/changelog/{workspace_slug}/releases/{version_slug}/reactions/`

Body: `{ "entry_key": string, "emoji": string }`.

- Identified readers: keyed by user. Anonymous: keyed by the browser token in the `X-Changelog-Reader` header (D12).
- One emoji per reader per entry; a second send replaces the first, so it counts once (FR-046, US8-5).
- **204**. Never cached.
- Feedback is not part of this endpoint (see the widget contract).

### Common errors

- **404** for any content that is not visible to the caller, so the existence of targeted or preview content is not revealed.
- **429** from the throttles on subscription and reaction endpoints.

## Image URLs

Published notes reference Plane-hosted asset URLs only (FR-053). A reader's browser never requests a third-party or internal host from a published page. Image references whose copy failed keep their original link and are listed in the publish log for editors (FR-057); this is the one case where a reader's browser can contact an external host, and it is the case the spec accepts.
