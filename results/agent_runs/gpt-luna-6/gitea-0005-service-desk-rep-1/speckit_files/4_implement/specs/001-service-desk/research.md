# Research: Gitea Service Desk

## Context

The specification requires a private customer-support workflow that still uses Gitea issue capabilities. Source review found that `models/issues.Issue` currently distinguishes issues from pull requests but has no service-desk discriminator; `models/issues/issue_search.go` centralizes much list filtering, while direct issue handlers and secondary surfaces also query records. Repository unit types are enumerated in `models/unit`, and existing issue permission helpers are scoped to issue and pull-request units.

Incoming mail is handled by `services/mailer/incoming`: it parses messages with `enmime`, ignores common automatic replies, extracts account-bound tokens from recipient and reference headers, and dispatches to a handler that assumes an authenticated Gitea user. Existing outgoing issue mail already sets `Reply-To`, `Message-ID`, and `In-Reply-To`. Account reply tokens therefore cannot safely represent unregistered customer identities. Existing attachment, notification, and audit services are reusable, subject to explicit desk visibility checks.

## Decisions

### 1. Represent requests as classified issues with desk metadata

**Decision**: Store each request in the existing issue model with a persisted Service Desk discriminator. Store desk configuration, request source/waiting state/response timestamps, participants, and escalation linkage in focused Service Desk model records. Continue to use issue lifecycle and relations for close/reopen, labels, assignment, milestones, projects, references, comments, and attachments.

**Rationale**: This satisfies the requirement to retain normal issue capabilities for agents and avoids maintaining a parallel implementation of issue behavior. GitLab likewise builds Service Desk tickets on its issue/work-item framework. The extra discriminator is needed because issue endpoints assume ordinary issue visibility.

**Alternatives considered**: A separate ticket and message subsystem would isolate privacy but duplicate a substantial portion of issue behavior and weaken references, projects, and labels. Reusing an ordinary issue without a discriminator would make it difficult to keep requests out of non-agent issue views and integrations.

### 2. Make desk visibility explicit in query and authorization paths

**Decision**: Add a dedicated repository Service Desk unit for team permissions. Agents are users granted that unit or existing issue-write access. Desk routes authorize against desk access; generic issue queries exclude Service Desk records by default, and direct issue, API, search, attachment, reference, project, and export access must apply the same guard. Desk-aware issue operations authorize against the desk unit without granting the ordinary Issues or Code units.

**Rationale**: The specification requires private customer information even in public repositories and desk-only agents without source access. GitLab treats Service Desk tickets as confidential to project members. GitHub documents that it does not offer issues-only repository access and suggests a separate issues-only repository, illustrating why a narrower unit is needed here.

**Alternatives considered**: Reusing the issue unit would grant broader issue visibility. Hiding only the ordinary list would leave direct routes and alternate query surfaces as disclosure paths. A separate repository for support would break the required same-repository workflows.

### 3. Add a separate Service Desk email routing path

**Decision**: Extend the existing incoming-email pipeline with desk-address and request-reply-address routing before the current account-token handler. Give each desk and request an opaque, unguessable address key; match replies by that key and recognized outbound message references. Preserve existing account reply and unsubscribe token handling. Ignore automatic replies, deduplicate participant addresses, and route unmatched messages only to the desk's new-request path.

**Rationale**: Gitea's current `ReplyHandler` requires a Gitea user and repository permission, while customers may be unregistered. GitHub's reply-to address is thread-specific; GitLab Service Desk similarly uses a request-specific reply address and supports replies by email. Both support the PRD's email conversation model without changing existing account token semantics.

**Alternatives considered**: Mapping all customers to an account token would misattribute external messages and could grant account permissions. Treating all incoming messages as new requests would split email threads. Replacing the current token behavior risks breaking existing reply and unsubscribe flows.

### 4. Store customer-visible and internal comments with explicit visibility

**Decision**: Extend issue comments with an explicit Service Desk visibility marker for internal notes. A single comment creation path records the comment first, then applies supported quick actions. Customer mail, portal responses, and non-agent integration responses must filter to public replies; internal notes remain available only through agent-authorized desk views and integrations.

**Rationale**: Reusing issue comments preserves activity history and integrations, while an explicit visibility field makes the disclosure rule testable. GitLab distinguishes public comments from internal notes for external-participant notifications.

**Alternatives considered**: Encoding private notes as ordinary comments would disclose them through existing renderers and notifications. A separate message table would add a parallel conversation model and complicate issue activity behavior.

### 5. Use separate one-use portal-link credentials

**Decision**: Issue portal sign-in links from a token record scoped to a normalized participant email, store only a digest, consume the token atomically once, and expire it after seven days. Establish a portal session scoped to that verified email; it never authenticates the visitor as a Gitea user. Return the same response for addresses with and without requests.

**Rationale**: Existing email reply tokens are account-bound and have different expiry/reuse semantics. A separate credential keeps portal authority limited to requests where the verified email is reporter or participant and avoids account sign-in side effects.

**Alternatives considered**: Reusing Gitea login links would grant broader identity access than the PRD allows. A reusable bearer link would not satisfy one-use semantics. Returning whether a mailbox has requests would disclose customer relationship data.

### 6. Reuse attachment handling and constrain remote-image retrieval

**Decision**: Store inbound and form attachments with the existing attachment service. For HTML email, preserve readable text and sanitized HTML; only fetch referenced images when desk retention is enabled and within configured limits. Reject unsafe URL schemes and private/local network targets, recheck redirect destinations, enforce response size limits, and render a placeholder when retrieval fails.

**Rationale**: Existing upload validation and storage should remain the single attachment path. Fetching email-supplied URLs can reach internal services, so address checks and bounded retrieval are needed for the specified remote image behavior.

**Alternatives considered**: Dropping all HTML would lose useful email formatting. Unbounded remote fetching would violate the stated limits and allow requests to reach internal hosts. Keeping remote image URLs would make request readability depend on third-party availability and privacy settings.

### 7. Use Gitea's existing API and event conventions for integrations

**Decision**: Add repo-scoped Service Desk endpoints under the Gitea v1 repository route family, use structs from `modules/structs`, register Swagger schemas, and follow normal pagination/error conventions. Desk events use the existing webhook/event dispatch mechanisms. An integration can read internal notes only when its authorization resolves to desk-agent access.

**Rationale**: This follows `docs/guidelines-backend.md` and the current API architecture while preserving a clear authorization boundary. GitLab's Service Desk API and webhook integrations show that configuration, requests, participants, and escalation are natural API boundaries.

**Alternatives considered**: An undocumented custom endpoint family would diverge from Gitea's API conventions. Reusing generic issue endpoints alone would not clearly represent desk configuration, customer participants, or escalation.

### 8. Build desk metrics from request lifecycle facts and existing audit services

**Decision**: Record source, first public agent response time, customer-initiated reopen count, and escalation relationship as desk request facts. Compute source counts and median response time per desk from those facts. Emit existing audit records for desk enablement, agent-team changes, and web-form changes.

**Rationale**: These are the minimum facts required by FR-020 and keep the calculations tied to actual lifecycle events. Existing global issue statistics are not scoped for desk reporting and should not expose reporter data.

**Alternatives considered**: Reconstructing first response or reopen counts from rendered activity text is brittle. Adding desk details to broad instance-wide issue statistics risks privacy leakage and unnecessary coupling.

### 9. Keep one current escalation link per request

**Decision**: Model the initial release with at most one linked engineering issue per request.

**Rationale**: The specification describes a single escalation and requires its current title and state to be shown. It does not define multiple simultaneous targets or escalation history.

**Alternatives considered**: Multiple target issues per request introduce behavior and UI that the specification does not define. The model can be extended if a later feature requires multiple escalations.

## Prior Art

- GitLab's [Service Desk documentation](https://docs.gitlab.com/user/project/service_desk/) describes email-created tickets, customer replies by email, and an issue-based responder workflow.
- GitLab's [external participants documentation](https://docs.gitlab.com/user/project/service_desk/external_participants/) covers CC participants, public-comment emails, replies by email, and internal notes for private communication.
- GitLab's [Service Desk use and privacy documentation](https://docs.gitlab.com/user/project/service_desk/using_service_desk/) states that tickets are confidential to project members and remain independent of project visibility.
- GitHub's [email notification documentation](https://docs.github.com/en/subscriptions-and-notifications/get-started/configuring-notifications) documents thread-specific reply-to addresses that route responses back to an issue, pull request, or discussion.
- GitHub's [issues-only repository guidance](https://docs.github.com/en/enterprise-server@3.18/repositories/creating-and-managing-repositories/creating-an-issues-only-repository) notes that repository permissions do not provide issues-only access and recommends using a separate repository. The Service Desk unit is intended to provide this narrower access inside Gitea.

## Open Questions

None. Decisions about endpoint shapes, persistence boundaries, identity handling, and remote-image limits are recorded above from the feature specification and existing Gitea conventions.
