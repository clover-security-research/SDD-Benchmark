# Research decisions

## Authentication and resource authorization

**Decision.** Branch on the scoped credential prefix in the existing API authentication path. Preserve the authenticated UserProfile and carry a separate grant identity in RequestNotes. Explicitly classify operations by method and action. Recheck live authority for queries, mutations, uploaded files and event queues.

**Rationale.** `zerver/decorator.py` serves Basic and webhook authentication. Upload handlers and Tornado event delivery also have independent entry points. The existing full key represents a user, while two scoped credentials of the same user can authorize different results.

**Alternatives considered.** A second bot account would change authorship and account membership. A URL-prefix scope map cannot distinguish reading from editing or project the rows returned by a search. Filtering a completed page loses permitted matches and can expose counts or anchors.

## Issuance, limits and consent

**Decision.** Serialize issuance on the acting account's UserProfile row and approval on the relevant request. Version the entire displayed offer. Distinguish an omitted channel restriction from an explicit empty set. Store approved authority separately from the currently enabled subset. Require proof of the original app relationship and fresh token-user consent for an expansion.

**Rationale.** A pending proposal has no user authority. A requester may be unable to grant the private channels that the approver can grant. A display name or browser URL is insufficient to identify a returning app. These invariants must hold for simultaneous browser actions and independent app processes.

**Alternatives considered.** A count followed by an unlocked insert can exceed the quota. A new credential for each amendment breaks running clients. A single mutable set of terms would let an app change a grant already in use before review.

## Disclosure, delivery and scheduled work

**Decision.** Generate high-entropy random credentials with the standard secrets library, index a digest for verification, and retain recoverable material only for one-time pickup, signing or a pending delivery. Use authenticated encryption from an existing library with a dedicated deployment-managed key. Queue job IDs after commit. A five-minute DB sweep also finds missed dispatches. Retry the same generation, with five retries through the two-hour deadline.

**Rationale.** The database must distinguish “claimed” from “available” atomically across workers. Retrying requires reproducing the original signed payload. `zerver/management/commands/deliver_scheduled_emails.py` and `zerver/models/scheduled_jobs.py` provide due-row/locking patterns. `zerver/lib/outgoing_http.py` provides a timeout and production Smokescreen proxy.

**Alternatives considered.** Storing every credential in recoverable form extends exposure after disclosure. Queueing raw payloads copies secrets into infrastructure logs or dead letters. Implicit HTTP retries obscure the retry budget. Decline redirects and require each destination, including operator-approved private stores, to pass the same egress policy for real and sample delivery.

## Operations, settings and compatibility

**Decision.** Use realm group settings for creator and approver eligibility, hard-check guest status, and apply the server switch at use as well as issuance. Keep lifecycle history separate from RealmAuditLog. Update last-use at minute granularity and use a DB uniqueness rule for hourly samples. Keep aggregate counters independent of grant retention.

**Rationale.** `zerver/actions/user_settings.py` separates password changes from full-key regeneration. `zerver/actions/users.py` handles deactivation. Hook permanent revocation into the former password flow and the latter account flow, including password reset and bot deactivation. Ordinary actions continue to log the acting UserProfile.

**Alternatives considered.** Reusing the full-key regeneration hook would disconnect scoped integrations unnecessarily. Counting retained activity alone would revise historical metrics when a connection disconnects. Changing weekly digest generation would couple unrelated notifications.

## Deployment and bindings

**Decision.** Follow the additive migration rules in `docs/subsystems/schema-migrations.md`, the worker deployment instructions in `docs/subsystems/queuing.md`, and the double-entry changelog procedure in `docs/documentation/api.md`. Keep the Python and JavaScript binding releases as external release gates.

**Rationale.** Old app servers share the migrated database during a rolling deploy. Clients need feature discovery and channel-aware registration before partners can use existing bot code unchanged.

**Alternatives considered.** Rewriting existing API keys requires coordinated client migration. Shipping binding-specific code in this server checkout would leave the distributed client packages unchanged.
