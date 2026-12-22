# Service Desk research

## Repository workflow and prior art

**Decision** — Use repository issues as the underlying requests, with a distinct Desk unit and a separate address-authenticated customer portal.  
**Rationale** — GitLab uses confidential project tickets and a support bot for external mail. GitHub Support provides authenticated ticket history and replies. Gitea already has issue services and models, per-unit permissions, Go templates and API v1. [GitLab Service Desk](https://docs.gitlab.com/user/project/service_desk/using_service_desk/) · [GitHub Support tickets](https://docs.github.com/en/support/contacting-github-support/viewing-and-updating-support-tickets)  
**Alternatives considered** — Separate ticket storage would duplicate projects, labels and issue lifecycle. Repository privacy alone cannot protect a request in a public repository or support a desk-only agent.

## Inbound routing and verified identity

**Decision** — Extend the existing incoming mail pipeline with desk dispatch and preserve legacy reply/unsubscribe handlers. Resolve current repository addresses by exact registered token and evaluate all eligible direct and plain routes before selecting one. Reject collisions on configuration changes where detectable and reject ambiguous deliveries at runtime. Use stable repository IDs for threading.  
**Rationale** — `services/mailer/incoming/` and `services/mailer/token/` already own MIME and legacy reply handling. Owner and repository names can contain hyphens or numeric suffixes. An exact lookup avoids guessing the split. Preserve old route aliases after rename only while uniquely owned, and never remap a reserved historical route to a different desk.  
**Alternatives considered** — Splitting recipient tokens on hyphens, routing by subject, and granting authority to anyone who knows a reply address.

**Decision** — Use trusted inbound transport evidence bound to the original From address or an explicit mailbox challenge. Default to unverified when evidence is absent. For form claims, require address proof before setting the account association unless the signed-in user's verified address matches. Use an owner-scoped non-login bot and separate claimed identity for all other authors.  
**Rationale** — `models/user` provides email lookup and bot types. Account lookup needs independent proof of control. Initial claimed reporter and To/Cc addresses receive a minimal acknowledgement with the reference and sign-in entry point. Newly discovered unverified thread participants receive a verification prompt before further delivery. Portal evidence applies to portal actions. A later inbound message still needs trusted sender evidence or confirmation specific to that action before executing an agent command.  
**Alternatives considered** — From-only trust, general Gitea login via portal session, and treating arbitrary message-supplied authentication headers as trusted.

## Persistence and asynchronous work

**Decision** — Use XORM transactions and database uniqueness for deduplication, token redemption and escalation. Save delivery or image work intents with the related mutation and use the existing queue to process committed intents.  
**Rationale** — `docs/guidelines-backend.md` requires transaction propagation and conditional updates for concurrency. A committed intent supports retry after process interruption. SMTP may retry after uncertain delivery, so preserve the same message identifier on retry.  
**Alternatives considered** — IMAP seen flags as deduplication, queue-only ordering, or network fetches and SMTP sends inside the request transaction.

**Decision** — Convert HTML-only content into sanitized Markdown with local placeholders for unresolved images. Reuse issue upload policy and the configured outbound proxy. Restrict image retrieval to validated public HTTP(S) destinations through redirects, including when a proxy resolves the destination. Skip fetches where the destination guarantee cannot be upheld.  
**Rationale** — `services/attachment/` provides reusable upload limits and storage. Updating the placeholder after an asynchronous fetch avoids tying intake availability to external hosts.  
**Alternatives considered** — Browser-side image loading and synchronously fetching images during intake.

## Escalation and disclosure

**Decision** — Use a dedicated bot operation scoped to same-owner, issue-enabled targets. Web agents approve the exact handoff. Email escalation saves the comment and stages the proposed handoff for explicit authenticated agent approval. Return an existing escalation on repeat.  
**Rationale** — A narrowly authorized create operation preserves existing repository permissions. A dedicated permission-checked back-link can avoid publishing the desk reference in ordinary issue bodies and notifications.  
**Alternatives considered** — Granting agents target access, granting broad bot credentials, and copying request history.

**Decision** — Extend API v1 and configure explicit desk-authorized webhook subscriptions tied to an eligible principal. Revalidate permissions for queued delivery and project each payload for the subscription.  
**Rationale** — Existing API clients use token scopes and repository permissions. Ordinary hooks do not establish a recipient's current desk access. Apply equivalent restrictions to issue/comment integrations and use existing event delivery where those checks can be enforced.  
**Alternatives considered** — Emitting full payloads to ordinary repository hooks and establishing a separate API stack.
