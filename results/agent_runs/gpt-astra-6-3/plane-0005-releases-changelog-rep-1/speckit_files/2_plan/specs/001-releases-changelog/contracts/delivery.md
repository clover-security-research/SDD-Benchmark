# Reader and integration contracts

## Space and selection

Mount GET `/{workspace_slug}/changelog`, `/{workspace_slug}/changelog/{version-slug}` and `/{workspace_slug}/changelog/feed.xml` relative to the Space basename. Use public JSON under `/api/public/workspaces/{slug}/changelog/` with GET releases/, releases/{slug}/ and media/{opaque_id}/. List newest actual publication first with stable UUID tie-breaker and cursor. Detail and aliases return 404 when hidden or archived. RSS 2.0 uses permanent GUIDs, canonical links, escaped full formatted public notes, absolute owned media links and scheduled date if present, otherwise actual date. Select newest 50 after filtering.

At every request check active gates, workspace and publication state. Require intersection with at least one live audience ID at each restricted release, section and item level. Public channels supply an empty set. Filter entries before section introductions, counts, titles, links, limits and notifications. Drop empty ancestors. Aggregate reactions only on surviving entries, never expose reader records. Authorize private media against the same visible parent on every fetch, including section images. Use authenticated blob fetches for restricted images. Never issue reusable storage URLs.

Cache public fragments by workspace, publication and visibility/content revision only behind live checks. Increment revision transactionally on gate, branding, correction, audience, publication, reaction and archive changes. Revalidate public responses before reuse. Private responses use private, no-store. Evict client data on session change and refetch on page restoration. Use commit-triggered invalidation and revalidation on navigation, focus and minute boundaries.

## Preview

A separate authenticated GET `/api/workspaces/{slug}/changelog/preview/` with optional release ID returns live unpublished projections to current Members/Admins, including restricted entries, with preview=true. Merge by ID on list/detail and staging widget with Preview ribbon. For unpublished detail render only after session verification, otherwise ordinary 404. Keep preview media session-bound. Staging popup exchanges Plane session for a single-use code bound to workspace, origin and nonce, then a short-lived preview session with membership rechecked. Keep preview out of shared caches, RSS, tracking, read state, reactions, email and feedback.

## Widget

On enablement issue pcw_ plus 32 random lowercase hex digits. Example customer markup (substitute Space host and basename):

```html
<script defer src="https://space.example/widget.js" data-workspace="corvid"
  data-key="pcw_0123456789abcdef0123456789abcdef"></script>
```

The loader hosts a What's new iframe following prefers-color-scheme. Validate message origin and source in both directions. Send key via X-Plane-Widget-Key on every widget request including media. Check workspace and current key before cache access, return 403 on mismatch. On rotation invalidate active panels via revision revalidation. Never place identity tokens in URLs or persistent browser storage.

Customer backend example using PyJWT, with values derived from authenticated customer records:

```python
jwt.encode({"iss": "corvid", "aud": "plane-widget", "sub": str(user.id),
            "email": user.email, "name": user.name, "audiences": ["enterprise", "beta"],
            "iat": now, "exp": now + 3600}, workspace_secret, algorithm="HS256")
```

Use integer Unix seconds. Deliver via authenticated customer endpoint to loader identify(token), call logout() on sign-out. Send as Bearer. Pin algorithm, workspace issuer, audience, required fields and signature with separate workspace secret. Require issued time no later than now, future expiry within 24 hours of issue and now. Invalid proof falls back to anonymous reads only with anonymous privileges. Abort outstanding requests, discard stale responses, clear personalized state and reload on identity changes or expiry.

Relative to public JSON base:

- GET widget/entries/ returns unread_count and latest 20 visible items in publication then layout order, each with entry ID, release name/version/link, section, formatted note, authorized media, reaction totals, own reaction and read flag. Anonymous clients compute unread locally.
- PUT widget/entries/{id}/read/ on opening persists identified reads across devices. PUT widget/entries/{id}/reaction/ with emoji upserts one reaction, including for a server-issued opaque anonymous identity stored locally.
- POST widget/entries/{id}/feedback/ with message and request_id requires verified identity. Return 201 on Intake creation titled “Feedback on <release> — <entry>” with requester name/email and release link. Return 409 feedback_unavailable with explanation for absent, disabled or foreign destination. For restricted items use a widget deep link that rechecks identity. Reauthorize visibility on all actions, returning 404 for hidden entries.

## Subscription and events

POST subscriptions/ with email returns generic 202. Rate-limit signup and widget writes. Confirmation link opens a page that POSTs to subscriptions/confirm/ with opaque token, consumed once before 48 hours. Expiry or reuse returns 410. Include one-click opt-out in every message via subscriptions/unsubscribe/ with opaque token, idempotent 204 POST and direct link for readers. Mail uses public projection and stable release links. Delivered copies remain after archive.

Workspace webhook event release.published contains event_id, workspace_id, release_id, publication_id, published_at and scheduler/actor reference. Route only to subscribed workspace sinks with a stable event ID on retry. No note bodies or private media. Corrections, preview and archive produce no publication event.
