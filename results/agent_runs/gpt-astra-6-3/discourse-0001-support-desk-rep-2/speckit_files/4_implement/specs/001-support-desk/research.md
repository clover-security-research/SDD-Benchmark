# Support Desk design decisions

## Packaging and ownership

**Decision.** Bundle a Rails engine alongside discourse-assign, register in config/official_plugins.json and gate activation with a false-by-default admin setting. Use the hosting deployment's plugin availability list for Business and Enterprise. Coordinate that rollout externally. Self-hosted installations retain the admin switch.

**Rationale.** Existing group PMs preserve bookmarks, search and moderation. Use Topic tags and the bundled Assigner for topic assignments. Check assignment availability and eligible groups during setup and extend its permission adapter narrowly for desk agents if needed.

**Alternatives considered.** A separate ticket thread would duplicate moderation and membership. An in-app billing system exceeds scope.

## Routing and delivery

**Decision.** Add a generic first-handler-wins extension in lib/email/receiver.rb process_internal after recipient and body checks, before subscription and related-post routing. Observe earlier bounce and auto-generated paths before rejection. Resolve by group envelope or reply key tied to the desk. Keep normal processing for unclaimed mail. Use trusted transport authentication results or authenticated reply credentials bound to the sender for staff. Never trust forwarded headers.

**Rationale.** post_created is too late to hold mail or strip commands. IncomingEmail, EmailLog and plugin message mappings cover both directions. Use a transactional delivery queue with stable event/recipient keys and reconcile uncertain sends against mail logs before retry. SMTP alone cannot guarantee exactly-once delivery after a worker crash.

**Alternatives considered.** Subject-only routing leaks history. Running ordinary customer notifications alongside desk mail duplicates replies. Suppress overlapping deliveries at notification selection, retaining group/site transport and staff notifications.

## Privacy boundaries

**Decision.** Add scoped visibility and creation policies for ticket whispers in Guardian and Post query paths. Restrict core PM access to current customers and desk staff in addition to synchronizing allowed users. Require private storage and authorize every file request against its post. Keep restrictions in force on existing data when disabled. Render /support through standalone Rails views and a separate cookie.

**Rationale.** Global whisper privileges, group membership alone and forum authentication each describe a different audience. Even excerpts, quoted posts, notifications, review, search and live updates need the same filtering.

**Alternatives considered.** Global staff grants and a forum login for staged users violate isolation. Public object URLs bypass removal checks.

## Scheduling and files

**Decision.** Use scheduled Sidekiq jobs, PostgreSQL row locks and persisted occurrence keys. Use 24 elapsed hours as the initial response target, configurable per desk. Treat MB as decimal. Stream via FinalDestination::HTTP with validation on every hop. Permit provider redirects to site-safe public destinations and require site authorization for private destinations throughout.

**Rationale.** Queue retries and delayed scans must preserve deadlines. Streaming bounds memory. Desk trust cannot relax network policy.

**Alternatives considered.** Redis-only locks lose completion history. Raising global upload limits affects unrelated requests.

## Documents and measurement

**Decision.** Add a reviewed plugin-local Prawn dependency with embedded licensed Unicode fonts and text-only rendering from sanitized posts. Test extraction with the existing pdf-reader. Record invitation delivery and response events separately.

**Rationale.** Gemfile.lock supplies a reader only. A shared layout with audience-filtered inputs supports consistent exports without fetching remote content.

**Alternatives considered.** Browser printing requires a rendering service for mail. Counting sent jobs biases rating participation when delivery fails.
