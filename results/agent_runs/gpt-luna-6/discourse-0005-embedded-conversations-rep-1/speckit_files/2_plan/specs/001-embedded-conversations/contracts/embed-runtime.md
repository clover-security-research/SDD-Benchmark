# Embedded Conversation Runtime Contract

This contract describes the browser-facing behavior needed to integrate host authentication with the existing Discourse embed. Paths below are proposed route shapes for implementation; existing public reads (`GET /embed/comments`, `/embed/status`, `/embed/count`) remain compatible unless they contain personalized state.

## Public read behavior

- The host article URL must resolve to a registered `EmbeddableHost` and its associated topic.
- A reader who can read the topic category sees the normal embedded conversation. Current category permissions are evaluated on every load.
- A reader who cannot read the category receives no comment or author data and sees only the article's allowed comment count and the localized “Members can join this conversation” teaser.
- An unsigned reader can follow the host-configured sign-in destination. A host may instead supply a sign-in action through the same validated message channel.
- Public responses may use the existing short shared cache only when they contain no user-specific state. Personalized responses use private/no-store caching. Never place a reader token or personalized response in shared cache.

## Assertion exchange

`POST /embed/session`

Request JSON:

```json
{
  "embed_url": "https://publisher.example/articles/example",
  "assertion": "<compact-host-signed-jwt>"
}
```

The browser includes the publisher `Origin` header. Discourse checks the host registration, exact allowed origin, article URL, feature/host state, assertion signature and claims, and category access. See [reader-assertion.md](reader-assertion.md) for claim and signature details.

Success response (illustrative):

```json
{
  "session_token": "<short-lived-discourse-signed-token>",
  "expires_at": "2026-12-22T12:00:00Z",
  "user": {
    "username": "reader",
    "name": "Reader Name",
    "avatar_template": "/user_avatar/discourse.example/reader/{size}/..."
  }
}
```

The response includes only public profile fields required by the embed. It must not include the verified email, IP address, stable host subject, or signing key. Failed exchange returns an authentication error and leaves public reads available where permitted.

## Authenticated embed actions

The iframe holds `session_token` in memory and sends `Authorization: Bearer <session_token>` to host-scoped runtime actions. The server validates token signature, audience, expiry, host scope, linked user, feature/host state, current category permission, and current commenting setting for every operation.

- Read personalized conversation state using the existing embed read path with the resolved current user; always evaluate category access again.
- Create a reply using Discourse's native post creation path. The host-reader permission can permit replying when ordinary category topic creation is restricted, but it does not bypass normal trust-level, rate, length, content, or user-status checks.
- Edit/delete only the linked reader's own posts and only within the forum's normal time and permission limits.
- Reject comment creation if the host has disabled commenting since the composer was rendered. Return a stable unavailable response so the UI can hide the composer and explain the change.
- Treat all write and authenticated read responses as private/no-store. Authentication headers and tokens are never logged.

Implementation may use dedicated `/embed` routes, but it must invoke existing post services and create ordinary `Post` records. The runtime token must not grant general API access outside the host and embed actions.

## Open full discussion

An authenticated iframe requests a one-use handoff for its topic using the runtime token. Discourse returns a short-lived opaque handoff code. The browser submits that code in the body of a top-level POST to Discourse; Discourse consumes it once, establishes the normal forum session, and redirects to the topic. Do not put the code in the destination URL. A rejected or expired code must not establish a session.

The handoff is optional for a reader who has already authenticated directly with Discourse. The final topic request applies normal forum visibility checks.

## Host management and moderation

- Site administrators create hosts and assign one group to a host.
- A member of the assigned group can list/manage that host and its mapped article discussions; authorization derives from current group membership.
- Team members use standard moderation actions and flag handling. Host-specific policy limits their visibility and actions to that host's mapped topics; resulting actions appear in normal moderation history.
- The configured sign-in destination must pass the host's allowed URL policy before it is returned to the embed.
- Key rotation returns the new key once. Normal reads and serialized host settings never return key material.

## Feed input contract

The host configures an RSS, Atom, or sitemap URL. A scheduled poll rejects response bodies over 5 MB and processes at most 100 new entries in a check. It imports only canonical article URLs that belong to the host's registered URL policy. Existing entries update their associated article conversation. Initial feed setup does not page through older entries. The host management view exposes the last check time, status, entry count, and first 2,000 characters of the response, with output escaped for display.

An intranet host may fetch private-network feed and article resources only when its explicit per-host intranet option is enabled and the destination is associated with that host. Every URL and redirect is validated; a feed entry cannot use the exception to reach unrelated private services.

## Activity and CSV contract

The host activity view reports comments per article, distinct active commenters in the last 30 days, signed-in readers, and the proportion of those readers who opened the full discussion. The CSV contains one row per commenter in the chosen period and only public profile fields, comment count, and last comment time. Email, IP, assertion claims, host subject, and key data are excluded. Each report download is recorded in action history.
