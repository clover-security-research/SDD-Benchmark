# Service Desk research

## Request storage and permissions

**Decision.** Use the existing Issue and Comment models with a durable desk discriminator and companion metadata. Add a Service Desk repository unit and resolve agent access from repository administration, write access to Issues, or a configured team with Desk write access. Evaluate customer access against verified mailbox participation through the portal or My requests. Carry the actual action authority separately from the recorded author.

**Rationale.** Existing issue services own numbering, labels, milestones, projects, assignees and lifecycle updates. Repository units and `models/perm/access` already model independent permissions. GitLab uses confidential work items for email support. GitHub documents an issues-only repository and permission-sensitive cross-repository references. The specification requires request-level confidentiality even within a public repository. [GitLab Service Desk](https://docs.gitlab.com/user/project/service_desk/using_service_desk/) · [GitHub issues-only repositories](https://docs.github.com/en/repositories/creating-and-managing-repositories/creating-an-issues-only-repository)

**Alternatives considered.** A separate ticket store duplicates issue behavior. Repository visibility alone neither isolates tickets on public repositories nor supports participants without repository membership.

## Mail dispatch, delivery and authority

**Decision.** Extend `services/mailer/incoming` with a desk handler alongside the existing signed reply and unsubscribe handlers. Resolve the full token against actual repositories and request indices, reject ambiguous or conflicting matches, and scope outbound Message-ID lookup to the addressed desk. Preserve the original request address on ordinary participant mail. Record recognized delivery keys and outbound recipient intents durably together with the issue/comment write. Dispatch after commit via the existing mail queue and give retried intents stable Message-IDs. Treat a mail address match as attribution only. Use explicit primary and activated alternate address queries since `GetUserByEmail` also resolves protected no-reply aliases. For mail commands, offer a separate command-only Reply-To address on demand from the authenticated agent workspace. Deliver the short-lived, single-use proof only to the agent’s verified mailbox. Bind it to the agent, mailbox and request, consume it atomically with the accepted command comment, and recheck current agent authorization before running commands. Ordinary participant mail retains its specified request address and customer authority.

**Rationale.** The current incoming dispatcher recognizes signed handler tokens and strips quoted text. The sender already supports explicit Message-IDs. GitLab uses inbound subaddressing, acknowledges intake and sends subsequent public comments to external participants. [GitLab configuration](https://docs.gitlab.com/user/project/service_desk/configure/) · [GitLab external participants](https://docs.gitlab.com/user/project/service_desk/external_participants/)

**Alternatives considered.** Parsing hyphens at fixed positions is ambiguous for real repository and owner names. Trusting the From header or ordinary request address would allow customer mail to exercise agent authority. SMTP acceptance can be ambiguous on transport failure, so test the guarantee as one queued acknowledgement per recognized intake and recipient, with stable IDs on delivery retries.

## HTML, images and attachments

**Decision.** Parse MIME through the existing incoming mail stack, convert sanitized HTML-only mail to readable Markdown, and use existing attachment policy and storage for MIME images and uploads. Persist image slots before asynchronous retrieval, then attach successful copies with the parent message's visibility. Apply existing `modules/egress/policy` redirect, destination and proxy controls with a public-only destination policy and configured limits. Leave a placeholder and agent-only diagnostic on failure.

**Rationale.** `services/attachment` already validates uploads. `modules/egress` centralizes outbound policy for comparable server requests. Separate image jobs keep the intake path within the staging latency goal.

**Alternatives considered.** Leaving external image links in rendered mail exposes customer readers to external loads. Synchronous fetching delays request creation when image hosts are slow.

## Portal and form

**Decision.** Reuse existing sessions, CSRF, mail templates, captcha and multipart upload facilities. Create an opaque, purpose-bound random mailbox token with only its digest and expiry stored. A POST redemption atomically consumes the token, rotates the session, and establishes a separate verified mailbox principal. Resolve participation for every list, detail, reply and download. Link registered customer access to current verified email addresses. Use generic sign-in responses and rate-limit anonymous mail requests and submissions.

**Rationale.** The portal must serve unregistered participants across repositories and remain independent of inbound mail. Performing redemption on POST preserves a valid link when an email scanner prefetches the page.

**Alternatives considered.** A signed stateless token alone cannot enforce single use. A full account session would grant privileges beyond the verified mailbox.

## Escalation and collaboration

**Decision.** Implement escalation as a narrow server-side service authorized by current source desk rights and the target's current same-owner and Issues-enabled status. Create the issue, missing labels and unique link in one database transaction using the non-sign-in desk identity. Publish downstream events after commit. Expose a desk-side projection with the target reference, title and state. Mirror target comments and closure to internal notes using event identities for deduplication, and synchronize target reopen state independently of the request.

**Rationale.** The existing Issue service owns numbering and label semantics. A link-specific projection gives desk agents the required escalation information without general target repository permissions.

**Alternatives considered.** Adding the desk identity to target repository teams grants broad access and requires ongoing provisioning. Copying the request body automatically discloses content outside the reviewed escalation payload.

## Indexing, webhooks and operations

**Decision.** Apply visibility before pagination and aggregations and before rendering references, notifications, feeds, attachments and integration payloads. Keep protected bodies out of shared indexes and use a Desk-scoped search path. Gate existing issue/comment events and new Desk events by explicit per-desk webhook authorization and visibility. Persist counters from authoritative request, public reply and transition records. Record configuration changes through the existing audit service and restrict intake debug details to operator logging.

**Rationale.** `modules/indexer/issues` supports several backends, and `services/notify` fans issue changes out to multiple consumers. Applying visibility in each emitting or querying boundary protects both content and result counts.

**Alternatives considered.** Hiding rendered results after retrieval exposes totals and yields incomplete pages. General repository webhook subscriptions provide no per-desk or per-message confidentiality guarantee.
