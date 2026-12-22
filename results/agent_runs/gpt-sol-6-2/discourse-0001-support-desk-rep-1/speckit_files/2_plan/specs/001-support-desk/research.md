# Support Desk Research

## Plugin boundary and availability

**Decision**. Follow the bundled layout in `plugins/discourse-solved`, with a disabled site setting and a hosting-managed availability decision. Register application integrations through plugin APIs and use targeted generic hooks only where absolutely required.

**Rationale**. The checkout provides plugin registration, settings and an existing group PM platform. Hosting must configure eligible Business and Enterprise sites during rollout. Keep one desk per inbox group, with that group as the v1 agent group and a separate admin-selected lead group.

**Alternatives considered**. A separate helpdesk application would duplicate the mailbox and PM authorization system. Core ownership would increase default application surface.

## Mail routing, numbering and policy

**Decision**. Integrate at the point where the receiver has resolved the inbound desk and sender and can still choose between a reply and new PM. Consult same-desk headers before unique subject reference. Apply current staff or ticket membership checks independently of that matching. Intercept both ticket reply routing and enabled desk inbound addresses before generic header handling or the group inbox’s unknown-sender grant. Reuse canonical primary and secondary email lookup and staged user creation, with an affirmative trusted authentication verdict for privileged actions. Preserve sender, reply keys and transport while prefixing ticket subjects in shared mail composition. Reserve references under a desk row lock, in the transaction creating ticket state. Prefixes use canonical uppercase ASCII letters and digits starting with a letter, and freeze after the first ticket. Bulk conversion allocates a contiguous sequence for the still-unconverted selection ordered by PM creation time and ID.

**Rationale**. `lib/email/receiver.rb`, `app/models/user_email.rb`, and existing PM creation supply the integration points. Locking and unique constraints prevent duplicate numbers and ticket records during conversion and mail retries. Concurrent live intake orders before or after the bulk allocation.

**Alternatives considered**. Computing max(number) allows reuse after deletion. Searching all desks by subject risks crossing inbox boundaries.

## Shared commands and scheduled work

**Decision**. Parse only contiguous leading command lines for verified staff and execute in input order. Individual invalid email commands record private feedback while valid commands and message content proceed. A macro application validates all its actions as a unit. Stage participant changes and ticket effects in transactions and record committed events and delivery intents. Use Sidekiq for post-commit work, with persistent idempotency keys. Match rules against UTC ten-minute buckets and run a rule at most once per ticket and bucket.

**Rationale**. `Service::Base` and existing job conventions provide policy, transactional coordination and retries. Actor context carries the applying user or desk automation identity and origin. A system identity has desk-local authority capped by explicit admin group grant delegation. Recheck effective authority when actions run.

**Alternatives considered**. Independent UI, mailbox and automation handlers would diverge. Executing asynchronous work within transactions would tie locks to network latency.

## Portal authorization and performance

**Decision**. Use Rails-rendered portal pages and matching JSON, opaque digest-backed tokens and isolated cookies, a single membership policy, and private no-store responses for personalized content. Share only inert assets and identical generic responses across recipients. Use indexed lookups, deterministic cursor pagination and scoped eager loads. For sites with multiple desks, use site-default branding for email entry and the aggregate list, and desk branding on ticket detail and desk mail.

**Rationale**. PM Guardian authorization includes forum behavior, while the portal must resolve a portal-only identity and current customer membership. Indexing keeps authorization immediate without sharing personalized responses. In staff flows, extend topic-aware whisper checks in Guardian, search, serializers and notifications without granting desk staff site-wide whisper access. Integrate assignment through a shared eligibility policy and the existing assignment plugin when enabled.

**Alternatives considered**. Reusing forum login would activate forum session semantics. Caching complete personalized responses would add revocation and identity-key complexity.

## Downloads and transcripts

**Decision**. Use the site-authorized HTTP path in `lib/final_destination.rb` and `lib/final_destination/http.rb`, checking desk eligibility and site authorization at every destination. Provider adapters may map links to supported download endpoints with explicit host policy. Stream to bounded temporary storage before publishing to a private object namespace or a tenant-separated non-public local directory. Stream through an authorized application endpoint without handing out a reusable storage URL. Use a bundled Ruby PDF library (Prawn, pinned through the plugin gem DSL) with packaged licensed fonts and a shared public/staff rendering layout. Render author, timestamps, message text and attachment names or authorized links. Serve staff PDFs through staff authorization and send the public PDF as a solved-mail attachment.

**Rationale**. The HTTP wrapper provides connection safeguards and still requires destination validation. Rendering from a controlled projection supports deterministic layout without external resource loading. Download retries preserve the original link and avoid exposing operational errors publicly.

**Alternatives considered**. Fetching provider landing pages as attachments would often save HTML instead of the file. Rendering web pages with an external browser adds deployment and resource-loading requirements.

## Lifecycle, SLA and reporting defaults

**Decision**. Use the committed solve time and a fixed 14-day reply cutoff. A shorter desk auto-close duration can close earlier. A timely customer reply returns Solved to Open. Explicit customer solve is allowed from an active state. Each solve transition creates a cycle, snapshots recipients and assignee, and queues mail with a delivery key per recipient. Recheck membership before delivery. Define the SLA due time from creation and configured priority target and recompute for priority changes before first response. Report first-response breaches by late or outstanding overdue response, using indexed desk-scoped aggregates. Attribute CSAT by solve-cycle assignee.

**Rationale**. Row locks serialize reply, close and solve actions. First-response measurements depend on public human staff messages. Immutable cycle identity distinguishes ratings and notifications after reopening.

**Alternatives considered**. A mutable single solved marker would conflate repeated solves and ratings. Reporting CSAT by present assignee would rewrite historical attribution.
