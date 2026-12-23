# Research: Community Links

## Decisions

### 1. Use a versioned, signed HTTPS JSON protocol

**Decision**: Provide a narrowly scoped `/community-links/v1` peer API for manifest discovery, invitation redemption/acceptance, category and bridge negotiation, event delivery, and removal/closeout. Sign canonical request bytes with HMAC-SHA256 using link credentials. Include request timestamp and unique nonce for replay limits, and a stable delivery ID and per-conversation sequence for event deduplication and ordering. Store the current credential and the previous credential with its 24-hour expiry encrypted at rest. Publish the request/response envelope in [contracts/community-links-v1.openapi.yaml](contracts/community-links-v1.openapi.yaml).

**Rationale**: Both peers are Discourse servers and need reciprocal authenticated control and content operations. A versioned contract makes those operations explicit and allows additive evolution. HTTPS plus per-link credentials provides a direct authentication boundary. Discourse's webhook implementation provides useful signing, telemetry, and retry precedent (`app/jobs/regular/emit_web_hook_event.rb`, `app/services/web_hook_emitter.rb`), but its generic event format and delivery lifecycle do not implement category consent, sequence ordering, bilateral secrets, or the longer feature-specific retry/closeout rules.

**Alternatives considered**: Reuse the generic WebHook API; rejected because it is an outbound notification mechanism and does not provide the bilateral lifecycle or durable receive semantics. Use a third-party federation library; rejected because this is a Discourse-only protocol with no identified dependency requirement and should use existing platform security and job infrastructure.

### 2. Redeem invitations server-to-server and activate only after explicit identity confirmation

**Decision**: An invitation contains the inviter's canonical HTTPS base address and a random single-use token. The receiving administrator submits it to their own server. That server redeems the token over HTTPS, fetches the inviter's manifest, and displays the inviter title, logo, and address. After the administrator confirms, the receiver completes acceptance using the invitation capability and establishes the shared credentials. Never put a shared link secret in the shareable invitation URL or browser response. Enforce expiry and single-use with a database-backed atomic consume operation; an interrupted handshake remains pending and can be retried safely until consumed or expired.

**Rationale**: The handshake provides the required identity review without relying on the inviter's display name as proof. Keeping the token as a short-lived bootstrap capability makes acceptance usable out of band while limiting authority to a single invitation.

**Alternatives considered**: Treat the invitation token itself as the long-term link credential; rejected because invitation leakage would grant ongoing access and rotation could not be independent. Accept automatically on token redemption; rejected because the spec requires the partner administrator to review and confirm identity.

### 3. Use a durable per-peer outbox/inbox with idempotency, ordering, and bounded retries

**Decision**: Persist each originated change as a delivery record before enqueueing delivery. Give each event a stable origin ID and monotonic conversation sequence; add a unique constraint for peer plus origin event ID. Persist attempt count, queued time, last status/error, and latency. Retry transient network/server failures with bounded backoff for up to seven days while the bridge remains active. On receive, authenticate, enforce removal cutoff and size/schema limits, atomically claim the delivery ID, then apply only when the required parent/sequence is available. Hold out-of-order replies for retry rather than creating separate topics. Maintain origin IDs on mirrored records and suppress changes whose actor is the federation importer to prevent loops.

**Rationale**: Sidekiq is already the asynchronous work queue, while PostgreSQL supplies the durable state and uniqueness constraints needed when Redis jobs retry or peers are unavailable. The existing webhook worker (`app/jobs/regular/emit_web_hook_event.rb`) and event model demonstrate the outbound job/telemetry pattern, but Community Links needs durable dedupe and order across two sites.

**Alternatives considered**: Synchronous delivery during post creation; rejected because peer downtime would block ordinary posting and latency would depend on remote availability. Redis-only deduplication; rejected because replay state must survive Redis eviction/restart and correlate to retained mirrored content. Reuse generic webhook events; rejected because they do not model inbound application or per-conversation parent dependencies.

### 4. Apply remote content through ordinary Discourse services

**Decision**: After protocol, permission, direction, category, exclusion, and idempotency checks, create or update content using `PostCreator`, `PostRevisor`, `PostDestroyer`, and native topic/reviewable moderation operations. Persist remote topic/post identities alongside local IDs. Bypass only checks proven to be local-composition-only and necessary for trusted federated imports; do not use broad `skip_validations` or `skip_guardian` switches as a substitute for explicit inbound authorization.

**Rationale**: The native content paths produce ordinary indexing, notification, activity, and upload-reference behavior required by FR-021/FR-025. Direct SQL or a separate mirrored-content store would bypass those behaviors and create a second content model.

**Alternatives considered**: Store remote posts as external-only records; rejected because they would not participate in ordinary topic lists, search, digests, notifications, and moderation. Disable all local validations for inbound content; rejected because a valid peer event still must obey bridge scope, category permissions, content exclusions, and local safety rules.

### 5. Map remote authors to a local non-login user; match accounts with a keyed value

**Decision**: Maintain a `CommunityLinkAuthor` mapping for each peer account and associate it with a staged local `User` that has no usable authentication credential and an opaque internal address. Keep partner display name, avatar, profile URL, and moderator state on the mapping. Before creating this identity, derive a privacy-preserving match value from the normalized primary email using a dedicated key derived from the link secret; transmit only the keyed HMAC and compare it in constant time against local candidates. Do not use `User.email_hash`, which is an unsalted MD5 value used for Gravatar. Ensure feature-managed staged identities are not converted, mailed, or removed by ordinary staged-user cleanup while referenced by mirrored posts.

**Rationale**: Discourse posts require a local user foreign key and existing post creation expects a `User`. A mapping preserves partner metadata and stable identity across profile changes. A per-link keyed match prevents direct email disclosure and prevents a reusable unsalted digest from serving as an identifier.

**Alternatives considered**: Create a normal account with the remote email; rejected because it exposes the email, may collide with local accounts, and would permit unintended login/recovery. Reuse unsalted `User.email_hash`; rejected because it is reversible by dictionary matching and is already public in avatar URLs. Use the partner username alone for matching; rejected because usernames are not globally unique or stable.

### 6. Resolve bridge scope dynamically and use native category moderation groups

**Decision**: Persist the local and peer root-category mapping for each accepted bridge and resolve descendants using category parentage/`Category.subcategory_ids` at event time, including categories created after acceptance. Represent mapped subcategories beneath the corresponding local root. Create a local moderation group for each bridge, associate it with mapped categories using the category moderation model, and synchronize remote moderator status. Require category group moderation to be enabled before activating Community Links.

**Rationale**: Dynamic tree resolution satisfies future-subcategory behavior and avoids stale snapshots. Native category moderation group associations plug into Guardian and review queue permission checks.

**Alternatives considered**: Snapshot descendant category IDs on acceptance; rejected because new subcategories would be omitted. Add a separate custom moderator authorization path; rejected because it would duplicate Guardian and review-queue semantics. Relevant precedents are `app/models/category.rb`, `app/models/category_moderation_group.rb`, and `lib/guardian/category_guardian.rb`.

### 7. Import media only from validated, link-scoped hosts and store local copies

**Decision**: Parse eligible upload references from raw post content. Permit only the peer's base host and currently announced upload hosts. Validate the initial URL and each redirect using `FinalDestination`; apply explicit per-link destination authorization for private-network partners rather than a global SSRF exception. Stream with a strict byte cap, inspect/process through `UploadCreator`, and rewrite references to local upload URLs. If import fails, retain post text, record a structured failure, and apply the spec's original-reference fallback.

**Rationale**: `FinalDestination` and the platform upload pipeline already enforce core network and media safety. Locally copying media satisfies availability after peer removal while host allowlisting and streaming limits constrain SSRF and resource use.

**Alternatives considered**: Fetch arbitrary URLs found in markdown; rejected because post content is untrusted and can target unrelated/private resources. Keep only partner URLs; rejected because content would fail when the peer is unavailable. Relevant code includes `lib/final_destination.rb`, `lib/file_helper.rb`, `lib/upload_creator.rb`, and `lib/upload_markdown.rb`.

### 8. Extend Discourse core admin UI and site settings

**Decision**: Add a staff-only admin config area for relationship, bridge, invitation, and delivery-health operations; add server-side site settings for master enablement, maximum links, backfill count, and upload limit. Use the current admin route map/sidebar, `DPageHeader`, FormKit, `d-table`, standard empty states, and translated strings. Record human lifecycle actions with `StaffActionLogger`/`UserHistory`; use delivery records for transport telemetry.

**Rationale**: Link/bridge workflows and delivery health are persisted operational data and cannot be represented by settings alone. Existing webhooks provide a comparable admin CRUD/detail flow; site setting definitions and translations remain the established configuration mechanism.

**Alternatives considered**: Encode links as site settings; rejected because secrets, lifecycle, bridge relations, and delivery history need relational storage. Expose management only through APIs; rejected because the spec requires self-service administrator and category-manager workflows.
