# Contract: Public and email-facing pages

Controllers: `AccessRequestPageController`, `AccessRequestDecisionController`. All routes are under `/apps/files_sharing/access-request/` and are `#[PublicPage]`. No page reveals more than the request card of its own item.

| Method | Path | Behaviour |
|--------|------|-----------|
| GET | `card/{fileId}` | Logged-in card page (target of the `/f/{id}` hand-off). Redirects to the item if the user has access. |
| GET | `public/{fileId}` | Request form for logged-out visitors. `AnonRateLimit` on metadata. 404-equivalent "no longer exists" content for unknown, trashed or disabled. |
| POST | `public/{fileId}` | Submit. Fields: `name`, `address` (email or Cloud ID), `level`, `message`. `AnonRateLimit` 20/hour per address, plus per requester identity and per item. Always the same response ("Request sent") for a given input shape. Sends confirmation mail. |
| GET | `status/{secret}` | Status page: state, level, deciders' display names, "as deciders see it". Never offers decisions. |
| POST | `status/{secret}/withdraw` | Withdraw if pending. |
| GET | `decide/{token}/{action}` | Confirmation page only (action: `approve`, `approve_view`, `decline`). Makes no state change. Sends `Cache-Control: no-store`, `X-Robots-Tag: noindex`. Shows "Already answered by <name>" if applicable. |
| POST | `decide/{token}/{action}` | Applies the decision as the decider bound to `token`. The decider identity is never read from request parameters. Re-checks Share permission and the permission cap. |

## Mail contents

- Decider mail: requester name (marked unverified for non-account requesters), message as escaped text, level, three buttons (links to the GET confirm page), and a link into Files.
- Requester mail: "See your request" status link; sent for every requester type. Rule-approved email requesters get the share link here and **only** here (never in the HTTP response).
- All values are escaped through `IEMailTemplate`; line breaks are preserved as plain text.

## Login page

Core login renders "Don't have an account here? Request access" only when the master switch is on and `redirect_url` resolves to `/f/{numericId}`. Link: `public/{fileId}`.

## Notification subjects (files_sharing Notifier)

`access_request_new` (to deciders, with Approve / Approve as View / Decline actions bound to the OCS decision endpoint), `access_request_answered` (to requesters), `access_request_expired`. Objects are keyed on the request id so they can be dismissed on decision or withdrawal.
