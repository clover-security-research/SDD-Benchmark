# Space and widget contract

Register /{workspace_slug}/changelog before Space's generic project route. Render newest first by actual publication time then ID. Serve /{version_slug} below it, including historical aliases, and /feed.xml as application/rss+xml RSS 2.0 with stable release GUID, canonical URL, actual pubDate and full escaped public HTML for the latest 50 eligible releases. Honor configured Space basename. Show title, logo, accent and optional Back to product link.

## Projection

Use /api/public/workspaces/{slug}/changelog/ as JSON base. GET root and GET releases/{alias}/ return branding and releases with name, version, link, publication time, ordered sections (introduction, entries with stable ID, sanitized note, Plane image paths and aggregate emoji counts). Unknown, archived, disabled and fully hidden resources return 404 on direct access. Lists omit them.

1. Require enabled feature and changelog. Start with published editions only. For each release, section and item independently require empty targets or intersection with verified widget audiences. All ancestor checks must pass. Public pages, feeds and mail always use empty claims. Drop empty sections and releases before pagination, counts, snippets or notifications.
2. Add a separate no-store workspace preview for active Members/Admins on list, detail and widget with a Preview ribbon. Workspace page previews use internal access. Widget previews also apply audience checks. Never include previews in metrics, reactions, unread, feeds or delivery.
3. GET media/{id}/ checks the enclosing edition and visible placement or introduction on every request, including preview permissions. Stream private copies through Plane. Use authorized fetch and object URLs for restricted widget images. Never expose storage redirects or original URLs.
4. Cache only universal projections keyed by workspace, distribution revision, surface and cursor. Validate current gate and revision before serving, purge on launch, correction, disable, archive and count changes. Bypass shared caching for credentials, previews, tokens and personalized HTML. Use private no-store and clear client state, object URLs and pending responses on identity change, logout, expiry or revocation. Revalidate on open, focus and session events, with live invalidation for active panels. Fail closed on lost authorization.

## Embed

On enablement issue pcw_ plus 32 random hexadecimal digits. Provide a copyable snippet such as:

```html
<script async src="https://space.example/changelog.js"
        data-workspace="corvid" data-key="pcw_0123456789abcdef0123456789abcdef"></script>
```

The loader mounts a system-theme What’s new iframe. Validate message origin and source against the initialized parent/frame pair. Exchange proofs in memory, never query strings. Customer server example claims for a signed RS256 JWT:

```json
{"iss":"corvid","aud":"pcw_0123456789abcdef0123456789abcdef","sub":"customer-42","email":"lee@example.org","name":"Lee","audiences":["enterprise"],"iat":1800000000,"exp":1800003600}
```

Use current timestamps and sign from authenticated customer records on the customer server. Call window.PlaneChangelog.identify(token) after loader readiness and window.PlaneChangelog.reset() on logout. Verify fixed algorithm, configured workspace key, issuer, current embed audience, required fields and 0 < exp − iat ≤ 24 hours, iat ≤ now < exp. Reject mismatched embed key/workspace on every call. Discard invalid identity and refetch anonymously. Recheck current configuration on media and mutations. Bind any session handoff to origin, workspace, nonce and live Plane session.

| Method and relative path | Behavior |
| --- | --- |
| GET widget/entries/ | X-Plane-Widget-Key and optional bearer proof. Return latest 20 eligible item entries with release and section context, newest edition first, then placement order. Badge counts unread published entries in this window |
| POST widget/read/ | verified subject marks displayed eligible IDs read on open. Anonymous browser stores IDs locally by workspace |
| PUT entries/{id}/reaction/ | emoji replaces previous choice and returns visible aggregates. Use opaque signed anonymous browser identity or verified subject |
| POST entries/{id}/feedback/ | verified subject, request_id and message. Recheck visibility and selected project Intake. Create “Feedback on <release> — <entry>” with requester name, email, message and release URL. Return 201 or previous success on retry. Return 409 intake_unavailable and preserve text for retry on failure |
| POST subscriptions/ | email → generic 202 with throttling and no membership disclosure. Send single-use confirmation, valid 48 hours |
| POST subscriptions/confirm/ | atomically consume token from confirmation page. Reject expired, superseded or used token |
| POST subscriptions/unsubscribe/ | opaque recipient token, idempotent 204. Support one-click mail header and visible withdrawal link |

Throttle public writes, apply CSRF to cookie-authenticated changes and validate input lengths. Email contains only frozen public content and unsubscribe controls. Delivered messages remain unchanged after corrections or archive.
