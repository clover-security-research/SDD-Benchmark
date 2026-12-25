# Phase 0 research

## Product and placement

**Decision** — Keep a confidential issue in the receiving repository and a separate customer conversation view. Follow [GitLab Service Desk](https://docs.gitlab.com/user/project/service_desk/) for email-to-ticket intake and [GitHub notification preferences](https://docs.github.com/en/subscriptions-and-notifications/get-started/configuring-notifications) for the distinction between watching and participating.

**Rationale** — Agents need issue tooling while customers may have no account. Subscription is a delivery preference and confers no access.

**Alternatives considered** — A private repository per desk breaks mixed projects. A parallel ticket tracker duplicates issue numbering and workflow.

## Authorization and search

**Decision** — Use explicit team unit writes alongside effective issue writes. Apply a common viewer policy at query and object boundaries. Search desk content via filtered SQL, including for authorized mixed searches.

**Rationale** — Repository mode fallback in models/perm/access/repo_permission.go cannot distinguish a desk grant. Shared issue indexes cannot reliably apply live team membership across all backends.

**Alternatives considered** — Filtering rendered pages leaves counts and direct URLs exposed. Indexing protected bodies requires equivalent controls in every backend. SQL may cost more, so restrict by repository and benchmark large queues.

## Mail and proof

**Decision** — Branch on desk recipients in services/mailer/incoming/incoming.go after automatic-reply suppression and before token decoding. Preserve the enmime envelope. Use separate mailbox confirmation for untrusted From claims and a participant-approved invitation for strangers. Authenticate agent email through the existing signed reply flow bound to actor and request with matching verified sender and current permission.

**Rationale** — A forwarded header, number or reference identifies a thread only. Signed agent notifications can carry an explicit audience. Default agent email to internal unless bound to a public reply action.

**Alternatives considered** — Subject matching splits threads. Treating all senders as agents by email bypasses account authentication. Requiring IMAP for the form prevents web-only operation.

## Media and delivery

**Decision** — Store safe placeholders synchronously and use modules/queue with database-backed work records for retrieval and delivery. Reuse attachment storage and instance proxy policy. Convert sanitized HTML to Markdown using the Go HTML parser and a bounded mapping of supported elements.

**Rationale** — Slow sources must never block intake. Persisting message identifiers and work at commit makes retries recoverable.

**Alternatives considered** — Browser fetching reveals customer activity. An in-memory-only queue loses committed work on restart.

## Delegation and operations

**Decision** — Limit owner bot authority to the handoff operation. Use a fresh same-owner lookup at confirmation and a durable link keyed by target ID. Compute medians from ordered durations in Go for database portability.

**Rationale** — Future repositories must work without synchronizing memberships. A narrow projection protects private target content.

**Alternatives considered** — Blanket target access expands privileges. Shared issue synchronization risks sending internal changes to customers. Database-specific percentile functions limit supported deployments.
