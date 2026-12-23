# Research: Gitea Service Desk

## Decisions

### Use native Gitea issues as the request workflow record

**Decision**: Represent each customer request as an existing issue, with a Service Desk request record keyed by issue ID for source, customer identity, workflow metrics, thread correlation, and escalation state.

**Rationale**: The spec explicitly requires labels, milestones, projects, assignees, references, search, notifications, and integrations. Gitea's `models/issues.Issue` and existing issue services already provide these behaviors. GitLab Service Desk also stores tickets as issues, which validates this approach ([Service Desk overview](https://docs.gitlab.com/user/project/service_desk/), [using Service Desk](https://docs.gitlab.com/user/project/service_desk/using_service_desk/)).

**Alternatives considered**: A separate ticket aggregate would duplicate issue features and fragment search and notifications. Storing all customer state directly on `Issue` would couple generic issues to Service Desk; a separate metadata record keeps the boundary clearer.

### Treat desk access and internal-note visibility as authorization rules

**Decision**: Add a shared Service Desk access check used by issue retrieval, list/search, API conversion, comments, attachment access, notifications, and dashboard surfaces. Persist public/internal visibility on comments and filter customer payloads through the same Service Desk service. Keep desk-only access independent of repository code permissions.

**Rationale**: Hiding a request only from the issue-list UI would leave other Gitea routes and APIs as disclosure paths. GitLab documents Service Desk tickets as confidential by default and restricted to project members ([privacy considerations](https://docs.gitlab.com/user/project/service_desk/using_service_desk/)); Gitea's spec requires a stricter split between desk agents and code access. GitLab's issue history also highlights the risk of accidentally emailing internal discussions ([internal-note warning fix](https://gitlab.com/gitlab-org/gitlab/-/merge_requests/197422/commits)).

**Alternatives considered**: UI-only filtering is insufficient because direct issue URLs, APIs, search, notification payloads, or public attachment URLs could expose data. Reusing repository confidentiality alone would grant access only to repository members and would not support desk-only agents.

### Extend the existing incoming mail pipeline, retaining thread identifiers

**Decision**: Extend `services/mailer/incoming` dispatch so Service Desk addresses and request-specific reply addresses can route to a Service Desk handler. Generate them from the already-configured `[email.incoming] REPLY_TO_ADDRESS` token template, using a distinct Service Desk token namespace; do not add a second mailbox or global Service Desk mail credential. Parse and retain `Message-ID`, `In-Reply-To`, `References`, From, To, and Cc headers; ignore automatic replies; deduplicate accepted messages by normalized `Message-ID`. Use random request-specific reply tokens stored hashed and header correlation for replies to the desk's general address. Do not correlate by subject alone.

**Rationale**: Gitea already polls IMAP, parses MIME with enmime, rejects automatic responses, recognizes signed reply tokens in headers, saves mail attachments, and requires the configured reply-address template to contain a token in the local part. Namespaced desk route tokens let the existing mailbox distinguish new requests and customer replies from current user-bound issue replies. GitHub's email notification docs likewise use reply headers and message-specific addresses to identify a conversation ([email headers](https://docs.github.com/en/subscriptions-and-notifications/reference/email-notification-headers), [notification settings](https://docs.github.com/en/subscriptions-and-notifications/get-started/configuring-notifications)). GitLab documents a separate email-ingestion pipeline and header-driven routing, with forwarding/header changes as a known operational concern ([configuration](https://docs.gitlab.com/user/project/service_desk/configure/), [troubleshooting runbook](https://runbooks.gitlab.com/service_desk/)).

**Alternatives considered**: Subject matching is ambiguous and unsafe. Requiring a Gitea account or the current user-bound reply token prevents customers without accounts from replying. A second configured mailbox or daemon would duplicate configuration and polling infrastructure.

### Keep participant identity separate from Gitea accounts

**Decision**: Store every reporter/CC address as a normalized unique participant per request and optionally associate it to a Gitea account only when the primary address or an activated secondary address matches. Retain submitted display name and original address for customer communication.

**Rationale**: The feature must support no-account customers and exact-address portal access. Gitea already models primary and activated email addresses in `models/user.EmailAddress`. GitLab Service Desk uses issue-level external email participants and limits disclosure of those addresses ([external participants](https://docs.gitlab.com/user/project/service_desk/external_participants/)).

**Alternatives considered**: Creating shadow Gitea users would complicate authentication and conflate customer participation with membership. Linking unverified addresses to accounts would violate the spec's explicit activated-address requirement.

### Use expiring, address-bound portal verification

**Decision**: Generate high-entropy random portal tokens, persist only a token hash with the normalized exact email and expiry, exchange a valid link for an HTTP-only portal session, and invalidate the link on redemption. Use a seven-day expiry from the spec. All portal queries must scope requests through the verified address's reporter/participant rows.

**Rationale**: This provides passwordless access without a Gitea account while binding access to the requested address and limiting the impact of token disclosure. GitHub Support has a separate authenticated ticket portal, which is prior art for separating customer support data from repository access ([creating a support ticket](https://docs.github.com/en/support/contacting-github-support/creating-a-support-ticket?apiVersion=2022-11-28)).

**Alternatives considered**: Reusing regular Gitea login excludes no-account customers. A long-lived bearer URL creates a persistent credential and is harder to revoke. A link that is not address-bound could expose requests belonging to another participant.

### Retain supported request images through bounded, safe downloads

**Decision**: Convert HTML-only content to readable text/HTML, sanitize it using the existing rendering pipeline, and replace referenced images with stored attachment copies when enabled. Limit to 20 images per message and 5 MB each; restrict downloads to HTTP(S), enforce timeouts and size limits while streaming, and reject loopback, private, link-local, and non-routable destinations. Preserve an unavailable-image indication when retrieval fails.

**Rationale**: The spec expressly requires remote image retention and failure indications. Bounded retrieval addresses realistic abuse from customer-controlled image references. GitHub Support documents that issue attachments may remain reachable through anonymized URLs, a useful warning to keep Gitea's attachment authorization checked ([support ticket attachments](https://docs.github.com/en/support/contacting-github-support/creating-a-support-ticket?apiVersion=2022-11-28)).

**Alternatives considered**: Leaving remote image URLs in customer content can leak reader IP addresses and later render different content. Unbounded downloads risk tying up server resources. Silently dropping images fails the spec's readability requirement.

### Preserve issue integrations and add Service Desk events through existing webhook delivery

**Decision**: Continue normal issue/comment hooks for compatible events and add Service Desk event actions for accepted request creation, public replies, and escalations through Gitea's existing webhook delivery system. Filter internal note content and customer addresses by permission before constructing any payload.

**Rationale**: Reusing existing delivery avoids a second retry/signature system and keeps configured integrations in the existing management surface. The spec requires both issue workflow compatibility and explicit Service Desk event access.

**Alternatives considered**: A separate integration delivery subsystem duplicates retry, secret, and delivery-log behavior. Emitting generic comment events with internal-note content risks disclosure and does not clearly identify Service Desk semantics.

### Compute reporting from persisted lifecycle events

**Decision**: Record source and first public-response time on request metadata; persist escalation linkage and customer-attributed reopen events. Derive per-desk counts and median response time from those fields/events with indexed, paginated aggregate queries rather than maintaining mutable counters.

**Rationale**: These are the four metrics in FR-022. Event attribution is needed to distinguish a customer-initiated reopen from an agent reopen, and derived counts avoid counter drift when an issue is moved or deleted.

**Alternatives considered**: A periodically updated snapshot can be stale and requires scheduling/reconciliation. Counting generic issue comments cannot reliably distinguish public replies or customer reopens.

## Repository Findings

- `models/issues/issue.go` and `models/issues/comment.go` define the current issue and comment persistence models; `models/repo/attachment.go` associates stored attachments with issues and comments.
- `services/mailer/incoming` runs the IMAP poller, parses MIME with enmime, ignores automatic responses, finds existing signed reply tokens in headers, and passes ordinary replies to issue services.
- `services/mailer/token` creates user-bound HMAC tokens; Service Desk customer reply tokens need a separate address-bound or request-bound validation path because customers may not have accounts.
- `modules/setting/incoming_email.go` requires `[email.incoming] REPLY_TO_ADDRESS` to contain `%{token}` in the local part. Service Desk can use this existing instance alias pattern with a distinct token namespace and the existing IMAP worker.
- Backend dependencies flow from routers to services to models. XORM models and schema changes follow `modelmigration/`; persisted rows need indexes and migration tests.
- The frontend is Vue 3 / TypeScript, rendered with Go templates. Use templates for simple forms and page structure; use Vue for the interactive agent queue and conversation view.
- Gitea's API v1 uses Swagger and structs in `modules/structs`; new list endpoints need pagination and total-count headers, while webhook event delivery should use the existing webhook infrastructure.
- Repository development guides read for this plan: `docs/guidelines-backend.md`, `docs/guidelines-frontend.md`, `docs/testing.md`, `docs/development.md`, and `docs/guidelines-refactoring.md`.

## Open Questions

None. The product-level choices identified in the specification are recorded in its Assumptions section. Implementation details above resolve the technical choices needed to begin planning tasks.
