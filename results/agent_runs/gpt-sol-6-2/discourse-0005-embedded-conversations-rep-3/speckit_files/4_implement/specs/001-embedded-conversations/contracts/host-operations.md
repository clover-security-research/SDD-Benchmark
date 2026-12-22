# Host operations contract

Admin access continues through the existing Embedding configuration. Add an **Embedding** profile-menu item for current host team members, linking to a scoped host index and host page. Use normal forum session and CSRF protections on management endpoints. Server checks also cover direct requests, download and review actions.

| Proposed host resource | Access and behavior |
| --- | --- |
| GET `/embedding/hosts` and `/embedding/hosts/:id` | Admin or current team. List authorized hosts and show editable settings, feed status, metrics and action capabilities. |
| PUT `/embedding/hosts/:id` | Change commenting, sign-in URL, feed URL, destination category and operator-enabled intranet toggle. Validate actor's topic creation permission for team category changes at write time and limit the selector accordingly. Admin-only provisioning, team assignment and network approvals use admin routes. Return updated safe fields. |
| POST `/embedding/hosts/:id/keys` | Generate or rotate, returning 201 with key ID and plaintext once in a no-store response. Show only safe key status afterward. |
| GET `/embedding/hosts/:id/commenters.csv` | Authorized, audited, no-store download for site-local start and end dates. Default 30 days. One row per eligible user, with `username,display_name,avatar,comments_count,last_commented_at`. Escape spreadsheet formula values. |
| Existing review and topic actions | Scope listing, detail, counts and allowed operations to currently authorized host discussions. Offer flag resolution, hide, delete, close, pin and unlist where applicable. Retain ordinary independent moderation permissions. |

The last feed check exposes time, status, entry count and at most 2,000 characters of safe diagnostic text. Use sanitized structured summaries and omit sensitive response content when it cannot be safely redacted. RSS 2.0, Atom 1.0 and sitemap feeds are checked at the site interval, default 15 minutes and minimum five. Stream at most 5 MB of decoded feed content and admit at most 100 new matching articles per check. Only authorized article URLs qualify. Changed entries refresh the existing opener. Private destination approval is checked independently for each feed, article and image request.
