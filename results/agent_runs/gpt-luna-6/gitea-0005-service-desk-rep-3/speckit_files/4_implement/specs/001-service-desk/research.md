# Research: Gitea Service Desk

The feature spec resolves its four product questions in the Assumptions section. No additional product clarification is required for this plan. The following implementation choices close the remaining technical decisions.

## Issue-backed requests and service metadata

**Decision**: Store request title, body, labels, assignees, state, milestones, projects, references and public replies using Gitea's existing issue and comment pipeline. Add service-desk records keyed by issue/repository IDs for intake source, reporter/participant addresses, request-specific lifecycle data, portal credentials and agent-only notes. Use the actual Gitea account as author when the sender matches an activated account email; otherwise use Gitea's non-signing Ghost identity with the external display name in the issue/comment original-author field and keep the email in the participant record.

**Rationale**: This preserves normal issue capabilities and standard issue events while adding the external identity and privacy fields that the issue model does not currently represent. Existing issue author fields support an original external display name, and `NewGhostUser` is Gitea's existing non-signing placeholder; neither is a durable participant/contact model, so the address remains in the desk participant record.

**Alternatives considered**: A separate ticket model would duplicate issue capabilities and break existing issue integrations. Putting all service-desk state directly on the issue row would mix feature-specific state into the shared issue schema and still would not provide participant or token ownership.

## Desk permissions and confidential visibility

**Decision**: Add a service-desk permission capability for selected agent teams and issue writers, and centralize request access checks in the service layer. Apply it to issue lists/views, search, attachments, REST routes and webhook payload selection. Desk grants must not increase normal repository or code permissions.

**Rationale**: Existing repository unit permissions grant access to repository units and do not model a desk-only team role. The requirement applies even to public repositories and every normal issue surface, so access cannot be enforced only in a new page.

**Alternatives considered**: Reusing repository read/write permission violates least privilege. Filtering requests only from the regular Issues page leaves direct routes, APIs, search and attachments available.

## Public replies, internal notes and integration events

**Decision**: Persist internal notes in a dedicated service-desk note record with an agent identity and request reference. Keep them out of ordinary comments and public notification flows. Expose them only through agent-authorized Desk views/API and a separately opted-in service-desk webhook event. Public replies use issue comments so watcher notifications and standard issue/comment events continue.

**Rationale**: Gitea's existing comment and webhook paths are shared with normal issues; a new private comment type would require every API, webhook, mailer and renderer to enforce the new visibility bit correctly. Isolating internal notes makes the customer boundary explicit.

**Alternatives considered**: Storing internal notes as regular issue comments risks disclosure through generic comment endpoints and webhooks. Storing public replies separately would bypass standard issue comment behavior and integrations.

## Incoming and outgoing email

**Decision**: Extend `services/mailer/incoming` to route desk intake addresses and request reply addresses through the existing IMAP worker. Use opaque per-desk intake keys and request-specific reply keys based on the configured incoming address template; verify the key, desk/request state, and sender address before processing. Accept account identity only when the sender matches a primary or activated secondary account email; retain all other contacts as non-signing participants. Persist processed-message identifiers to make IMAP retries idempotent.

**Rationale**: Existing email reply tokens are HMAC-protected but bound to a Gitea user ID and secret, so they cannot represent an external reporter or CC participant. The current incoming worker already detects automated replies, parses MIME, resolves references, and stores attachments.

**Alternatives considered**: Reusing user-bound reply tokens excludes customers without accounts. Matching only subject text is ambiguous and can attach replies to the wrong request. A separate mailbox polling system duplicates existing incoming-email configuration and lifecycle handling.

**Additional decision**: Send public replies to the current reporter and deduplicated CC participant list, with a request-specific reply address and the previous message as context. Agent replies and state notifications reuse Gitea's mailer; customer replies do not create Gitea users.

**Additional decision**: A participant reply to a closed request reopens it and increments the customer-reopen counter. This gives the spec's customer-reopened metric a concrete event and keeps active customer follow-up in the agent queue.

## Quick actions

**Decision**: Add a small Service Desk command parser for `/close`, `/reopen`, `/label <name>`, `/assign <username>` and `/escalate <owner>/<repo>` on standalone lines in agent-authored comments, including comments submitted through supported email-reply paths. Parse only after authorization and apply commands only after the comment is persisted. Do not execute commands from customer participants, quoted text or partial line matches; omit command lines from customer-facing reply delivery.

**Rationale**: Gitea has no existing general quick-action parser in the inspected code, and the spec requires a deliberately small service-desk action set. GitLab documents these familiar standalone slash-command patterns as quick actions.

**Alternatives considered**: Reusing ordinary issue text or trusting the command sender without service-desk authorization could change requests based on customer-supplied content. Applying actions before saving the comment violates the specified ordering and can leave an action without an auditable conversation entry.

## Email body and referenced-image handling

**Decision**: Normalize plain-text and HTML-only mail to safe readable content; remove active HTML and remote image references from rendered output. When enabled, fetch only referenced images server-side with the specified count and byte limits, short timeouts, redirect limits and private/link-local destination blocking. Store successful copies using repository attachment storage and show an explicit failure attachment for rejected or failed retrievals.

**Rationale**: The spec requires HTML-only readability and saved copies without browser-side third-party requests. Server-side URL retrieval must not become an unbounded internal-network fetch path.

**Alternatives considered**: Rendering original email HTML would allow unsafe markup and third-party tracking. Loading remote images in the browser violates the no-third-party-request requirement. Silently dropping failed images loses context needed by agents.

## Portal credentials and public intake

**Decision**: Issue one-time sign-in links for normalized participant addresses, store only a token digest, expire links after seven days and consume them atomically. The portal session is a signed, secure cookie containing the verified address and expires after 12 hours; it lists only requests where that address is the reporter or a participant. Reuse Gitea's configured captcha and attachment validation for enabled public forms.

**Rationale**: Address proof must be independent of Gitea account existence, single-use and limited to the verified address. The 12-hour session lifetime is an implementation choice to bound the proof after link redemption; it is not a product requirement and can be tuned if repository policy requires.

**Alternatives considered**: Reusing password-reset tokens couples portal access to account existence and account recovery. Persisting raw link tokens unnecessarily increases credential exposure. Reimplementing captcha or attachment rules would diverge from instance configuration.

## Settings, audit, metrics and escalation

**Decision**: Persist the instance-wide default-off enablement in the existing system settings store so administrative changes can be audited. Persist per-repository settings and selected agent teams in service-desk records. Record settings changes through the audit service. Derive source counts and escalations from request metadata; persist first-response time and customer reopen count when their state transitions occur. Create escalation issues in an owner-validated service operation that records the requesting agent and never broadens that agent's repository permissions.

**Rationale**: These values are runtime-administered and auditable rather than deployment-only configuration. Existing issue and audit services provide compatible lifecycle integration.

**Alternatives considered**: A static config-only enable switch cannot produce the requested audit record for changes. Granting the agent temporary normal repository access violates the desk-only access requirement.

## Prior art and repository references

- GitLab's [Service Desk workflow](https://docs.gitlab.com/user/project/service_desk/) confirms the established issue-backed ticket pattern and email replies.
- GitLab's [external participants guidance](https://docs.gitlab.com/user/project/service_desk/external_participants/) documents multiple email participants and private agent communication as separate concerns.
- GitLab's [quick actions reference](https://docs.gitlab.com/user/project/quick_actions/) provides prior art for standalone slash-command actions.
- Gitea's prior [create issue via email proposal](https://github.com/go-gitea/gitea/issues/6226) identified incoming email as a prerequisite for Service Desk; the older [email interaction proposal](https://github.com/go-gitea/gitea/issues/2386) describes mail reply correlation.
- Current Gitea paths inspected: `services/mailer/incoming/`, `services/mailer/mail_issue_common.go`, `services/mailer/token/`, `services/issue/`, `services/attachment/`, `models/issues/`, `models/perm/access/`, `models/repo/repo_unit.go`, `services/webhook/`, `services/audit/`, `routers/web/` and `routers/api/v1/`.

