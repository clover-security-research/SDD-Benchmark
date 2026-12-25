# Phase 0 research

## Identity and staffing

**Decision.** Keep User and create a dated conversion linking it to Group. Query GroupUser membership and owner status on every use. Default to active human accounts and existing non-automatic groups or a new custom group. Allow domain enrollment. Exclude system identities, self-conversion and the last functioning admin to preserve recovery access.

**Rationale.** Existing group joining policies and history already cover staffing. A historical link keeps attribution tied to the correct roster after reconversion. Serialize conversions per site with a transaction advisory lock before counting active records.

**Alternatives considered.** Copying the user loses authorship continuity. Mirroring roles requires synchronization across every enrollment mechanism.

## Credentials and delivery

**Decision.** Gate independent authentication centrally in lib/auth/default_current_user_provider.rb and before provider linking or credential issuance. Keep the personal UserAuthToken as the root of a web switch. Bind Hub authorization to a manager and conversion at UserApiKey issuance, including app/services/user_api_key/device_auth/key_creator.rb.

**Rationale.** Token rotation preserves the underlying session record. Group#incoming_email_validator accepts pipe-separated addresses. Use the first valid configured destination, with a unique .invalid primary when absent or conflicting with another user. Resolve notification delivery independently at Jobs::UserEmail execution and suppress without a destination.

**Alternatives considered.** Impersonation has different authorization and lifetime rules. Sending to every alias risks duplicate delivery. A stored email alone can become stale.

## Publication and decisions

**Decision.** Pass an explicit actor and conversion through PostsController, NewPostManager, PostCreator and PostRevisor. Use a separate pending table and restricted decision screen. Preserve context in ReviewableQueuedPost payload if ordinary moderation intervenes.

**Rationale.** Team identity drives slow mode and last_editor_id grace checks. PostsController caches API results, so check authority before lookup and include actor and conversion in cache keys. The ordinary queue offers unrelated sanctions and broader moderator workflows.

**Alternatives considered.** Changing the author after creation misattributes events and limits. Giving owners moderation privileges expands access.

## Visibility and measurement

**Decision.** Use Guardian#can_see_group_members? alongside post visibility and scope checks per recipient. Extend WebHook.enqueue_post_hooks from config/initializers/012-web_hook_events.rb. Reuse Notification rows and app/models/concerns/reports for aggregates.

**Rationale.** Roster and content permissions can differ and change between enqueue and delivery. One read flag serves every member. A durable conversion and contribution join supports weekly distinct counts including former writers.

**Alternatives considered.** A shared staff-rendered payload discloses identities. Per-member notification copies scale with roster size and diverge on read.

All design choices are resolved for planning. Native Hub delivery remains a coordinated release dependency.
