# Research: Embedded Conversations

## Existing embed and article mapping

**Decision**: Extend core `EmbeddableHost` and `EmbedController` flows; keep URL-to-discussion identity in `TopicEmbed` and its aliases. Use the existing category visibility check on every embedded read. Use `PostCreator` for new replies and the established post revision path for changed article openings.

**Rationale**: `app/controllers/embed_controller.rb` already serves comments, status, count, and info. Its comments action uses `TopicView` and `guardian.can_see?`. `app/models/embeddable_host.rb` owns host validation and frame ancestor caching. `app/models/topic_embed.rb` normalizes article URLs, creates/revises topics, and maps URLs to stable topic IDs. `lib/post_creator.rb` and post revision preserve Discourse validation, notifications, moderation, and hooks.

**Alternatives considered**: A separate embedded-conversation subsystem with a second topic/post store would duplicate existing identity and permission logic. A new import path bypassing `TopicEmbed` would risk duplicate discussions and inconsistent article updates.

## Host reader identity and authentication

**Decision**: Add a host-namespaced reader mapping keyed uniquely by `(host_id, external_reader_id)` and a host credential verification/exchange service. Generate an asymmetric signing keypair per host, reveal the private key once for the host backend, and retain only the public verification key in Discourse. Match existing accounts only with verified email, and serialize first-use linking/creation with a distributed lock. Issue a Discourse-signed, expiring embed session token that is independent of the rotating host key. Pass host assertions to the iframe through a parent-to-iframe message checked against the configured host origin; use a bearer header for embed requests.

**Rationale**: `app/models/discourse_connect.rb` has useful verified-email and external identity precedent, including serialized account creation, but ordinary Discourse Connect is a browser-session SSO flow and does not define a host-specific, third-party-cookie-independent embedded session. `SingleSignOnRecord` has global external ID semantics and cannot safely represent the same external reader ID across multiple hosts. Bearer session requests avoid dependency on third-party cookies. The separate Discourse signature lets an already established session survive host-key rotation until its own expiry.

**Alternatives considered**: Reuse of `SingleSignOnRecord` was rejected because host namespace and uniqueness semantics differ. A regular Discourse cookie was rejected because it may be blocked in an embedded context and the requirements explicitly exclude third-party-cookie dependence. A shared HMAC key was rejected because verification requires Discourse to retain the reusable secret; asymmetric verification keeps the host private key out of Discourse. Putting the private key or assertions in browser storage/URLs was rejected because it exposes reusable credentials through client storage, logs, and referrers.

## Host account linking and privacy

**Decision**: Persist the stable host reader ID and linked user ID, but do not copy the host email into the host-reader record. Use the verified email only during first-use account matching/creation; never expose email or IP through host-team serializers, reports, or exports. Process optional names/avatar through existing user profile mechanisms.

**Rationale**: The spec requires verified email for linking and creation while explicitly prohibiting its disclosure to the host team. Existing Discourse user records remain the source of account email. A minimal host mapping reduces duplicate sensitive data.

**Alternatives considered**: Storing email in a host mapping would ease support and re-linking but creates redundant PII that the product does not need for reports. Inferring the host identity from email alone would fail the stable host-reader identity and safe repeat-linking requirements.

## Host team authorization and moderation

**Decision**: Add a host-specific management policy and topic-scoped moderation integration. A group assigned to a host can manage that host and moderate only its associated article topics in the host's current destination category. Keep administrators able to create hosts/assign teams, and use existing moderation actions, reviewables, and history once scoped authorization succeeds.

**Rationale**: Existing category moderation is group-to-category wide (`app/models/category_moderation_group.rb`, `lib/guardian/`). Article conversations can share a category with unrelated topics, so granting category moderator status would exceed FR-017/018. Checking both the topic's host mapping and the host's current category ensures a team/category change drops former derived authority while a group still assigned to another host retains authority over that other host's matching topics. Current host CRUD (`app/controllers/admin/embeddable_hosts_controller.rb`) is admin-constrained and needs team-aware access for routine configuration. Existing post/topic moderation actions and reviewable flow should retain their established side effects and history.

**Alternatives considered**: Adding each host group as a category moderator was rejected because it would expose unrelated topics in that category. Making team members moderators or staff was rejected because it grants broad site-wide authority. A parallel moderation action implementation was rejected because it could diverge from normal flag handling and logs.

## Feed polling and import

**Decision**: Add a core scheduled poller and host-aware import service. Support RSS, Atom, and eligible last-modified sitemaps; cap responses at 5 MB and new entries at 100 per check; store the latest bounded diagnostic snapshot. Resolve each accepted article through `TopicEmbed` identity and use its create/update conventions.

**Rationale**: Discourse already has background jobs and safe feed fetching patterns. `plugins/discourse-rss-polling/app/services/discourse_rss_polling/rss_feed/action/fetch_feed.rb` uses `FinalDestination` and bounded network requests; its importer and `TopicEmbed` provide URL-to-topic precedent. The plugin is not the right owner for core host teams, admin settings, sitemap support, and host-specific diagnostics. `app/models/topic_embed.rb` already preserves the same discussion on article revisions.

**Alternatives considered**: Requiring an external polling plugin would make core host configuration depend on a separately installed component and would not cover sitemap feeds. Importing every article as a new topic was rejected because updates must preserve discussion association. Storing an unbounded feed-check history was rejected because the requirements expose only latest status and do not specify historical diagnostics.

## Private-network feed and article retrieval

**Decision**: Keep ordinary hosts on `FinalDestination`'s normal destination validation. Permit private-network retrieval only when the specific host is marked intranet, and constrain it to the host's configured feed plus validated eligible article/asset links. Validate every URL and redirect hop, retain strict time/size caps, and isolate the exception behind a focused service and security review.

**Rationale**: Existing `TopicEmbed.find_remote` uses `FinalDestination.new(... validate_uri: true ...)` and `FinalDestination::HTTP`. Repository security guidance requires URL validation for each redirect hop. FR-021 requires explicit private-network support for selected intranet hosts but does not require a general network safety bypass.

**Alternatives considered**: Disabling destination validation globally or for all feed hosts was rejected because it permits unrelated SSRF. Rejecting all private destinations would make the explicit intranet use case impossible.

## Admin settings, frontend, and external integration

**Decision**: Add the global enable switch, maximum credential lifetime, feed polling interval, and minimum trust level as site settings in `config/site_settings.yml`. Extend the existing embedding admin area and use existing Discourse admin UI/UI-kit patterns. Publish a core credential/session contract usable by an external WordPress plugin; do not plan edits to a plugin absent from this checkout.

**Rationale**: Existing embedding settings and host management are already core features (`config/site_settings.yml`, `frontend/discourse/admin/`, `app/controllers/admin/embeddable_hosts_controller.rb`). The feature requirements call for administrator-configured global limits and team-operated host settings. The spec identifies WordPress integration as an existing plugin responsibility, but `plugins/discourse-wordpress` is not present in this repository checkout.

**Alternatives considered**: Hard-coded global limits were rejected because administrators need to configure them. A separate feature plugin was rejected because comments, Guardian, host configuration, action history, and site settings are core concerns. Implementing WordPress support in another unavailable repository is outside this checkout; a stable documented interface is the integration boundary here.

## Reporting and export

**Decision**: Derive comments-by-article, 30-day active commenters, host sign-ins, and continuation rates from existing topics/posts and host-reader mappings. Add host-scoped query services and stream CSV exports with only the allowed public profile and activity fields. Log every export through existing entity-export/action-history patterns.

**Rationale**: The requested measures can be derived from the host-topic association and post activity; no separate event warehouse exists in this feature scope. Existing report/action-history conventions can provide familiar admin behavior. Excluding email and IP at query/serialization time reduces accidental leakage.

**Alternatives considered**: A new denormalized analytics store was rejected for the initial feature because no retention, freshness, or backfill requirements are specified. Exporting user account fields wholesale was rejected because it risks including email/IP beyond the allowed public fields.

## Constitution and unresolved choices

The repository constitution at `.specify/memory/constitution.md` is the untouched Spec Kit template, so there are no project principles to interpret. The feature specification leaves implementation-level choices such as the embed-session transport and feed state persistence open; this plan resolves them using current Discourse patterns. The external WordPress plugin contract must be consumed by that separately maintained integration and cannot be verified from this checkout.
