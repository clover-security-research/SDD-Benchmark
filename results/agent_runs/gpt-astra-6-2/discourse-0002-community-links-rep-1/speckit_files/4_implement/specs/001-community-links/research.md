# Community Links research

## Partner transport and discovery (FR-003, FR-020–021)

**Decision.** Centralize all peer fetches in a link-scoped client. Check the canonical scheme, host and port against the purpose of the request. Use FinalDestination URL validation at each hop and FinalDestination::HTTP for the actual connection. Extend those core interfaces with an optional per-request destination policy so the URI check and connect-time resolver both enforce locally approved origins and addresses. Retain verified TLS, except that an administrator may explicitly select HTTP on an approved internal VPN origin. Never carry authentication headers across origins. Reject protocol redirects on signed requests. Accept up to three individually validated redirects for media.

**Rationale.** In `lib/final_destination.rb`, `lib/final_destination/http.rb` and `lib/final_destination/ssrf_detector.rb`, URI checks and socket address filtering are distinct. Current internal-host allowances have wider scope than one partnership. Use the vetted addresses for the connection itself, retain hostname verification and preserve default behavior for all existing callers. Cache public manifests for at most five minutes. Refresh at preview/handshake and daily. Keep stable site identity pinned. Newly announced private hosts require local approval.

**Alternatives considered.** Changing the global allowance exposes unrelated HTTP clients. A separate DNS preflight cannot establish where a later connection will go.

## Authenticated lifecycle (FR-001–004, FR-022)

**Decision.** Store a digest of a high-entropy, one-use invitation. Bind the invitation to the intended peer origin. Fetch the preview without consumption. Consume under a PostgreSQL lock at confirmation, checking expiry, partner identity and site capacity. Use an idempotent confirmation operation so a lost response can recover the established relationship without consuming the code again. Keep recoverable protocol credentials encrypted with a site-held key, filter them from logs and omit them from serializers. Use OpenSSL HMAC-SHA256 with constant-time verification on exact signed request data, including peer/link identifiers, request target, timestamp and event identity. Re-sign retries with fresh request timestamps while preserving the original queue time and event ID. Coordinate key generations and retain the previous verification key for 24 hours.

**Rationale.** The digest supports single-use validation. The receiver needs access to the shared credential for verification and the sender for signing. The raw-body signature and comparison pattern exists in `plugins/discourse-github/app/controllers/discourse_github/webhooks_controller.rb`. Durable lifecycle state governs acceptance even for a correctly authenticated request.

**Alternatives considered.** A replayable invitation or a shared installation-wide credential cannot establish separate bilateral trust. Recording only the latest signing key interrupts in-flight requests.

## Ordered replication and recovery (FR-005–013, FR-019, FR-022, FR-024)

**Decision.** Persist inbox and outbox records in PostgreSQL with an indexed due time. Enqueue immediate Sidekiq work after commit and use a scheduled sweep for any missed wakeup or abandoned lease. Serialize work per topic, claiming ready work by queue time with a stable tie breaker. Use immutable origin mappings and transactional uniqueness on event identity, origin object and change revision to reconcile history with live events. Mark imported mutations with their cause to suppress echoes. Recheck enablement, link/bridge lifecycle, direction and eligibility before dispatch and before commit. Process dependency arrivals independently of waiting children. Bound missing-parent retries to ten at 30 seconds. Reschedule transport failures from one minute up to six hours, ending at seven days. Keep delivery receipts 30 days and retain durable topic/post mappings beyond that.

**Rationale.** Database uniqueness guards actual side effects when workers race or a response goes missing. Existing scheduled recovery patterns include `app/jobs/scheduled/redeliver_web_hook_events.rb`. Jobs can process unrelated topics concurrently while retaining ordering within a conversation. Lifecycle control messages must progress independently of paused content. A local unlink cancels unsent content immediately. Preserve enough verification state to acknowledge removal and allow only eligible deliveries already queued strictly before removal at the removing site, before the 72-hour deadline. Ordinary bridge removal has no closing allowance.

**Alternatives considered.** Redis jobs alone cannot supply a transactional receipt or retained delivery history. A single site-wide worker would allow a failed dependency on one topic to delay every bridge.

## Local media and access (FR-009, FR-013, FR-020–021)

**Decision.** Transfer source text and attachment descriptors for eligible posts. For secure source media use a partnership-authorized download scoped to a mapped post and attachment. Stream to a temporary file with enforced byte limits even if the announced size is absent, a 30-second read timeout and a bounded total read deadline. Hand verified files to `lib/upload_creator.rb` as the attributed user, associate them with the receiving post and use `lib/upload_security.rb` with its local access-control context. Reuse imports only inside a compatible access scope. Rewrite successfully imported references before local cooking. On failure preserve the original reference and record a sanitized error, without storing a signed download URL in public text. Repeat for attachments introduced by edits. Apply the same destination checks to externally fetched author images and logos.

**Rationale.** Downloading bytes successfully does not establish who may later read them. Verify secure retrieval as an authorized reader and as an outsider, including after disconnect. Keep protected media private throughout creation, revision and category moves. If the local store cannot preserve required access, handle the attachment as a failed import.

**Alternatives considered.** Hotlinking breaks offline reads. Downloading an unrestricted URL from Markdown or storing an unrestricted public copy of a protected file violates the origin and audience rules.

## Attribution and native posting (FR-010–016)

**Decision.** Negotiate a separate random link-specific email-matching key during pairing. Index HMAC-SHA256 of the lowercased current primary address on each side. Seed existing active users in batches, update on activation, address replacement or deactivation, and recheck the candidate's current address and active status before attribution. If index seeding is incomplete, defer attribution until ready. A missing or ambiguous match uses the link-scoped staged author. Never expose digests in public serializers. Rotate delivery keys independently. Preserve attribution of older contributions.

**Rationale.** A pairwise keyed index permits local indexed lookup without sending addresses or correlating authors across partnerships. Core user creation in `app/models/user.rb` has email validation and signup-token creation. Provide a narrowly marked email-less staged path that omits token creation and blocks all authentication, claiming, reset and promotion paths for those identities. Test absence of UserEmail and EmailToken rows. Preserve a unique dotted username, applying a deterministic collision suffix within length bounds. Profile and post serializers expose public display metadata only. Use a fixed partner badge on matched and shadow posts alike.

**Alternatives considered.** Fake addresses invite unintended mail and account claiming. A global email hash exposes unnecessary correlation. Bulk inserting posts misses ordinary notifications and indexing. Use PostCreator and revision/deletion APIs with an inbound-only scoped Guardian after eligibility and reference validation. Inspect slow-mode checks separately from validation switches in `lib/post_creator.rb`. Keep ordinary jobs enabled. Re-cook source locally, with link previews and inline media subject to local access and fetch policy.

## Category moderation and conflicting decisions (FR-017–019)

**Decision.** Attach one staff-visible, ownerless group to the category via CategoryModerationGroup. Derive its name from the slug with a deterministic collision disambiguator before the partner-mods suffix. Ordinary activity conveys the author's current origin category moderator assertion; only the associated bridge can change its grant. Use Guardian's category group moderation predicate for manager actions. Use the flag-origin site as the sole resolution authority. Either site's authorized reviewer submits an operation; the authority locks the flag, commits the first result and distributes it. A disconnected reviewer sees a pending decision.

**Rationale.** Existing category moderation and `Reviewable#perform` supply local permissions and transitions. A canonical operation prevents contradictory review outcomes across sites. Block alternative local resolution paths for these paired items until an authoritative decision is committed.

**Alternatives considered.** Site-wide staff privileges exceed the category's scope. Resolving independently and comparing timestamps allows both review actions to take effect.

## Placement and eligibility (FR-004–009)

**Decision.** Capture an immutable topic assignment at first eligible share. Match closest accepted ancestor; preserve destination placement on an outside-tree move. Offer public listed categories and explicit per-link restricted offers. Recheck offer and manager permission when committing consent. A formerly visible post becoming hidden or ineligible produces a content-free withdrawal for an existing mapping. Never backfill hidden source text.

**Rationale.** Category IDs are local and mutable placement cannot identify a shared topic. Stable mapping also permits deletion, recovery and late replies after a move.

**Alternatives considered.** Recomputing every delivery's bridge from current placement would sever moved discussions and could route existing content to a new audience.
