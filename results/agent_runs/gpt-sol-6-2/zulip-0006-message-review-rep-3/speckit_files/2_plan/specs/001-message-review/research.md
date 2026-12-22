# Message Review research

## Holding and delivery

**Decision** — Keep held items outside Message and UserMessage. Split validation from delivery preparation at the common channel-send boundary. Revalidate and build a fresh send request on approval with the original sender, client and timestamp. Allocate the ordinary message ID at approval and use delivery time for notification eligibility. Return a structured upgrade-required error before persisting an otherwise-held send from an unsupported client.

**Rationale** — zerver/actions/message_send.py prepares recipients, mentions, bots and other side effects for normal sends. Separate storage prevents fetch, search and unread leakage by construction. Fresh preparation accommodates permission and subscriber changes. New message IDs retain ordinary cursor semantics even when date_sent is older.

**Alternatives considered** — Filtering a pending flag across every consumer creates broad privacy dependencies. Returning a held ID as an ordinary ID breaks existing clients.

## Authorization and concurrency

**Decision** — Centralize current item access checks. Derive reviewer rights from channel read access and the effective group setting. Release ineligible claims on permission changes and enforce expiry synchronously on every relevant read or action. Serialize creates per realm and sender and mutations per held row. Use a consistent lock order for shared channel settings, trust group changes and approval. Require a version for reviewer decisions. Claim and transfer start a 30-minute lease. Successful claimer writes to the item are qualifying activity. Retrying, polling and merely viewing are passive.

**Rationale** — The channel/group model already governs effective membership. A fresh permission check and database serialization cover role changes and races between sender, reviewer and worker. A transaction can roll back both trust and delivery, with publish-on-commit.

**Alternatives considered** — Client-side filtering leaves alternate endpoints exposed. Distributed cache locks alone do not protect durable state.

## Attachments and updates

**Decision** — Use existing upload storage with review-specific ownership associations and access checks for downloads and previews. Use sender-only feed projections and authenticated review snapshots. Push content-free invalidations to explicit authorized users and previous viewers on revocation. Refresh snapshots on reconnect and discard revoked items.

**Rationale** — zerver/models and zerver/lib/upload support existing upload lifecycle. zerver/lib/events.py provides state registration and replay. Content-free invalidations avoid replaying private bodies from old queues.

**Alternatives considered** — Ordinary message attachment links or channel broadcasts would couple access to delivery. Long-lived download URLs undermine revocation.

## Email and background work

**Decision** — Use hashed, opaque seven-day email credentials whose usable lifetime ends earlier on item expiry, resolution or eligibility loss. Use separate actions and version-bind reviewer mutations to the rendered decision page. A stale reviewer action requires opening a freshly authorized view and explicitly confirming the current revision. Deduplicate per item for waiting email and per reviewer and notification type in rolling ten-minute windows. Track continuous offline intervals from signed-in client activity leases. Use persisted due work and bounded background batches for expiry, cleanup and reminders.

**Rationale** — Scheduled email and queue workers provide existing execution patterns. Durable deadlines and idempotency records let workers retry safely. Seven days gives email recipients time to act within the fourteen-day item lifetime.

**Alternatives considered** — State-changing GETs are unsafe with previews. A single last-active timestamp cannot prove uninterrupted offline time.

## Classifier and rollout

**Decision** — Administrators select deployment-approved destinations. Reject redirects and enforce destination policy at connection time. Isolate classifier calls in a worker with durable per-version attempts and an overall ten-second deadline. First snapshot the current item, then run the call outside the transaction, then apply the result only under a fresh version and pending-state check. Human claims take precedence over in-flight automation. Stage access through a realm availability flag and advertise a client capability separately.

**Rationale** — This bounds external disclosure and request latency, preserves human review and lets Cloud sequence partner access separately from Server rollout and client upgrades.

**Alternatives considered** — Synchronous classification delays sending. A raw free-form callback destination cannot enforce operator approval. A global date switch cannot support partner cohorts and self-hosted release packaging.

## Reporting

**Decision** — Keep content-free facts keyed by item, resolution source and delivery ID, with separate deletion actor and time. Compute medians from durations and ratios from counts. Define zero-denominator ratios as unavailable and use realm-local reporting days and partner-local working-hour calendars.

**Rationale** — analytics/ provides aggregation patterns. Preserving durable facts supports reporting after content purge and after ordinary message deletion.

**Alternatives considered** — Sampling logs cannot support exact counts or reproducible cohorts. Averaging per-day medians cannot produce the cohort median.

## Repository integration points

- zerver/actions/scheduled_messages.py rechecks send eligibility at execution. Audit scheduled messages, user-originated API/webhook sends and email gateway ingress. Give ordinary internal notices and already-approved deliveries an explicit internal path. If an ingress cannot report a hold, return an actionable failure before persistence.
- zerver/models/users.py provides the provisional-member threshold calculation. Apply the specified role exemptions separately. zerver/actions/user_groups.py provides group creation and membership audit/event helpers for the trust path.
- zerver/lib/attachments.py and zerver/views/upload.py cover orphan cleanup and file serving. Review access uses item-scoped authorization even for thumbnails. Exclude review data from ordinary export and archive paths and suppress external previews and third-party inline requests in held renders.
- zerver/lib/events.py and zerver/tornado/django_api.py provide registration and targeted post-commit events. web/src/scheduled_messages_feed_ui.ts provides a precedent for a distinct feed projection. Keep pending rows outside the ordinary message store.
- zerver/lib/queue.py and zerver/models/scheduled_jobs.py provide post-commit dispatch and durable due-work patterns. Use zerver/lib/send_email.py and the applicable transports in zerver/lib/push_notifications.py. Presence heartbeats can inform connection leases, including idle clients. With unknown connectivity, defer the waiting email until an offline interval can be established.
- zerver/lib/outgoing_http.py provides outbound request infrastructure. The classifier adds deployment-specific destination authorization and bounded response handling to that infrastructure.
- zerver/lib/onboarding_steps.py and web/src/onboarding_steps.ts provide the onboarding suggestion pattern. analytics/lib/counts.py provides aggregation patterns. Capture deletion attribution at zerver/actions/message_delete.py before ordinary message data is removed.
