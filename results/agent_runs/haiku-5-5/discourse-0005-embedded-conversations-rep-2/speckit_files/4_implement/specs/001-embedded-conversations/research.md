# Research: Embedded Conversations

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Date**: 2026-12-23

This document resolves the technical questions behind the plan. Each decision lists what was verified in the repository, the choice made, the rationale, and the alternatives rejected. Verification was done by reading code in this checkout; items that still need a check during implementation are listed under "Open verification".

## Verified facts about the current code

| Area | Fact (file) |
|---|---|
| Host matching | `EmbeddableHost.record_for_url` matches host and optional `allowed_paths`; `url_allowed?` gates embed endpoints (`app/models/embeddable_host.rb`). Host list cached in `DistributedCache`. |
| Host import user | `EmbeddableHost#user_id` is the author used for imports (`TopicEmbed.import`, `app/models/topic_embed.rb`). |
| Visitor comments | `EmbedController#comments` builds `TopicView` with `current_user` and `exclude_first`/`exclude_hidden`; calls `discourse_expires_in 1.minute` (`app/controllers/embed_controller.rb`). |
| Shared cache | `discourse_expires_in` stores the response in the anonymous cache only when `can_cache_content?` (no `current_user`, no `authentication_data` cookie) (`app/controllers/application_controller.rb:565-573`). `Middleware::AnonymousCache.anon_cache` sets `ANON_CACHE_DURATION` (`lib/middleware/anonymous_cache.rb:50`). |
| Count endpoint | `EmbedController#count` already omits topics the viewer cannot see. |
| Topic import | `TopicEmbed.import` creates or updates the topic and first post, keyed by normalized URL, with `content_sha1` change detection and `TopicEmbedAlias` aliases. Applies `EmbeddableHost` tags and user on import. |
| Remote article fetch | `TopicEmbed.find_remote` uses `FinalDestination` with `validate_uri: true`, `max_redirects: 5`, `follow_canonical: true` (`app/models/topic_embed.rb:186`). |
| Retrieval job | `Jobs::RetrieveTopic` and `TopicRetriever` throttle per 60 seconds (`lib/topic_retriever.rb`). |
| Category moderation | `CategoryModerationGroup` model exists. `Guardian#is_category_group_moderator?` and `moderated_category_ids` depend on `SiteSetting.enable_category_group_moderation` (`lib/guardian.rb:156-167`, `:761-763`). Default is `false` (`config/site_settings.yml:1332`). |
| Moderator scope in visibility | `visible_topic_scope` ORs `category_group_moderator_scope` for deleted topics, then applies `secured_regular_topic_scope` (`lib/guardian/topic_guardian.rb`). `filter_visible_posts_without_topic_check` ORs `moderated_topics` without a read check (`lib/guardian/post_guardian.rb:370-383`). `reviewable_post_scope` applies `visible_topic_scope` first. |
| Read access | `can_see_category?` uses `secure_category_ids_set`, which does not include moderated categories (`lib/guardian/category_guardian.rb`). `can_see_topic?` checks `can_see_category?` (`lib/guardian/topic_guardian.rb:254`). |
| Topic creation vs reply | `can_create_topic?` requires `create_topic_allowed_groups`; `can_create_post_on_topic?` and `can_create_post?` govern replies (`lib/guardian/topic_guardian.rb`, `lib/guardian/post_guardian.rb:159`). |
| Staff log | `StaffActionLogger#log_embeddable_host` writes `UserHistory` with `embeddable_host_create` (id 73), `_update` (74), `_destroy` (75) (`app/services/staff_action_logger.rb:1119`, `app/models/user_history.rb:136-138`). `UserHistory` is staff-only. |
| Problem checks | `ProblemCheck` base class and `ProblemCheck::Collection` exist (`app/models/problem_check.rb`). |
| Feed-like code | No scheduled feed import exists. `lib/feed_element_installer.rb` and `lib/feed_item_accessor.rb` are theme/plugin element helpers, not a feed fetcher. |
| Avatar from URL | `app/jobs/regular/download_avatar_from_url.rb` exists. |
| CSV export | `app/jobs/regular/export_csv_file.rb` exists; `app/jobs/scheduled/clean_up_exports.rb` exists. |
| Name suggestion | `UserNameSuggester.suggest` in `lib/user_name_suggester.rb:7`. |
| SSRF | `FinalDestination` (`lib/final_destination.rb`) with `FinalDestination::SSRFDetector` (`lib/final_destination/ssrf_detector.rb`). Site-wide allowance via `SiteSetting.allowed_internal_hosts`; no per-call private-network option found. |
| JWT | `jwt` 3.3.1 is in `Gemfile.lock` as a transitive dependency of other gems; it is not in `Gemfile`. |
| Encryption | No ActiveRecord encryption configuration or `encrypts` usage was found in `config/` or `app/`. `GlobalSetting.safe_secret_key_base` is used for HMAC (`app/models/email_login_code.rb:48`). |
| Frontend | Ember 7.3 (`frontend/discourse/package.json`). Existing embed auth: `embed-auth-flow` service and modal, `embed-storage-access` initializer, `embed-mode` lib. Admin embedding UI under `admin/customize/embedding` (routes in `config/routes.rb:316-318`, `:384`). |
| Governance | `CODEOWNERS` assigns the JSON:API Kit to `@Flink`. No Kit change is needed. |
| Constitution | `.specify/memory/constitution.md` is the unfilled template. |

## R1. Reader token verification library

- **Decision**: Use the `jwt` gem with `algorithm: "HS256"` pinned and `verify_iat`/`verify_expiration` enabled, and promote `jwt` to a direct entry in `Gemfile` at its locked version (3.3.1). Reject any token whose header `alg` is not HS256 before verification.
- **Rationale**: The gem is already in the lockfile and is maintained, and pinning the algorithm avoids the `none` and algorithm-confusion classes of bug. Verification is security-sensitive, so a reviewed library is preferable to hand-rolled HMAC parsing.
- **Alternatives considered**: Hand-written HMAC with `OpenSSL::HMAC` and `Base64` (no Gemfile change, but more code to review). Rejected because the verification surface (header, claims, `exp`/`iat`, grace key) is where mistakes happen.
- **Note**: Promoting an existing locked gem does not add new code to the bundle, but it is a `Gemfile` change and needs a reviewer's sign-off in the normal way.

## R2. Sign-in key storage

- **Decision**: Store the current and previous keys in `embeddable_hosts` as encrypted text columns, `sign_in_key` and `previous_sign_in_key`, using Rails' attribute encryption (`encrypts`). The encryption keys are derived from `GlobalSetting.safe_secret_key_base` with a dedicated salt via `ActiveSupport::KeyGenerator`, and are configured in an initializer. Keys are 32 random bytes, base64url-encoded, shown once.
- **Rationale**: FR-041 requires encryption at rest. Verification needs the plaintext key, so hashing is not an option. Deriving from the existing secret avoids a new operator-managed secret.
- **Alternatives considered**: Store plaintext (fails FR-041). Store a hash (cannot verify signatures). A new `GlobalSetting` secret (one more operator step; the derived approach is equivalent in strength for this purpose).
- **Consequence**: Rotating `secret_key_base` makes stored keys unreadable. The runbook must say so, and the recovery path is to generate a new key through the team.
- **Open verification**: Confirm the Rails 8.1 encryption configuration API in this app and that `encrypts` works with the existing `GlobalSetting` loading order.

## R3. Team moderation and read access

- **Decision**: Model the team's moderation rights as a `CategoryModerationGroup` row (host category, team group). Enabling `embed_conversations_enabled` requires `enable_category_group_moderation`; the admin page explains what that setting changes for all categories. Before team moderation ships, add a guardian audit test and a fix for `filter_visible_posts_without_topic_check` so that moderated topics are still subject to topic read access.
- **Rationale**: `CategoryModerationGroup` already drives review queue, flags, hide, close, pin and unlist through `is_category_group_moderator?` and `can_perform_action_available_to_group_moderators?`. Reusing it meets FR-023 and FR-025 with the existing audit trail, without adding per-action permissions.
- **Read-access finding**: `category_group_moderator_scope` is ORed in at several list and post filters. In `visible_topic_scope` the OR is followed by `secured_regular_topic_scope`, so topic reads stay restricted. In `filter_visible_posts_without_topic_check` the OR is `EXISTS (moderated topics)` with no read check; whether this is safe depends on the caller, and each caller must be checked. The spec's assumption that moderation does not widen read access is therefore not guaranteed by current code and must be proven by test (SC-005 audit).
- **Alternatives considered**: A new per-host moderator guardian branch in `TopicGuardian` (touches every moderation surface, more risk). Auto-enabling `enable_category_group_moderation` silently (changes moderation site-wide without consent). Rejected both.
- **Open verification**: Enumerate callers of `filter_visible_posts_without_topic_check` and of `moderated_category_ids`, and confirm each applies topic read access.

## R4. Visitor vs reader caching

- **Decision**: Keep `EmbedController#comments` as the visitor-only HTML view with the one-minute shared cache. Its restricted branch renders the count and teaser. Add `EmbedReaderController` JSON endpoints that never call `discourse_expires_in`, respond with `Cache-Control: private, no-store`, and act as the linked user. Add a narrow change to the anonymous-cache middleware so that any request carrying the reader header is never stored or served from the anonymous cache.
- **Rationale**: `can_cache_content?` checks only for `current_user` and the auth cookie, so a reader request (which has neither) would otherwise look cacheable. Separate endpoints mean reader data is never rendered into a document that is shared.
- **Alternatives considered**: One HTML endpoint that varies by reader (would need `Vary` on a header that caches do not respect, or would bypass the cache for everyone). Rejected.

## R5. Feed fetch, intranet hosts and SSRF

- **Decision**: Fetch feeds with `FinalDestination.new(url, validate_uri: true, max_redirects: 5)` and `FinalDestination::HTTP`. Enforce the 5 MB limit while reading the body, not after. For intranet hosts only, add a per-call option to `FinalDestination` (for example `allow_private_networks: true`) that relaxes the IP check for that call and is set only by the feed job when the host is marked intranet and `embed_conversations_allow_intranet_hosts` is on. Every redirect hop is re-validated unless the option is set, and then the hop is checked against the same allowance rule.
- **Rationale**: `FinalDestination` is the repository's required SSRF control. A per-call option keeps the allowance narrow. The site-wide `allowed_internal_hosts` list cannot express per-host intent.
- **Alternatives considered**: Adding intranet host names to `allowed_internal_hosts` (site-wide, rejected). Turning off SSRF checks for the feed job (violates CLAUDE.md).
- **Open verification**: Confirm how `FinalDestination` exposes body size limits and whether `FinalDestination::HTTP` supports streaming with a cap. If not, add a bounded read in the feed fetch helper.

## R6. Article-to-host association

- **Decision**: Add nullable `topic_embeds.embeddable_host_id`, set on import from `EmbeddableHost.record_for_url`, and backfill once in a post-deploy migration for existing embeds whose URL matches a host.
- **Rationale**: Per-host reporting and the commenter export need "articles of this host". The spec allows two hosts to share a category, so category membership alone is wrong.
- **Alternatives considered**: Join on category and URL at query time (no schema change, but slow and ambiguous for shared categories). Rejected.

## R7. "Open full discussion" sign-in without violating FR-007

- **Decision**: The embed asks the reader endpoint for a single-use handoff ticket (`POST /embed/reader/handoff`, header token). The embed opens a new top-level tab to a forum endpoint that exchanges the ticket for a normal forum login. The ticket is stored in Redis under a random key with a 60-second TTL and removed on first read (`GETDEL`). The token itself never appears in a URL.
- **Rationale**: US2-4 needs a forum login, but FR-007 forbids the embed session from creating one. A top-level navigation on the forum origin is a normal login, not an embed session. Single-use, short-lived tickets prevent replay and keep the credential out of logs.
- **Alternatives considered**: Pass the reader token in the URL (leaks through logs and history). Create the login inside the iframe (violates FR-007). Rejected.
- **Open verification**: Confirm the existing forum login helper used after a verified external sign-in, so the ticket exchange logs in the same way.

## R8. Settings and defaults

- **Decision**: Add these site settings in the `embedding` area of `config/site_settings.yml`:
  - `embed_conversations_enabled` (bool, default false, client true)
  - `embed_conversations_reader_token_max_age_hours` (integer, default 24, min 1, max 168)
  - `embed_conversations_feed_check_interval_minutes` (integer, default 15, min 5)
  - `embed_conversations_comment_min_trust_level` (trust level, default 0)
  - `embed_conversations_allow_intranet_hosts` (bool, default false)
- **Rationale**: FR-035, FR-036, and the spec's intranet admin gate need settings. Validators implement the 168-hour and 5-minute bounds (US8-4).

## Decisions taken without clarification

The spec left these open or implicit. Each decision was taken because the spec's stated intent points one way, and each is listed so a reviewer can redirect it.

1. **Token claims**: The spec refers to a "Reader Token section" that does not exist. Claim names are pinned in `contracts/reader-token.md`: `host`, `sub`, `email`, `name` (optional), `avatar` (optional), `iat`, `exp`. These follow the Key Entities description.
2. **Reader token transport**: Request header, held in iframe memory (plan, Design Summary 1). The spec does not dictate transport.
3. **Comment permission**: Replies require the normal reply permission on the category, not topic-create permission. This matches FR-008, which removes only the category create requirement. Hosts must grant reply permission to the readers' groups; the host page shows a warning when the host category does not.
4. **Count for members-only topics**: The comments embed shows the count in the teaser (FR-014). The existing `count` endpoint keeps omitting members-only topics, unchanged, because its behaviour is not in scope.
5. **Export format**: CSV, async via `ExportCsvFile`, one download per request, maximum one-year period (spec assumption).
6. **Feed sitemap bodies**: Sitemap entries are fetched individually through `ImportEmbedFeedEntry`, capped per check at 100 new entries (spec FR-027).
7. **Revoked team member**: Access is checked on every request, so removal is effective on the next request (spec edge case).
8. **Refusal history for teams**: Stored in `embed_host_events` because `UserHistory` is staff-only (FR-004).
9. **Event retention**: `embed_host_events` rows are kept 90 days and cleaned by a scheduled job. Not in the spec; chosen to bound growth.
10. **Hosts with no team**: Commenting stays off (FR-038), and the feed still runs if a feed URL is set (feed is separate from commenting, per US5).

## Open verification

These checks happen during implementation and before the related tasks are marked done:

1. Rails 8.1 attribute encryption setup in this app (R2).
2. Callers and read checks for `filter_visible_posts_without_topic_check` and `moderated_category_ids` (R3).
3. `FinalDestination` body-size handling and the shape of the intranet option (R5).
4. Forum login helper used after a verified external sign-in (R7).
5. Column list of the existing admin user export, to define the commenter CSV's identity and activity columns without email or IP (FR-032).
6. Whether `UserDestroyer` and `UserAnonymizer` run `dependent` associations, so reader links are cleared on deletion or anonymisation (edge case).
7. Anonymous-cache middleware conditions, to confirm the reader header bypass (R4).

### Decisions added during implementation

11. **Migration timestamps**: Migrations use hand-picked timestamps (`20261223100000`–`20261223100400`) because the generator needs Ruby, which is not installed where this was implemented. Regenerate or confirm the names before merge.
12. **Audit logging**: Sign-in key changes and commenter exports use `StaffActionLogger#log_custom` with custom types. The host update reuses the existing `embeddable_host_update` action. No new `UserHistory` enum ids were added.
13. **Sign-in key rotation**: One method serves both cases. It generates a key when none exists and rotates it otherwise, keeping the previous key valid for one hour.
14. **Commenter export**: Queued through `ExportCsvFile` with entity `embedding_host_commenters`. The response carries `status: "queued"` and no export id, since the `UserExport` row is created later by the job.
15. **Team host payload**: A separate `EmbeddableHostTeamSerializer` serves the host page. The admin serializer gains only `team_group_id`. The team payload never includes key values.
16. **Feed intranet allowance**: `FinalDestination` gained an opt-in `allow_private_networks` option, default false. Only the feed check passes it, and only when `embed_conversations_allow_intranet_hosts` is on. Blocked ranges stay blocked.
17. **Moderated read path**: `PostGuardian#filter_visible_posts_without_topic_check` now applies topic read access inside the moderated-categories clause, so moderation never widens read access.
18. **Reader-facing embed URL**: The reader frontend takes the article URL from `document.referrer`, the same source `prepare_embeddable` uses. The postMessage contract does not carry an embed URL.
19. **Reader rendering**: Cooked comment bodies are server-rendered and sanitized, so the frontend renders them with `trustHTML`. Names and other fields are escaped with `{{}}`.
20. **Reader mount point**: `EmbedReaderConversation` is mounted after `EmbedTopicFooter` in `topic.gjs`. It renders only in embed mode with the feature on. `post/embedded.gjs` is not changed, because the reader list is a separate component and not a per-post variant.
21. **User menu visibility**: The Embedding tab shows for any signed-in user when the feature is on. The current user payload has no team flag, so the index endpoint is the gate and returns an empty list for non-team users.
22. **Moved topics into a restricted category (T071)**: The visitor embed page is cached for the existing one-minute visitor TTL. A moved topic becomes members-only within that window, so no extra invalidation is added. Revisit if the TTL changes.
23. **Partial feed index**: `embeddable_hosts(feed_url) WHERE feed_url IS NOT NULL` is added. The planned EXPLAIN check was not run (see Implementation outcomes).

## Implementation outcomes

- Not run in this environment: Ruby, Bundler, PostgreSQL, Redis, Node dependencies (`node_modules` absent). No RSpec, QUnit, lint, `db:dump_structure`, `db:check_structure_dump`, or build was executed. All code was checked by reading only.
- Not run: `EXPLAIN` for the commenter export, 30-day report, and feed scheduler (T132). SC-004 latency measurement (T133). Quickstart automated checks (T136) and manual scenarios A to J (T137).
- Not run: `bin/lint --fix` (T135). `client.en.yml` and `server.en.yml` keys are added in alphabetical positions, but i18n-tasks and the YAML parser were not run.
- Not written: system specs `spec/system/embed_reader_comments_spec.rb` (T048), `spec/system/embedding_hosts_spec.rb` (T078), `spec/system/embedding_host_moderation_spec.rb` (T108), and the acceptance test `embedding-hosts-test.js` (T079). The integration tests and request specs that exist are unverified.
- Not written: TypeScript `Fields` interfaces and type tests for the host and reader payloads (T134).
- Open verification results by reading: callers of `filter_visible_posts_without_topic_check` and `moderated_category_ids` are listed in the moderation read-access spec (item 2). The admin user export column list was used for commenter columns (item 5). `log_on_user` in `lib/current_user.rb` is used by the handoff login (item 4). Items 3, 6 and 7 rely on code paths that were read but not executed.
