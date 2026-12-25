# Phase 0 research

## Packaging and authority

- **Decision** Follow the bundled engine layout in `plugins/discourse-assign`. Register a default-off site setting. Use hosting configuration for Business and Enterprise availability. Keep per-desk policy in plugin tables.
- **Rationale** Group membership changes must take effect immediately. Resolve admin, inbox and lead privileges through Guardian on each operation, including asynchronous execution. Bind scoped integrations to a concrete current member using the scope mapping pattern in `plugins/discourse-events/plugin.rb`.
- **Alternatives considered** Global moderator privileges leak across desks. A hard dependency on Assign would disable ownership where that plugin is off. Keep a canonical ticket owner and bridge enabled Assign operations bidirectionally through one service with recursion suppression.

## Mail routing

- **Decision** Introduce narrowly scoped plugin callbacks in `lib/email/receiver.rb` before group sender filtering in `create_group_post`, before generic recipient expansion and at early bounce/automatic-response handling. Use IncomingEmail and EmailLog for both directions. Preserve core scoring, parsing, upload handling and transport.
- **Rationale** Generic `add_other_addresses` considers BCC and can grant access too early. A post-created listener also misses rejected mail. Require trusted transport authentication tied to the resolved staff address for privileged messages. Quarantine uncertain staff identity for review.
- **Alternatives considered** Global unknown-sender changes affect ordinary inboxes. A parallel mailbox loses reply keys and core delivery behavior. Route keyed replies as well as direct group mail through the same ticket policy.

## Confidentiality

- **Decision** Scope Guardian and SQL post filtering to ticket topics. Use explicit regular-post projections and private objects with authenticated streaming. Provision private storage for desk files even where ordinary uploads are public. Reject unsafe attachment publication if unavailable.
- **Rationale** `lib/guardian/topic_guardian.rb` and `app/models/post.rb` apply different whisper checks. `lib/guardian/upload_guardian.rb` uses the access-control post and core download paths can depend on site secure-upload settings. Check every original, derivative and embedded resource.
- **Alternatives considered** UI hiding, reusable public URLs and site-wide whisper grants fail revocation. Use separate Rails portal pages and a scoped cookie to avoid forum bootstrap, login tracking and shared client stores.

## Processing and measurement

- **Decision** Serialize mutations in PostgreSQL, queue durable delivery intents, and use Sidekiq for downloads, mail, PDF rendering and timed evaluation. Add a pinned plugin dependency on Prawn with locally licensed Unicode fonts and use existing pdf-reader for assertions.
- **Rationale** The lockfile supplies a reader. A local writer can render normalized text and attachment labels without loading remote images. Store a resolution snapshot so later edits and queue delays cannot change the resolving exchange.
- **Alternatives considered** Browser printing cannot reliably attach a PDF to mail. Synchronous network work blocks the conversation. Redis-only deduplication can expire before redelivery. SMTP acceptance can be ambiguous after a crash, so reconcile uncertain sends against delivery logs before replay.

## Policy choices

- **Decision** Measure targets from receipt in UTC, snapshot target at creation and closing interval at solve. Treat each continuous condition as one rule episode. Use one rating per recipient per resolution with optional comment. Apply current membership before sending or accepting feedback.
- **Rationale** Policy edits should leave historic measures reproducible. Separate episodes permit another run after leaving and returning to Pending.
- **Alternatives considered** Recomputing old deadlines changes historical results. A permanent ticket-level rule flag suppresses later valid runs. Count 250 MB as 250,000,000 bytes and test the exact boundary.
