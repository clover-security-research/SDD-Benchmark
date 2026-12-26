# Phase 0 research

## Packaging and consent

**Decision** Follow plugins/discourse-assign for a tracked Rails engine with plugin.rb, settings, locales and Ember extensions. Use a disabled setting with a validator for enable_category_group_moderation and recheck both at runtime. Use Guardian with direct local category moderation membership for management. Exclude generated partner grants from management.

**Rationale** script/list_bundled_plugins enumerates tracked plugin directories. Category-level moderation need not confer partnership control.

**Alternatives considered** A separate daemon would duplicate site permissions. Site staff alone would exclude managers.

## Trust and networking

**Decision** Use Ruby SecureRandom, OpenSSL HKDF and HMAC-SHA256 with separate proof, delivery and matching keys. Exchange the random invitation seed privately. Encrypt secrets with deployment-managed keys. Require HTTPS for control and content. Permit HTTP only for explicitly approved private media. Approve private destinations locally, including changes to declarations.

**Rationale** lib/final_destination.rb validates URIs while lib/final_destination/http.rb filters connections via SSRFDetector. Add an optional immutable per-request policy at both layers for exact approved origins and address ranges. Keep default callers unchanged.

**Alternatives considered** Global allowed_internal_hosts widens unrelated access. A signature alone provides no confidentiality.

## Accounts and content

**Decision** Index current primary addresses by a link-specific keyed digest, built in batches and maintained on UserEmail changes. Recheck against live records. Use User#skip_email_validation on each managed staged save and suppress mail, authentication and conversion explicitly.

**Rationale** app/models/user.rb permits this path but app/services/notification_emailer.rb allows staged recipients. Reuse lib/post_creator.rb and PostRevisor for native cooking and side effects, with narrowly selected import options after authorization.

**Alternatives considered** Synthetic mailboxes create login risks. Direct post inserts bypass notifications. Global validation overrides affect local submissions.

## Ordering and moderation

**Decision** Persist per-topic streams in PostgreSQL. Let the topic origin assign canonical shared order and serialize competing mutations and flag decisions. Partner writes remain locally visible pending acknowledgement. Store canonical positions separately and project shared order in the topic stream while preserving native post numbers and permalinks.

**Rationale** Concurrent local replies can otherwise appear in different orders. A disconnected reviewer must wait for authoritative confirmation. Use the same decision path for both queues.

**Alternatives considered** Redis job order cannot survive retries or reconcile simultaneous writers. Comparing wall clocks fails under skew.

## Capture and operations

**Decision** Use transactional change records and after-commit Sidekiq wakeups with periodic recovery. Inspect creation, revision, status, move, deletion and review paths for transaction coverage. Use plugin events such as post_created and topic_status_updated for wakeups only where emitted after commit.

**Rationale** Durable rows close the crash window and allow measuring attempts separately from unique changes.

**Alternatives considered** Polling updated timestamps misses reversals. Synchronous remote calls delay ordinary posting.

All design choices resolved for planning. Validate compatibility against the release branch separately from this checkout.
