# Research: Support Desk

This research resolves the implementation choices needed by [plan.md](plan.md). Repository evidence is from the current Discourse checkout; where the required deployment capability is absent, the integration boundary is called out rather than assumed to exist.

## Decision 1: Implement the support domain in core with dedicated ticket records

**Decision**: Add a core support-desk domain with dedicated desk, ticket, contact, message, participant, macro, SLA, audit, and portal-credential records. Do not represent a ticket as a private-message topic or represent internal notes as ordinary posts. When converting an existing group conversation, retain its source topic and copy/link its existing public posts into the ticket transcript while leaving the original conversation intact.

**Rationale**: The feature spans core email receipt, group membership, uploads, search, authorization, admin, and portal behavior. Dedicated records allow requester/participant access without granting forum topic access and make it possible to exclude internal notes consistently from all customer surfaces. A source-topic link retains provenance for conversion.

**Alternatives considered**: Build a plugin; this would isolate code but makes changes to the core email receiver, authorization, and lifecycle integration more indirect. Use group PM topics as tickets; this reuses conversation storage, but couples customer visibility and posting to forum topic rules, making the independent portal and internal-note boundary harder to enforce.

## Decision 2: Route tickets from the existing incoming-email receiver

**Decision**: Keep `Jobs::ProcessEmail`, `Email::Processor`, and `Email::Receiver` responsible for email parsing, validation, receipt logging, message-ID deduplication, sender identity resolution, and existing staged-user behavior. Add a support-desk router at the group-inbox routing point before ordinary group topic creation. For desk traffic, match existing email conversation headers first, then a valid desk reference in the subject, then create a ticket. Persist a receipt-to-ticket/message association for correlation and audit. Continue using the existing mail sender/logging path for replies, with ticket-specific outbound jobs and per-recipient visibility rules.

**Rationale**: `Email::Receiver#process!` already serializes duplicate message IDs, persists `IncomingEmail`, resolves users, stages unknown senders, and handles MIME and attachment extraction. `create_group_post` already correlates `In-Reply-To`/`References` with `IncomingEmail` and `EmailLog`, and group SMTP sends through background jobs. Extending this route avoids a second mail parser and preserves the existing retry/receipt boundary. Ticket-specific matching must not inherit `allow_unknown_sender_topic_replies` filtering because FR-007 explicitly overrides it.

**Alternatives considered**: Add a separate mail ingress endpoint and parser; this duplicates MIME/security/idempotency behavior. Convert all incoming tickets into group topics; this cannot cleanly model ticket references, public versus internal messages, and the standalone portal.

## Decision 3: Use separate requester identity and portal session

**Decision**: Create portal access links from random opaque tokens, persist only their digest, expire them after 30 minutes, and consume each atomically once. Exchange a valid token for a server-side 30-day portal session in a separate secure, HttpOnly, SameSite cookie scoped to the portal. Authorize every request through the ticket's requester/active-participant contact relation. Do not use `SessionController` email-login, `EmailToken` login scopes, forum session cookies, or `log_on_user` for this flow.

**Rationale**: The existing email-login flow deliberately logs a Discourse user into the forum. `EmailToken` also has forum-oriented scopes and global expiry behavior, so it does not provide an independent 30-minute customer token. The portal must remain logged out of Discourse and must not provision or activate a forum account solely because a person requested a portal link. Inbound email may still create a staged user as required by FR-006; portal access itself creates no `User` record.

**Alternatives considered**: Reuse email login or user API keys; both create or rely on forum identity/session state and violate FR-019. Use the ticket reference as authorization; references are stable identifiers, not secrets.

## Decision 4: Store conversation messages separately and render audience-specific projections

**Decision**: Store each ticket message with an explicit public/internal visibility, author identity, source, timestamp, and attachment associations. Reuse Discourse uploads, but serve ticket attachments through an authorization check on every download. Provide separate agent and portal serialization paths. Generate requester transcripts from public messages only and agent exports from both public and internal messages. Use Prawn, a pure-Ruby PDF writer that supports current Ruby versions, for transcript generation ([official documentation](https://prawnpdf.org/docs/)).

**Rationale**: The current bundle includes `pdf-reader` but no PDF-generation library. Prawn avoids a separate browser or system-binary runtime for a text-first ticket transcript. A distinct message model makes it straightforward to ensure internal notes never enter portal pages, notifications, customer PDFs, or participant catch-up messages. Existing `Upload` infrastructure avoids a separate file store. PDFs will include attachment names and authorized links; binaries remain separately downloadable through the ticket's access policy.

**Alternatives considered**: Render ordinary posts into PDF; this does not provide an existing ticket transcript renderer and risks mixing public and private post visibility. Use a generated HTML-to-PDF browser process; the repository has no established PDF rendering integration, and it adds runtime deployment requirements. Embed arbitrary attachment binaries into each transcript; this would multiply transcript size and complicate unsupported formats, so PDFs will include attachment names and audience-authorized download links instead.

## Decision 5: Use core API key scopes plus desk membership authorization

**Decision**: Expose ticket read/write operations through versioned core REST endpoints. Add separate named user API key scopes for support-desk read and write, then enforce the authenticated agent/lead's desk membership and action permissions in Guardian/policy checks on every request. Attribute integration/UI changes to the authenticated user, portal actions to the authenticated contact, and SLA work to the system actor. The internal agent UI uses the same domain services and authorization rules.

**Rationale**: Core supports granular API scopes with `ApiKeyScope` and `UserApiKeyScope`; scoped API keys preserve the acting user. Scope permission alone does not authorize access to a specific desk, so per-desk policy checks remain mandatory. The JSON:API Kit is not required to change.

**Alternatives considered**: Use broad site API keys, which do not naturally attribute individual agent actions and can grant wider access. Use user API keys without feature-specific scopes, which does not meet FR-029's separate read/write permission requirement. Change the JSON:API Kit; no capability requiring a Kit change was identified.

## Decision 6: Model audit history as domain events and use scheduled reconciliation

**Decision**: Persist append-only support-desk events for ticket status, assignment, macro, participant, desk-setting, and automated SLA actions. Also use `StaffActionLogger` for desk creation and agent/lead group changes in the site's administrative action history. Use scheduled scans over indexed due/status columns for SLA evaluation and solved-ticket auto-close, with unique/idempotency keys for rule actions. Use delayed Sidekiq jobs for file retry attempts at 5 and 30 minutes.

**Rationale**: `UserHistory`/`StaffActionLogger` supports site administrative history, while support ticket events need structured ticket references, actor identity, and domain detail. Scheduled reconciliation recovers missed work and adapts to changed due dates; per-ticket timer jobs alone are not reliable. Existing scheduled and regular Sidekiq job patterns support both approaches.

**Alternatives considered**: Store every ticket transition only in `UserHistory`; it lacks a focused ticket-event schema and suitable ticket timeline query. Schedule one timer per ticket; it is harder to reconcile after queue outages or changed settings. Run SLA work inline on web requests; this increases response time and makes retries unreliable.

## Decision 7: Enforce trusted-file retrieval with destination validation

**Decision**: Normalize and exactly match HTTPS hostnames against the desk allowlist. Stream downloads with a hard 250 MiB limit, validate the requested URI and every redirect with `FinalDestination`, cap redirect count and timeouts, and retain the original link in the message. Retry only eligible transient retrieval failures after 5 and 30 minutes; do not retry invalid, disallowed, or oversized targets. Use an approved outbound relay for configured private on-prem destinations; never disable URI validation or TLS verification for customer-provided URLs.

**Rationale**: A trusted hostname is not sufficient protection from DNS rebinding, redirects, private-address access, or unbounded downloads. The repository guide requires `FinalDestination` and validation at each redirect. Private destinations cannot be reached safely through the standard public-destination guard without a deployment-controlled network boundary.

**Alternatives considered**: Fetch arbitrary customer URLs or trust only the initial host; this permits redirect-based SSRF. Disable destination validation for lead-approved hosts; that weakens a core security boundary. Reject all on-prem hosts; that would not meet the specification, so private-host support is delegated to an explicitly approved relay rather than a validation bypass.

## Decision 8: Keep subscription entitlement at the hosted deployment boundary

**Decision**: The core feature setting defaults off. Self-hosted sites may enable it through the admin setting. Hosted deployments must provide a server-side Business/Enterprise entitlement adapter, and desk creation and activation fail closed if eligibility is not confirmed.

**Rationale**: The repository has no Business/Enterprise plan entitlement mechanism in core. Adding a fictional plan model would create a parallel billing policy and would not actually enforce hosted subscription tiers. A host-owned adapter is the narrow integration point.

**Alternatives considered**: Enforce only in the browser; this is bypassable. Treat the site setting as sufficient on hosted deployments; it cannot establish a subscription tier. Add plan/billing state to core; hosted plan ownership is outside this repository.

## Decision 9: Use an indexed ticket reference search surface

**Decision**: Implement ticket search inside the authorized support-desk workspace. Exact references resolve using desk prefix plus the unique numeric ticket number; subject/requester filters are desk-scoped and use existing database search capabilities. Do not expose ticket text through global forum search in v1.

**Rationale**: FR-003 requires ticket references in ticket search, while requester and agent visibility differs from forum search visibility. A desk-scoped search avoids indexing private notes or exposing ticket content to ordinary forum search users.

**Alternatives considered**: Add ticket content to global Discourse search; this creates cross-surface ACL and privacy coupling that is not required by the v1 scope. Search only in the browser; this does not scale or enforce authorization.
