# Embedded Conversations interfaces

## Publisher and iframe

Keep the existing `DiscourseEmbed` article URL, topic ID, styling and sizing options. Require a persisted host-owned article mapping for protected operations. In an ambiguous match use the existing read-only flow. Keep the existing full-app option compatible.

A versioned ready message lets the publisher page request a fresh assertion from its own server and send it to the iframe. Verify exact origin and source window in both directions and use explicit target origins for auth messages. Use the registered article origin and current matched host. The configured sign-in URL opens the publisher's flow, or a versioned sign-in request message triggers the configured publisher callback.

Assertion v1 uses HS256 with the selected host's key ID (`kid`). Required claims are version, forum audience (`aud`), host ID, stable subject (`sub`), verified email, assertion ID (`jti`), issued-at and expiry as UTC epoch seconds. Optional claims are display name and avatar URL. Validate claim types, bounded lengths, clock and maximum lifetime (default 24 hours, configurable up to 168), and match the forum audience and registered host. Reject unknown versions and key IDs. Treat invalid, expired and wrong-host assertions as visitor reads with signed-in actions denied. Keep credentials in request bodies or authorization headers and exclude them from logs.

## Reader operations

These are proposed route names under the existing `/embed` namespace. Use same-origin iframe requests and private, no-store responses for session and reader operations. Authorize with the opaque iframe bearer. Cookie-authenticated first-party forms retain native CSRF checks.

| Operation | Inputs and results |
| --- | --- |
| `GET /embed/comments` | Existing article and display parameters. Public comments or a restricted teaser with published visible-reply count. Enabled UI offers **Sign in to comment** or the composer after authentication. |
| `POST /embed/session` | Article locator and assertion. Returns bearer, expiry and reader display identity after verification, or first-party ownership confirmation instructions when an existing account needs verification. Continue with a fresh assertion following completed linking. |
| `GET /embed/conversation` | Article locator and bearer. Current reader identity, ordered eligible comments, counts and action eligibility, or restricted teaser. |
| `POST /embed/comments` | Article locator and raw Markdown. Returns 201 for a created post, or 202 with an author-only held confirmation. |
| `PUT /embed/comments/:id` | Article locator and raw Markdown. Returns updated rendered comment on success. |
| `DELETE /embed/comments/:id` | Article locator. Returns 204 after successful deletion. |
| `POST /embed/continuations` | Article locator and bearer. Returns one-time short-lived grant for first-party forum handoff. |
| `POST /embed/continue` | Top-level grant submission. Stage a first-party CSRF-protected confirmation when required, consume the grant once, then redirect to the server-selected topic. Existing different-account sessions require explicit switching. |

Use standard validation, authentication, permission, missing-resource and rate-limit responses. Cross-host or invisible resources return generic errors without private post metadata. Recheck current visibility before sending comment bodies in all responses. Require the configured minimum trust level (default 0) for embedded replies. The only category posting exception applies to eligible embedded replies.

## Host management, moderation and reporting

Admins create/delete hosts and assign ordinary groups in Admin > Embedding. The authenticated **Embedding** user-menu link lists currently assigned hosts, with team-safe settings, newest feed status, key generation/rotation and reports. Use native same-origin forum auth and validation. Restrict team destination choices and submitted IDs by current topic creation rights. Return a new key only in the private generation/rotation response. Feed status exposes check time, HTTP status when known, parsed entry count when available and sanitized diagnostic.

Project the native review queue and permitted actions for readable originating-host topics. Permit flag resolution and applicable hide, delete, close/open, pin/unpin and unlist/relist actions through existing moderation semantics. Apply the same checks to direct actions and queue entries. Preserve independently granted forum authority. Staff history identifies the actor and target. Reader notices use “the moderators.”

Dashboard defaults to the last 30 days and reports per-article and total comments, active/unique commenters, distinct signed-in readers and percentage of signed-in readers who completed a handoff during the reporting period (0% with an empty denominator). CSV accepts a UTC date range with inclusive start and exclusive end and returns one row per commenter for readable host articles. Columns are `username,display_name,avatar_url,comment_count,last_comment_at`. Use CSV escaping and guard spreadsheet formula cells. Exports and reports exclude emails, IPs and private profile fields.
