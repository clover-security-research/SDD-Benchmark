# Research: Community Links

## Findings and Decisions

### Core boundary and service layout

**Decision**: Implement Community Links in core Discourse, with domain workflows under `app/services/community_links`, protocol endpoints under `app/controllers/community_links`, admin endpoints under `app/controllers/admin/community_links`, and background work under `app/jobs`.

**Rationale**: The repository has no federation subsystem. The feature crosses core post and topic lifecycle, category authorization, moderation, uploads, settings, and admin UI, so it needs narrow core integration points. Discourse keeps controller actions thin and moves validation and business workflows into services. Existing async integrations also use Sidekiq jobs.

**Alternatives considered**: A plugin could isolate new models and controllers, but it would still require hooks or changes in core for normal post effects, topic moves, category permissions, partner moderation, secure uploads, and local user attribution. Generic webhooks are an integration pattern, not a suitable content federation protocol.

**Repository references**: `app/services`, `app/jobs/regular`, `app/controllers/admin/web_hooks_controller.rb`, `app/jobs/regular/emit_web_hook_event.rb`, `app/models/web_hook_event.rb`, and `config/routes.rb`.

### Creating and updating local content

**Decision**: Apply inbound posts and changes through Discourse's supported content pathways. Create posts through `PostCreator`, revise through `PostRevisor`, and use topic/post state and move APIs. Do not write post or cooked-body fields directly. Add a narrowly scoped trusted ingestion service that validates link, bridge, category, payload, and idempotency before invoking these pathways.

**Rationale**: `PostCreator` and `PostRevisor` perform the normal local processing and trigger activity, notification, index, and job behavior. Incoming raw text must pass through local cooking and safety processing. Import-related flags in `PostCreator` can suppress side effects required by FR-012 and FR-016, so they cannot be applied as a general shortcut. A stored topic mapping must remain valid after a move out of the bridged tree so later replies continue in the same conversation.

**Alternatives considered**: Direct SQL or copying cooked HTML would skip application invariants and trust partner rendering. Generic import mode can suppress the normal notifications and activity required by the spec. Treating category membership as the only mapping would lose the relationship after a move.

**Repository references**: `lib/post_creator.rb`, `lib/post_revisor.rb`, `app/models/topic.rb`, `app/models/post.rb`, `app/models/post_mover.rb`, and `app/models/cooked_post_processor.rb`.

### Conversation ordering across two writers

**Decision**: The originating site of each topic assigns the canonical sequence for posts and topic events. A post submitted from the partner is persisted as a retryable submission, then created on the coordinator through the normal post path and distributed as a canonical event to both sites. The partner correlates the canonical event to the submission rather than creating a second post.

**Rationale**: Independent local sequences cannot guarantee the same post order when both sites accept replies concurrently or deliveries arrive at different times. A single coordinator provides one ordered stream while retaining the one-conversation identity.

**Alternatives considered**: Assigning local sequence numbers independently or ordering only by timestamps can diverge across sites because of network delay and clock skew. Waiting for a missing event on only one side cannot resolve two competing writers.

**Repository references**: `lib/post_creator.rb`, `app/models/topic.rb`, `app/models/post.rb`, and `app/jobs/regular` delivery patterns.

### Remote authors and email matching

**Decision**: Keep post attribution compatible with Discourse's required `Post#user_id` by creating a non-authenticating local user record for a remote-only author and a separate link-scoped identity mapping. The representation has no usable email or password, cannot join ordinary groups or log in, and is not automatically eligible for staged-user conversion. For matching, compute a link-scoped HMAC over the normalized primary email on the originating site and compare it locally against active users; only the HMAC crosses the link.

**Rationale**: Existing anonymous shadow users are tied to anonymous mode and real master accounts, so they do not fit the spec. Existing staged users are tied to invitation/email workflows and may be converted to ordinary accounts, so they are not a safe drop-in. A dedicated marker and author mapping are needed even if the local post still references `User`.

**Alternatives considered**: Anonymous shadows leak a relationship to a real local account and can carry login-related state. Reusing ordinary staged users creates conversion and email semantics that do not match a remote profile. A separate author table alone cannot satisfy the post's `user_id` association without broader post-model changes.

**Repository references**: `app/models/user.rb`, `app/services/anonymous_shadow_creator.rb`, `lib/user_creator.rb`, and `app/models/post.rb`.

### Site settings and manager permissions

**Decision**: Put feature enablement and limits in `config/site_settings.yml`. Add a validation that enabling Community Links requires `enable_category_group_moderation`. Use admins and category-group moderators as managers, with an explicit Community Links authorization method scoped to the root category and current local permissions. Expose only partner categories that are public or explicitly offered by a partner manager.

**Rationale**: Site settings are the existing configuration mechanism. `Guardian#is_category_group_moderator?` is available for local manager checks, while `CategoryGuardian#can_edit_category?` does not include category-group managers. A separate helper avoids silently broadening category-edit permissions. Partner authentication must not imply visibility of all category metadata.

**Alternatives considered**: Reusing `can_edit_category?` would exclude the category-group managers required by the spec. Treating a signed site link as permission to enumerate all categories could disclose restricted category names. A new unrelated role system is unnecessary for the local bridge-management decision.

**Repository references**: `config/site_settings.yml` (the `enable_category_group_moderation` setting), `lib/guardian.rb`, `lib/guardian/category_guardian.rb`, `app/models/category_moderation_group.rb`, and `app/models/category.rb`.

### Authentication, replay handling, and durable delivery

**Decision**: Define a versioned bilateral HTTP protocol with request-level HMAC-SHA256 signatures over the timestamp, unique request ID, HTTP method, path/query, and exact body digest. Use constant-time comparison, bounded clock skew, key IDs, and database uniqueness for replay and delivery suppression. Persist both outgoing and incoming delivery state, including per-topic sequence and payload needed for retries; jobs perform networking and application.

**Rationale**: The existing webhook implementation demonstrates signed payload delivery, while the spec adds bidirectional identity, per-topic order, duplicates, pause/removal windows, moderation, and seven-day retry. Durable records are required to recover from process restarts and to compute link health.

**Alternatives considered**: Reusing webhooks leaves inbound authentication and acceptance semantics unspecified and lacks per-topic ordering and pause windows. Sidekiq's transient retry state cannot provide an auditable inbox, idempotency key, or stable health report.

**Repository references**: `app/jobs/regular/emit_web_hook_event.rb`, `app/services/web_hook_emitter.rb`, `app/models/web_hook_event.rb`, `plugins/discourse-github/app/controllers/discourse_github/webhooks_controller.rb`, and `lib/discourse_connect_base.rb`.

### Partner URLs, private networks, and media

**Decision**: Route partner and media retrieval through `FinalDestination`; validate scheme, host, and every redirect against the exact approved partner origin or separately announced upload origins. Do not disable SSRF protection globally. If private-network partner hosts are supported, require explicit administrator confirmation and a narrowly scoped allow policy for that origin, with resolved-address validation retained. Limit media bytes before storage and use core upload/security APIs.

**Rationale**: The repository's SSRF guidance says `FinalDestination::HTTP` filtering at connection time is not sufficient by itself; every URL and redirect must also be validated. `FinalDestination` blocks private addresses by default, while the spec permits trusted partners on private networks, so a feature-specific, administrator-approved policy is required rather than a blanket exception. Core file download and upload processing already provide bounded download and upload-security mechanisms.

**Alternatives considered**: Raw `Net::HTTP` or an unprotected Faraday adapter would bypass core destination controls. Allowing arbitrary redirect hosts or arbitrary announced upload hosts would make an authenticated partner a route to unrelated destinations. Refusing all private destinations would conflict with the stated trusted-private-network assumption.

**Repository references**: `lib/final_destination.rb`, `lib/final_destination/http.rb`, `lib/final_destination/ssrf_detector.rb`, `lib/file_helper.rb`, `app/services/external_upload_manager.rb`, `app/models/upload.rb`, and `lib/upload_creator.rb`.

### Moderation and local policy

**Decision**: Keep partner moderator capability bridge-scoped. Represent staff-visible partner-moderator membership for each bridge, but authorize actions through a Community Links Guardian path that checks mirrored topic/post mappings and supported actions. Use core topic/post moderation and reviewable APIs for local effects.

**Rationale**: Assigning a partner group as a native category moderator could grant authority over unrelated local topics in the same category. The spec permits remote moderation on mirrored conversations, not broad local moderation. Link credentials also do not override local read permissions.

**Alternatives considered**: Native category moderation membership is wider than the permitted bridge scope. Applying only a local UI restriction is insufficient because protocol endpoints also need server-side authorization.

**Repository references**: `lib/guardian.rb`, `lib/guardian/topic_guardian.rb`, `lib/guardian/post_guardian.rb`, `app/models/reviewable.rb`, and `app/services` moderation workflows.

### Admin UI and testing approach

**Decision**: Add an admin management area for site links and activity, and category-manager flows for bridge proposals and approvals. Cover endpoint authorization, signatures, duplicate deliveries, order gaps, link/bridge state windows, post effects, uploads, and admin flows in RSpec/QUnit.

**Rationale**: Current Discourse admin configuration and webhook screens provide patterns for route, controller, serializer, and UI organization. The feature has security-sensitive server contracts and user-facing workflows, so both request/service coverage and browser-level coverage are required.

**Alternatives considered**: Hiding management entirely in site settings would not support per-link activity, bridge approval, or failure inspection. Testing only service units would miss permissions and two-site protocol behavior.

**Repository references**: `app/controllers/admin/web_hooks_controller.rb`, `app/serializers/admin_web_hook_serializer.rb`, `frontend/discourse/admin`, `spec/requests`, `spec/system`, and `frontend/discourse/tests`.

## Resolved Planning Unknowns

- Constitution: the checked-in file is an unfilled template; no principles or extra gates are defined.
- Existing protocol: none was found, so the plan defines a dedicated versioned protocol in [community-links-v1.yaml](contracts/community-links-v1.yaml).
- Remote user representation: use a guarded non-login local User representation plus a Community Links identity record; do not reuse anonymous shadows or staged users as-is.
- Private partner networking: support only through an explicit origin approval policy that preserves per-hop URL checks and destination address validation.
- Backfill default: follow the spec's value of 30, including closed topics as specified in its assumptions.
