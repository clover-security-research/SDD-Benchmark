# Reader and publisher contract

## Publisher configuration

Keep `window.DiscourseEmbed` and existing URL, topic, styling and legacy options. Add optional `readerToken` and `onSignInRequested` (a function on the publisher page). Keep signing keys on the publisher server. The token is a compact HS256 JWT with protected `kid`, `aud` equal to the configured forum origin, `host_id`, string `sub` as the stable publisher reader ID, `email`, `email_verified: true`, integer UTC `iat` and `exp`, and optional `name` and `avatar_url`. Require a positive lifetime within the admin maximum, default 24 hours and capped at 168. Permit up to 60 seconds of future issue-time skew, with expiry enforced at its boundary.

Send the credential only after the expected iframe announces readiness. Check source window and exact origin in both directions. The iframe sends sign-in requests only to its bound publisher origin. Invoke the callback when supplied, otherwise navigate the publisher to its configured sign-in URL. Show the sign-in control only when commenting and a sign-in flow are available.

## Proposed Core routes

| Request | Input | Result |
| --- | --- | --- |
| Existing GET `/embed/comments` | Article URL and legacy options | Cacheable feature shell with public comments or restricted count and teaser. Interactive exchanges require a resolved article URL. |
| POST `/embed/conversations/session` | Article URL and reader token, with validated embed context | 200 with scoped session and current reader capabilities, or visitor state for invalid credentials. |
| GET `/embed/conversations/comments` | Article URL and embed bearer | 200 with post-ordered visible comments, count and permitted controls, or count plus members-only teaser. |
| POST `/embed/conversations/comments` | Article URL, bearer and Markdown `raw` | 201 with created comment and current scoped list. |
| PUT / DELETE `/embed/conversations/comments/:id` | Article URL and bearer, plus `raw` for edit | 200 with updated scoped list. |
| POST `/embed/conversations/continuations` | Article URL and bearer after explicit reader action | 201 with short-lived, single-use redemption grant. |
| POST `/embed/conversations/continue` | One-use grant in a top-level form submission to a new tab | 303 to canonical topic after successful first-party login. |

Use authorization headers for bearer requests and private, no-store for session, reader and redemption traffic. Exclude assertions and grants from URLs and logs. Keep the publisher channel origin-bound with a server-derived article and host context, enforce same-origin API requests, and use the scoped grant as the dedicated redemption proof. Validate and authorize every action independently. A substituted resource or unreadable discussion must expose at most the agreed count and teaser on the bound article. Use 403 for disallowed actions, 404 for invalid or out-of-scope references, 422 for rejected post content, and 429 for throttling. Restricted response bodies omit per-comment fields and author information.
