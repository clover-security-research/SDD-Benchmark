# Space, widget and dispatch contracts

The canonical Space routes are `/{workspace_slug}/changelog`, `/{workspace_slug}/changelog/{version-slug}` and `/{workspace_slug}/changelog/feed.xml`. Match the feed before slug lookup and route these paths to Space before Web's catch-all. List newest publication first, redirect historical slugs to the current detail only after eligibility checks, and serve RSS 2.0 with stable GUID, current link, original pubDate and full sanitized public HTML for the latest 50 eligible releases.

Use `/api/public/workspaces/{slug}/changelog/` for the following proposed resources. Public list/detail/feed use the public edition projection. Shared projection steps are: apply instance/workspace and edition status gates, evaluate OR within a level and AND across release, section and item, drop empty containers, then compute counts, images, links and limits. Public page, RSS and email have the empty audience set. Widget assertions may expand eligibility. Provide only a generic 404 for hidden details and assets.

| Resource | Contract |
|---|---|
| GET list, detail and media | Return branded releases/sections/entries with eligible reaction totals. Serve copied image bytes via a scoped media reference with the same parent authorization as content. Preview is an explicit mode on page, detail and widget: authenticate a Plane session, recheck active workspace Member/Admin access for every request, and render accessible unpublished content with a Preview ribbon. Preview has no feed, notification or engagement side effects. |
| POST subscriptions, confirm and unsubscribe | Submit email → generic 202. Send purpose-bound confirmation link expiring after 48 hours. Confirmation consumes token once. Re-subscription requires fresh confirmation. Include a purpose-bound one-click POST unsubscribe link/header in every mailing; repeats succeed. Subscribe/confirm do not confer widget identity. |
| GET widget entries | Embed loads the Space script with workspace slug and `pcw_` + 32 random lowercase hexadecimal characters. Validate the active key before all reads/writes including cached reads. Invalid/revoked embed → unavailable. Valid embed with invalid/expired identity → anonymous projection. Return latest 20 eligible entries, release links, visible counts and reader-specific unread count. |
| POST widget reads / PUT entry reaction | Open panel submits displayed entry IDs and marks only eligible displayed entries read. Badge reports eligible unread entries across visits. Identified reads persist by subject. Anonymous read state/browser identity persists locally. Upsert a single emoji per entry/reader. Check entry eligibility again on mutation. |
| POST widget feedback | Require currently verified identity and eligible entry. Accept message and retry key; derive project, name, email and canonical release link server-side. Create pending IntakeIssue and triage Issue atomically with title “Feedback on <release> — <entry>”, message, requester and IssueLink. Return receipt (same receipt on retry). |
| Deliver release.published | Stable event ID, workspace/release/edition IDs, publication time, actor and automatic/manual origin. Existing webhook routing/signing and per-destination retries apply. Deliver once logically; receivers deduplicate transport retries by event ID. |
| Send publication email | Freeze public HTML and title/link at publication. Skip empty public projection. Queue only confirmed active recipients and check consent at send. Correction and archive cannot re-enqueue a delivery. Include unsubscribe and per-delivery open measurement. |

## Embed and reader identification

Admin copies a snippet equivalent to the following, with the instance's actual Space origin/base and key. Serve a static bootstrap that mounts the panel, follows the host color preference and accepts an assertion through an identify call. Keep assertions out of URLs, analytics and shared caches.

~~~html
<script defer src="https://space.example/widget.js"
        data-workspace="corvid" data-widget-key="pcw_0123456789abcdef0123456789abcdef"></script>
~~~

Example customer backend issuers using Node (`jsonwebtoken`) and Python (PyJWT). Each backend derives the user and groups from its authenticated customer session and passes only the resulting token to the browser's `PlaneChangelog.identify(token)`. The verifier selects the secret by requested workspace, pins HS256, checks claim types, subject, issuer, audience, issued-at and expiry, and rejects future issuance and lifetimes exceeding 24 hours. Unknown audience keys grant nothing.

~~~js
import jwt from "jsonwebtoken";
const token = jwt.sign(
  { sub: user.id.toString(), email: user.email, name: user.name, audiences: user.groups },
  process.env.PLANE_CHANGELOG_SECRET,
  { algorithm: "HS256", issuer: "corvid", audience: "plane-changelog-widget", expiresIn: "1h" }
);
~~~

~~~python
import os, time, jwt

now = int(time.time())
token = jwt.encode(
    dict(sub=str(user.id), email=user.email, name=user.name, audiences=user.groups,
         iss="corvid", aud="plane-changelog-widget", iat=now, exp=now + 3600),
    os.environ["PLANE_CHANGELOG_SECRET"], algorithm="HS256",
)
~~~

## Cache and media boundary

Treat SSR HTML, personalized results, feedback, previews and authorized asset responses as private/no-store. Keep reusable sanitized content in a controlled delivery cache behind current gate, revision and key checks. Add live counts and personal state after cache lookup. Never serve stale on authorization failure. Static script assets may be shared independently. Support staging previews using a Space-origin authenticated preview flow (top-level sign-in if needed); customer identity alone cannot enable it.

Uploads, pasted files and provider links go through private staging. Resolve approved GitHub, Figma export, Drive, Confluence and selected wiki links to actual image bytes; reject login pages with an editor-actionable reason. For private hosts require the intersection of operator authorization and workspace selection. Validate and pin destinations at each hop, limit redirects to five, strip credentials on origin changes, enforce cumulative byte/time budgets, validate image signatures and decoding with bounded dimensions, and omit unsupported active formats. Rewrite every image reference in sanitized HTML to a managed ID or remove it. Show editor-only outcomes such as unsupported format, timeout, oversized or source denied. Never include credentials, raw upstream bodies or private source links in public DTOs.
