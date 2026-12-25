# Phase 0 research

## Packaging and permissions

**Decision** — Follow the checked-in plugins, register an admin route as in `plugins/discourse-workflows/plugin.rb` and reuse the category-custom-settings outlet used by discourse-post-voting. Expose the same panel via a narrow category route for group moderators.

**Rationale** — `lib/guardian/category_guardian.rb` gates general settings more tightly than bridge management. Check direct membership in configured local moderation groups, excluding generated partner groups, on every management request.

**Alternatives considered** — Broadening category edit access grants unrelated powers. A site-admin-only panel fails delegated consent.

## Network boundary

**Decision** — Add an opt-in destination policy to FinalDestination URI checks and socket filtering. Bind private exceptions to local admin-approved link or invitation, purpose, hostname, port and IP set. Resolve and pin an approved address per connection, preserving hostname verification.

**Rationale** — The existing SSRF detector uses site-wide exceptions. A partner announcement alone cannot grant private access.

**Alternatives considered** — Global internal host settings affect unrelated requests. URL checks alone miss address changes at connection time.

## Content and identity

**Decision** — Use native posts and reviewables with plugin mappings. Use the email validation exception in `app/models/user.rb` narrowly for staged accounts and test token and automatic group callbacks. Maintain indexed primary email fingerprints through a batched initial scan and UserEmail commit hooks.

**Rationale** — Native records participate in local visibility and jobs. `lib/post_creator.rb` separates validation bypass from job suppression. Preserve jobs and recheck structural constraints inside the importer.

**Alternatives considered** — Shadow timelines lose search and notifications. Synthetic addresses risk mail and account claims. Username matching cannot establish identity.

## Consistency decisions

**Decision** — Use a PostgreSQL event log with per-topic serialization. The topic home orders concurrent changes and arbitrates reviews. Keep local writes visible while awaiting canonical order. Use a durable signed queue receipt from the receiver for unlink exceptions.

**Rationale** — Independent clocks cannot settle concurrent resolutions or prove prior enqueue. During partitions review decisions wait and unregistered work cannot qualify for carryover.

**Alternatives considered** — Redis alone loses transactional coupling. Arrival order differs across copies. A sender timestamp alone permits backdating.
