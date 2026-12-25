# Service Desk research

## Issue-backed requests and desk membership

**Decision.** Store the conversation on an issue and its comments. Add a distinct repository unit with team write permission, plus designated agent teams. Issue write also qualifies. Keep the request marker independent of current desk enablement. Use projected reads of these records for each audience.

**Rationale.** Gitea already allocates per-repository issue numbers and owns assignment, labels, milestones and projects. GitLab shows that project-scoped confidential issues can serve external correspondents. A separate ticket tracker would duplicate these relationships. Repository visibility alone cannot protect a desk in a public repository. [GitLab Service Desk](https://docs.gitlab.com/user/project/service_desk/)

**Alternatives considered.** A label can be removed and cannot serve as an access boundary. A private-only support repository would exclude a required deployment.

## Address routing, people and invitations

**Decision.** Extend the IMAP envelope dispatch in `services/mailer/incoming` before its legacy token decoder. Resolve full candidate addresses against enabled desk aliases and stored request aliases, including forwarding delivery headers from the configured mail path. Reject conflicting desk destinations and ambiguous hyphen/index splits. Preserve allocated aliases across renames and prevent reassignment to another desk. For plain-desk delivery, match outbound IDs only within that desk. Drop same-desk conflicting thread references for review. A reference from a different desk cannot select its request.

**Rationale.** The existing parser looks for an account token in To, Delivered-To and References. Desk routing also needs Cc, In-Reply-To, MIME inline parts and sender provenance. Keep the existing account reply/unsubscribe dispatch for non-desk mail. GitHub’s reply address identifies both thread and account. The specified stable desk address identifies a destination shared by many people. [GitHub email replies](https://docs.github.com/en/subscriptions-and-notifications/get-started/configuring-notifications#replying-to-email-notifications)

**Alternatives considered.** Splitting on the last hyphen can route to the wrong desk. Treating a predictable address or From match as authorization could disclose quoted history or execute commands. Use an opaque per-delivery outbound Message-ID as evidence of an invitation for a new forwarded correspondent when it matches the selected request. Otherwise hold the contribution and new CCs pending confirmation by an existing participant through their authenticated portal. Release once and enroll the sender upon approval. For agent mail, use a personal authenticated account-reply credential bound to the specific issue and verified sender address, and recheck agent permission. Ordinary desk-address replies are customer correspondence even from an agent address.

## Files and mail processing

**Decision.** Use the incoming MIME envelope and existing attachment storage/limits. Prefer the authored plain part, otherwise convert sanitized HTML structure to Markdown, resolve content IDs to inline attachments, and replace remote image elements with inert placeholders before persistence. Queue retrieval after commit. Restrict an HTTP client built on `modules/egress/policy` to operator-approved public HTTP(S) destinations, including redirects and actual resolved peers. Use the instance proxy only when it can enforce the same destination restriction. Bound streaming bytes and total elapsed time per image, verify decoded type, and store allowed inert image formats through the attachment service.

**Rationale.** The current text extractor discards MIME relationships. Raw external image markup can reach the sender on every read. Shared egress facilities already model host rules and proxy selection. A general-purpose lax or private-host allowance does not implement the public-only requirement.

**Alternatives considered.** Fetching inline during intake couples mail acceptance to external hosts. Client-side remote loading leaks viewer activity. Keep text readable with a local unavailable-image marker and an agent-only sanitized URL/status diagnostic.

## Authorization and delivery

**Decision.** Use a single audience policy for agent, participating account/address and unrelated principal. Apply it before pagination, aggregation, serialization, indexing and enqueueing. Use explicitly opted-in repository integrations approved by a repository admin for desk data, record the authorizing principal and recheck current agent and administration rights at delivery. Limit desk events to the configured desk repository. Suppress generic fan-out to destinations without an equivalent authorized audience, including Actions. Use separate participant mail and authorized watcher deliveries with duplicate suppression.

**Rationale.** Access to code, a repository hook subscription or a watch by itself gives no right to request contents. Existing index backends aggregate issue data. Keep marked issues out of shared full-text documents and use a scoped database query over authorized request text and permitted comments for desk search. Merge authorized hits before counts and pagination for ordinary issue search.

**Alternatives considered.** Hiding the Desk tab leaves UUID downloads, search snippets and notification history exposed. Sending a full webhook and relying on the receiver to redact it discloses the original payload.

## Engineering handoff and account-free access

**Decision.** Provide a narrow same-owner target selector returning eligible repository identifiers and names. At commit, recheck source authority, owner and target issue unit. A non-interactive owner bot writes only the approved summary, title, labels and access-checked reference. Store a target snapshot and consume target events idempotently. Render the snapshot only for agents. Use a one-time emailed portal token redeemed by explicit POST into an address-scoped session, with current participation checked on every read and write.

**Rationale.** A broad bot membership grants unnecessary access and a normal target-membership check excludes desk-only agents. A confirmation POST tolerates email clients that preview GET links. Portal-wide account impersonation would expose unrelated resources.

**Alternatives considered.** Generic cross-reference comments can expand private issues in unauthorized contexts. Use a permission-checked link without automatic previews. A reusable email login URL conflicts with single redemption.
