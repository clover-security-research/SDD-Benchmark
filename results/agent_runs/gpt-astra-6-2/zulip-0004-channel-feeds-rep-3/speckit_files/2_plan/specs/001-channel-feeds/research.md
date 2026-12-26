# Channel Feeds research decisions

## Outbound transport and approval

**Decision.** Build one fetcher for preview, first delivery and recurring polls. Select an operator-configured public egress proxy or a realm-specific company route on the server. The proxy must enforce allowed destinations at connection time, including DNS resolution, on every hop. Fail closed when the required policy or route is unavailable. Bind company approval to realm, address and destination channel. Editing interval or pausing preserves approval.

**Rationale.** `zerver/lib/outgoing_http.py` provides Requests adapters and Smokescreen configuration, but its role header alone does not enforce a realm policy and its development default permits direct connections. Shared hosting needs an isolated, authenticated route to each participating organization.

**Alternatives considered.** A process-wide internal allowlist would let one organization's approval affect another. A single preflight hostname check would leave redirects and actual connections unchecked.

## Fetch, parse and format

**Decision.** Issue bounded, streamed GETs with explicit redirects, no implicit retries, environment credentials or cookie jar. Budget ten seconds across DNS, connections, redirects and body reads, and 2 MB of decoded data. Use a cancellable request boundary for the overall deadline. Permit at most five redirects. Resolve relative Locations and validate each target before following it. Send credentials only to their originally authorized origin, disallow credentialed HTTPS downgrades, and associate HTTP validators with the exact resource. Adopt an accepted 301/308 target only after validation and successful fetch, without persisting a later temporary hop. Protect adopted URLs under the same secret policy.

**Rationale.** Existing dependencies in `pyproject.toml` include defusedxml, markdownify and Beautiful Soup. Parse RSS 0.9x (including RDF), RSS 2.0 and Atom 1.0 with bounded, entity-safe XML parsing and JSON Feed 1.0/1.1 with schema checks. Normalize to one item type. Sort by publication time where available, preserve source order as fallback and tie-breaker. Use one formatter for posting and preview. Sanitize HTML before using Zulip's HTML-to-Markdown converter, escape source-controlled Markdown and mass mentions, allow safe HTTP(S) links, and bound the converted summary. Never fetch enclosures.

**Alternatives considered.** Auto-discovery and following article links expand the fetch surface beyond feeds. Browser-side preview would diverge from scheduled delivery and reveal operator network details.

## Ownership, scheduling and retries

**Decision.** Provision a realm-local Feed Bot through the realm internal bot lifecycle, including existing realms. Model the scheduler on `zerver/management/commands/deliver_scheduled_messages.py`. Claim due rows with short expiring leases and skip locked rows. Dispatch bounded concurrent workers carrying only feed ID, revision and lease ID. Fetch outside the write transaction. Lock and revalidate the claim, configuration and feature entitlement before committing messages, seen keys, notice edits and validators together.

**Rationale.** PostgreSQL can commit message creation through `zerver/actions/message_send.py` and deduplication in one transaction. On-commit publication and lease recovery keep repeated delivery from duplicating either items or overflow notices. Creator deactivation has no bearing on due work.

**Alternatives considered.** Per-feed cron configuration does not coordinate replicas. Marking an entry seen before sending risks loss, and marking it after an independent send risks duplication.

## Stable reader identity

**Decision.** Issue a durable binding for the exact narrow path copied from the UI. Parse URL operands with `zerver/lib/url_decoding.py`, validate supported terms, and resolve identity-bearing operands such as channel, sender and DM participants to IDs. Store an independent topic binding where tracking is necessary. Include the binding identifier in a purpose-separated Django signed envelope over realm, user, reset generation and exact path. Leave the representation extension outside the signature.

**Rationale.** `web/src/hash_util.ts` and the shared narrow URL fixture establish URL encoding. Names can change and an anchor message can disappear. Updating bindings in the same transaction as topic moves in `zerver/actions/message_edit.py` lets old links survive both cases. An opaque binding identifier also distinguishes a newly reused topic name from the old link.

**Alternatives considered.** API keys convey too much authority. A signature over a mutable display name alone cannot follow a move. Searching across all archived data would circumvent current narrow visibility.

## Conditional responses and isolation

**Decision.** Share the repeatable-read message query and viewer-specific serialization used by `zerver/views/message_fetch.py`. Authenticate and project the current newest 50 visible results on every request, including conditional requests. Fingerprint the ordered, feed-visible fields including current rendered content, sender/avatar, links and feed metadata. Cache assembled output for at most 300 seconds by realm, principal and generation (or spectator), resolved view, format and fingerprint. Use the current representation validator for conditional responses. Require downstream revalidation. Suppress bearer query strings and sensitive narrow paths in access, application, tracing and error logs.

**Rationale.** Message flags, partial channel history and view-dependent rendering make a generic channel cache unsafe. A fresh projection catches edits, moves, permission changes and deletes without a second invalidation system. Measure the projection cost separately from serialization reuse.

**Alternatives considered.** A URL-only cache and a TTL-only authorization check both allow stale disclosure. Event-driven invalidation of every narrow dependency adds substantial correctness risk.

## Credentials and portable addresses

**Decision.** Use the installed cryptography library's authenticated encryption with a dedicated installer-managed key, version ciphertext for rotation, and keep key material outside the database. Treat credentials and private addresses as replacement-only inputs. For portability, provide an explicit safe-to-export designation for a public, unauthenticated URL. Treat ambiguous URLs as private by default and disallow export of addresses with userinfo, query tokens, recognized secret patterns or company authorization. Preserve public, explicitly shareable paths. Never infer safety from the absence of a query string alone.

**Rationale.** A token may occupy an arbitrary path segment. No general URL parser can distinguish every public slug from a secret. The designation records the operator's knowledge at input time. Require the key for private inputs and validate this before fetching. Logs should contain cause codes and host-only summaries. Withhold excerpts and suppress secret-derived item fields or links when safe disclosure cannot be established.

**Alternatives considered.** Reversible masking in forms exposes stored secrets. Exporting only hosts as usable addresses would silently subscribe to different feeds. Use paused incomplete import records instead.

## Administration and transfer

**Decision.** Use a group-based realm permission defaulting to Members for create/preview, live channel access for enumeration, and a separate object-level maintenance check. Dispatch viewer-scoped events after commit. Gate OPML import/export independently for GA and reuse the creation action with an administrator as actor. Allow an incomplete, paused import to retain safe metadata.

**Rationale.** Realm permission settings in `zerver/models/realms.py`, channel access helpers in `zerver/lib/streams.py` and event dispatch in `zerver/actions/streams.py` already define these boundaries. OPML may carry neither a Zulip channel nor usable credentials.

**Alternatives considered.** Creator-owned bot accounts stop working after staff turnover. A realm-wide settings event could expose private channel metadata. Treating an imported internal address as approved would transfer trust between organizations.
