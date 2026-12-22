# Service Desk Interface Contracts

Routes and field names are proposed for implementation. The existing repository index identifies a request within its desk.

## Access by Surface

| Surface | Authorized agent | Verified participant | Everyone else |
|---|---|---|---|
| Desk tab and repository issue views | Full request. Use one shared permission predicate for repository admins, Issues writers and granted team members. | Hidden. Use portal or My requests. | Hidden. |
| Portal and My requests | Participant rights when the verified mailbox participates. | Own requests, reporter display name, public conversation and public files. May reply and attach. | Generic link-request response and sign-in only. |
| Direct request, comment, reference or file | Evaluate request permission and message visibility for the selected surface. | Public items through participant-scoped routes. Participant rosters and escalation links stay agent-only. | Missing-object response, including for valid guessed IDs. |
| Search, lists, projects and activity | Include authorized records with safe counts and snippets. | Scoped portal list. | Omit requests, identifiers, counts and summaries. |
| Repository code, PRs and engineering issue | Apply existing repository authorization. Desk-only agents see the escalation projection in the desk. | Standard access for independently permitted resources. | Standard repository visibility. |

## Repository and Portal UI

- `/<owner>/<repo>/desk` opens the agent queue with reporter, last activity, assignee, labels and the open-request filters Unassigned, Mine, Waiting on customer and Escalated. The request view supports issue metadata, public reply, internal note and escalation. Show target, title, summary, label names and link in the escalation preview.
- Repository settings let admins manage activation, agent team grants, acknowledgement, web intake and remote downloads. Disabling intake preserves the existing workspace.
- `/<owner>/<repo>/desk/new` displays the optional account-free form. Accept name, email, subject, description, staged attachments and configured captcha proof. An accepted submission returns a generic confirmation and sends the acknowledgement. Disabled intake or failed validation creates no records.
- `/-/desk/portal` accepts a mailbox and returns the same confirmation regardless of history. Send a random, expiring link with default seven-day lifetime. The landing view requires explicit redemption via POST so link previews can load without consuming the token. Redeem once, issue a scoped session with expiry at or before the proof expiry and redirect to a clean URL. The verified mailbox can list, view, reply to and use public attachments on participating requests across desks. My requests uses the signed-in user's current verified addresses.
- Keep authenticated mutations within existing CSRF, attachment size/type and abuse-limit conventions. Expired or redeemed proof fails without disclosing request existence.

## Mail

- The configured reply-address formatter accepts `desk-<owner>-<repo>` for intake and `desk-<owner>-<repo>-<index>` for request replies. Resolve exact candidate identities under current names, including names with hyphens and numeric suffixes. Reject ambiguous, malformed, cross-desk or conflicting targets before any mutation. Plain desk mail threads on a recognized outbound In-Reply-To or References identifier from that desk. A recognized foreign reference cannot authorize a cross-desk reply. Previously generated ordinary reply and unsubscribe tokens continue through their existing handlers.
- Ignore automated messages. Apply existing incoming mail extraction and attachment limits. For supported recognized deliveries, deduplicate before any mutation or acknowledgement. Prefer stable upstream IDs or Message-ID with desk and sender scope, with a digest of the original message as a fallback where no stable ID exists.
- Use separate acknowledgement and outbound copies per participant, with configured From mailbox, desk display name, request Reply-To, and participant-safe content. Quote the previous visible message on public replies. Notify only currently authorized agent watchers through the normal notification path.
- Parse standalone action lines from unquoted web or mail content. Support close, reopen, label, assign and escalate. For mail, an authenticated agent requests a short-lived, single-use command Reply-To address on the desk workspace, separate from the customer reply address. Bind its opaque proof to agent, verified mailbox and request, and verify and consume it with the saved message. Recheck current agent privilege before each action. Invalid or expired proofs on command addresses cause no privileged writes. Ordinary mail uses customer reply rules even when the From matches an agent. Email escalation takes its summary from unquoted, non-command lines.
- Sanitize HTML text and replace image sources with local attachment references or readable placeholders. Fetch eligible remote images asynchronously through the instance egress policy with a 10-second deadline per image and defaults of 20 images and 5 MiB each. Recheck policy on redirects. Expose bounded diagnostics only to agents.

## API v1 and Events

| Method and path under `/api/v1/repos/{owner}/{repo}/desk` | Contract |
|---|---|
| GET `/requests` | Paginated agent queue. Accept state and queue filters. Return issue reference, reporter, activity, assignments, labels, waiting state and optional escalation projection. |
| GET, POST `/requests/{index}/participants` | Agent and appropriate token scope. List reporter and CC records. Add validated mailbox and optional name as CC, idempotently. |
| POST `/requests/{index}/escalation` | Accept target owner/repo and nonempty summary. Require same owner and internal issues enabled. Return target reference, title and state. Duplicate attempts cannot create another target issue. |
| GET, PATCH `/settings` | Repository admin and existing token scope. Read or update enabled, agent team IDs, acknowledgement, form enabled and remote images enabled. |

Existing issue and comment endpoints use the same request visibility and write rules, with an explicit public/internal mode for desk comments. Match Gitea API conventions for pagination, tokens, missing or hidden objects, validation errors and conflict responses. Document routes and fields in generated Swagger.

Emit desk creation, reply and escalation events alongside applicable standard issue/comment events through the existing notifier. Desk webhook delivery requires explicit desk authorization and its own visibility setting. Evaluate that authorization at dispatch and delivery, including retries. General hooks omit protected updates unless authorized. Public-mode integrations receive only the public conversation projection. Internal notes, routing, roster, escalation and diagnostics require explicit agent-level visibility. Prevent hidden links, mail proofs and attachment URLs from appearing in deliveries outside their authorized audience.
