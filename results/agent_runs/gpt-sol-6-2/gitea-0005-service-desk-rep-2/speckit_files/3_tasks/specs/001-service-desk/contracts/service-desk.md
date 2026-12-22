# Service Desk Interface Contracts

## Visibility and actions

| Caller | Contract |
| --- | --- |
| Anonymous or unrelated account | Can submit at an enabled form when captcha passes. Protected request, comment and attachment reads return the same missing-object response as an absent resource. Listings, search, counters, project cards, feeds, webhooks and previews disclose no protected data. |
| Verified mailbox participant | Instance portal shows that mailbox's requests across desks. Read public conversation and files, submit public replies and allowed uploads. A reply to a closed request reopens it. Access is checked per object, including downloads. |
| Signed-in reporter | My requests lists reporter matches for primary and activated secondary addresses, once per request. Public request access uses the same participant projection and current verified account addresses. |
| Agent | Desk tab shows open requests with reporter, last activity, assignee and labels. Filters are unassigned, mine, waiting on customer and escalated. Agents can self-assign, manage permitted issue fields, edit titles, add internal notes and reply publicly. |
| Repository admin | Configure desk enablement, eligible organization teams, acknowledgement, web form, forwarding alias and remote image preference. Surface route collisions and unavailable mail configuration in settings. |
| Operator | Inspect per-desk counters, median first reply time, audit changes and debug metadata. |

Use a public/internal selector for agent replies. An authorized standalone unquoted command line supports `/close`, `/reopen`, `/label <name>`, `/assign @user` or `/escalate <owner>/<repo>`. Save the comment before processing commands. Leave customer commands and quoted commands inert. Escalation requires an approved title, summary and label selection. For email, the unquoted non-command text supplies the summary and the agent's own request context identifies the approved title and labels. Show failures in agent context.

## Browser routes

Use a repository `/{owner}/{repo}/desk` queue, a repository settings panel and a public `/{owner}/{repo}/desk/new` form. The form accepts name, email, subject, description and files. Use the standard captcha and upload validators with desk-restricted staging. The instance `/service-desk` portal accepts an address and gives the same sign-in response regardless of matching requests. Its emailed link opens a confirmation page, and a POST redeems the link into a secure, portal-scoped cookie. Use the standard CSRF controls. Portal request views and downloads stay under the same authorization policy. Avoid signed storage redirects for protected files and send a private, non-cacheable response.

## Mail

- Resolve `desk-<owner>-<repo>` and `desk-<owner>-<repo>-<index>` in the configured reply-address pattern as exact addresses. Preserve personal reply and unsubscribe dispatch. Disable colliding desk routes until resolved.
- Read routing recipients independently of original To/Cc. Ignore automatic mail. Resolve direct request replies or known same-desk In-Reply-To and References values. Conflicting references or a missing request address result in rejection without creating a new issue. An existing participant may reply at the request address. An unknown sender must present valid same-request outbound thread context before becoming a CC.
- Accept From for customer attribution. Privileged commands require verified agent proof, matching sender and current agent permission. Deliver an agent-only reply capability through agent notifications. Treat unverified agent-address mail as customer mail only when it otherwise qualifies.
- Acknowledgements go to reporter and eligible participants and include request number and portal access instructions. Participant updates use the instance sender with desk display name and request-specific Reply-To. Agent public reply mail places the preceding public message below the reply. Close/reopen produces state mail. Eligible agent watchers receive ordinary issue notifications for intake and public replies. Send separate recipient copies so addresses and agent capabilities stay private.
- Prefer readable plain text and convert HTML-only messages to Markdown. Resolve referenced CID images and eligible remote images to protected attachments. The default is 20 remote images per message, 5 MB each and a 10-second timeout, with lower existing upload limits still applying. Use a local fallback for unavailable images and ensure the agent browser never loads original image URLs.

## API v1

Proposed repository prefix `/api/v1/repos/{owner}/{repo}/service-desk`. Apply existing token scopes plus object and role policy.

| Method and suffix | Role and success |
| --- | --- |
| GET `/requests` | Agent. Paginated issue projections with source, reporter, queue state, activity and escalation summary, 200 with `X-Total-Count`. Supports queue filters. |
| GET `/requests/{index}/participants` | Agent. Paginated reporter and CC records with email and join origin, 200 with `X-Total-Count`. |
| POST `/requests/{index}/participants` | Agent. Add validated email as CC, 201 with record. Existing membership is idempotent and returns 200. |
| POST `/requests/{index}/escalation` | Agent. Accept target repository, approved summary, title and labels. Return 201 with reference, title and state, or 200 for a retry of the same linked target. Conflicting target returns 409. |
| GET / PATCH `/settings` | Repository admin. Read or update optional enablement, teams, acknowledgement, form, forwarding alias and images fields, 200. |

Return normal Gitea validation errors for malformed input, 404 for invisible resources, and 403 for a forbidden action on a visible resource. Existing issue/comment integrations retain authorized access using the same object policy. API request and response structs belong in `modules/structs/` with Swagger registrations. Keep internal note mutations and reads restricted to agents.

## Engineering and events

The engineering issue contains the reviewed title, summary, mapped or newly created labels, and a link that requires desk authorization. The requester sees engineering reference, title and current state only within the agent workspace. The target repository's existing issue disclosure rules apply there. New engineering comments with author attribution and closure appear as internal notes. Engineering reopen updates linked state.

Publish desk created, replied and escalated events after commit. Explicitly authorized integrations receive scoped issue identifiers and role-appropriate data. Ordinary issue/comment events for protected issues apply the same policy. Generic hooks without an authorized principal receive no protected event. Internal notes stay in agent-only views. Recheck revocable grants before queued delivery.
