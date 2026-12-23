# Research: Support Desk

## Decisions

### Feature placement and shared email integration

**Decision**: Implement Support Desk in core under a `SupportDesk` namespace. Add a narrow, feature-gated route in `Email::Receiver` that resolves desk ticket references before the generic group inbox fallback. Reuse incoming email validation, duplicate Message-ID prevention, user matching/staging, and existing post/email infrastructure.

**Rationale**: The requested behavior relies on group inbox email routing and adds a separate portal boundary; local code search found no existing plugin hook that can preempt generic group matching safely. `Email::Receiver#process_internal`, group destination resolution, and `create_group_post` are the relevant seams in `lib/email/receiver.rb`. `Email::MessageIdService` handles reply header matching, while `IncomingEmail` persists sender/recipient metadata and idempotency state.

**Alternatives considered**: A standalone plugin would avoid core ownership but cannot reliably prioritize desk references before group handling without changing or overriding shared mail processing. Replacing the existing receiver would duplicate validation, staging, and idempotency behavior. Both add more risk than a guarded branch in the current pipeline.

### Ticket persistence and conversation representation

**Decision**: Link one Support Desk ticket record to one group private-message topic. Public conversation entries remain ordinary posts. Store internal notes in a separate table and merge notes into the staff ticket view and agent transcript only.

**Rationale**: The spec requires each ticket to remain an existing group conversation while guaranteeing that internal notes never enter customer-facing content. Separate note records make customer serialization and mail selection explicitly public-only and avoid changing post visibility semantics. Ticket-owned data such as reference, status, priority, due times, and assignee does not belong in generic topic fields.

**Alternatives considered**: Storing internal notes as posts with a custom flag risks disclosure through generic topic serializers, notifications, search, exports, and email. Creating an entirely separate conversation system would not satisfy the existing-group-conversation requirement and would duplicate post behavior.

### Email identity and ticket routing

**Decision**: Match senders through existing primary and secondary user-email lookup; use existing staged-user creation where no account email matches. For each addressed desk, prefer an email-header match constrained to that desk's ticket, then parse a valid desk reference from the subject only when no header match exists. Treat an invalid or foreign desk reference as no reference and start a new ticket. Do not add requester or participant identities to the desk group as a side effect of portal access.

**Rationale**: This follows FR-006 through FR-009 and the documented precedence edge case. Existing `Email::MessageIdService.find_post_from_message_ids` recognizes standard and Discourse-generated message IDs; existing staged user handling and the `maximum_staged_users_per_email` limit are already part of `Email::Receiver`.

**Alternatives considered**: Subject-first routing could attach mail to an unrelated conversation when stale subject text conflicts with valid headers. Relying only on generic group reply matching fails the spec's headerless subject-reference and unknown-sender cases. Treating external requesters as group members would couple customer portal access to forum membership.

### Ticket number and prefix behavior

**Decision**: Allocate monotonically increasing numbers per desk while holding a row lock and enforce uniqueness in PostgreSQL. Store the rendered prefix/reference on each ticket when it is created, so a lead may change the prefix for future tickets without altering existing references; reference parsing recognizes the immutable references already stored for that desk.

**Rationale**: This satisfies the edge case that existing references remain stable when a prefix changes, while preventing number reuse and keeping old email subjects routable. It resolves the inconsistency between assumption A-003 (prefix immutable after first ticket) and the edge case (prefix may change later) in favor of stable existing references and configurable future references.

**Alternatives considered**: Permanently freezing the prefix after the first ticket is simpler and follows A-003 literally, but conflicts with the explicit later-change edge case. Reconstructing references from the current prefix would break old email references.

### Isolated requester portal authentication

**Decision**: Use purpose-specific portal tokens and sessions, separate from `EmailToken`, forum login codes, `UserAuthToken`, and the normal Discourse session. Store token digests, consume sign-in tokens atomically once, issue 30-day portal sessions, and authenticate each request from the separate credential. Do not set or refresh `current_user` for portal-only users.

**Rationale**: `EmailToken.confirm` and the existing forum email-login flow can activate or authenticate a forum user, which violates FR-030. `EmailLoginCode#consume!` (`app/models/email_login_code.rb`) and `EmailToken#hash_token` provide useful single-use and digest-storage patterns. `ApplicationController` performs global login/session work, so portal routes require a dedicated controller boundary and explicit isolation.

**Alternatives considered**: Reusing the forum email-login link or API tokens would grant forum authentication and expose unrelated user interfaces. A normal Discourse session with restricted routes is fragile because other controllers, serializers, or middleware could treat the requester as signed in.

### Portal visibility, privacy, and abuse controls

**Decision**: Scope every portal ticket query and action to the normalized email's current requester or participant relationship before loading records. Exclude internal notes from portal serializers, attachment access, mail, and customer PDFs. Give link-request endpoints a generic response and enqueue delivery only when eligible; rate-limit by IP and normalized email.

**Rationale**: Participant removal must revoke access immediately, and the spec prohibits account enumeration and internal-note disclosure. Existing `UsersController#email_login` is the local privacy-flow reference, but portal authorization must remain separate from forum Guardian login state.

**Alternatives considered**: Filtering notes only in the frontend is insufficient. Authorizing from a token's original ticket list would leave removed participants with stale access. Different link-request responses leak which email addresses have tickets.

### Satisfaction rating token

**Decision**: Issue a separate ticket-bound rating token in the solved notification. Store only its digest, allow one response, and expire it 30 days after solve. Recheck that the submitting email is still the current requester or a participant.

**Rationale**: The spec requires a one-click rating from email but does not define token lifetime. A 30-day expiry gives the requester a reasonable response period while preventing an indefinitely usable email action. This credential is distinct from portal sign-in and does not grant ticket access.

**Alternatives considered**: Requiring a portal session would add friction to the one-click flow. Leaving the token unexpired would allow old messages to remain actionable indefinitely.

### Macro and service-rule execution

**Decision**: Route ticket UI, email commands, service rules, and integration API macro calls through one `SupportDesk::ApplyMacro` service. Persist ordered, typed actions and a last-editor reference. Evaluate elapsed-time service rules and auto-close in background jobs; reload, lock, and recheck current state before applying, with system actor attribution for automated changes.

**Rationale**: FR-020/021 require equivalent results across entry points. Automation precedents include `plugins/automation/app/models/discourse_automation/automation.rb`, the scheduled tracker, and regular trigger jobs. Assignment in `plugins/discourse-assign` is topic-specific and does not provide ticket state/auditing, so reuse its notification patterns rather than its model as the canonical assignee.

**Alternatives considered**: Duplicating macro logic in each UI/API/email path would create divergent outcomes. Extending the generic automation framework for ticket-specific status timing couples this feature to unrelated node/configuration schemas. Direct delayed jobs without state rechecks can apply stale actions after a ticket changes.

### Participant and desk/ticket audit records

**Decision**: Keep current participants in an explicit ticket-participant association with soft removal timestamps; create ticket event records for status, assignment, macro, participant, and setting changes. Reuse existing group history/action logging when macro actions change group membership.

**Rationale**: A removed participant must lose portal/mail access but the desk must retain the event and responsible actor. `GroupHistory` and `GroupActionLogger` are existing conventions for group changes; ticket-specific actions need ticket-scoped audit context.

**Alternatives considered**: Relying on topic allowed-user membership does not provide a precise requester/participant portal authorization record or robust revocation history. General staff action logs alone lack a consistent ticket-specific event stream for dashboards and audit export.

### Trusted linked-file retrieval

**Decision**: Retrieve links in an asynchronous job only when the normalized host is in the desk's explicit allowlist. Use `FinalDestination` for URL and redirect validation, stream with a hard 250 MB cap, and attach through existing Discourse upload behavior. Retry at 5 and 30 minutes; on exhaustion add a staff-only note with sanitized URL and failure reason.

**Rationale**: `FinalDestination` is the repository's outbound URL safety layer (`lib/final_destination.rb` and current call sites such as `lib/retrieve_title.rb`). The allowlist alone does not prevent a trusted host from redirecting to a private address. Asynchronous retrieval avoids blocking email processing on a remote host.

**Alternatives considered**: Direct HTTP calls or host-only validation leave redirect-based SSRF exposure. Synchronous retrieval ties the shared inbound mail worker to remote service latency. Rejecting all links fails the accepted large-file workflow.

### API contract and commercial eligibility

**Decision**: Expose a versioned REST contract for authorized integrations using existing API-key authentication and Guardian desk-role authorization. Add no JSON:API Kit changes. Implement commercial eligibility outside this application feature; in core, provide only the disabled-by-default feature setting and admin control.

**Rationale**: FR-038 requires external clients to read/update tickets, add notes, and apply macros. Existing Discourse APIs use custom controllers and API-key authentication, so a focused REST contract is sufficient. The repository has no central commercial entitlement service or licensing gate to extend; adding one would exceed this feature's scope.

**Alternatives considered**: A JSON:API Kit extension is unnecessary for this surface and would require owner coordination. Reusing the forum user-facing endpoints does not express ticket roles or internal-note/macro actions. A new entitlement framework is unsupported by current repository patterns.

### Service-target interpretation

**Decision**: Treat desk service targets as configurable elapsed-hour durations for first response and resolution, using 24/7 time. Store the calculated first-response and resolution due instants per ticket and mark a breach when an incomplete target passes its due instant.

**Rationale**: The spec requires configurable service targets, breach reporting, first-response time, and explicitly excludes business-hour calendars. Duration-based targets are the smallest operational model that supports those requirements.

**Alternatives considered**: Business calendars conflict with FR-040. A single generic due date cannot report first-response and resolution breaches separately. No numeric default duration is specified, so target values remain admin-configured and may be unset until configured.

## Repository Patterns Reviewed

- Inbound mail: `lib/email/receiver.rb`, `lib/email/message_id_service.rb`, `app/models/incoming_email.rb`
- Group roles/history: `app/models/group.rb`, `app/models/group_history.rb`, `app/services/group_action_logger.rb`
- Separate email credential patterns: `app/models/email_login_code.rb`, `app/models/email_token.rb`, `app/controllers/users_controller.rb`
- Assignment and notifications: `plugins/discourse-assign/app/models/assignment.rb`, `app/services/post_alerter.rb`
- Delayed automation: `plugins/automation/app/models/discourse_automation/automation.rb`, `plugins/automation/app/jobs/scheduled/discourse_automation/tracker.rb`
- Secure outbound URL calls: `lib/final_destination.rb`, `lib/retrieve_title.rb`
- Admin and frontend conventions: `plugins/automation/config/routes.rb`, core frontend admin routes, and UI Kit patterns

## Open Clarifications

None carried into implementation planning. Where the spec leaves operating values or conflicting assumptions open, the decisions above resolve them for the v1 design.
