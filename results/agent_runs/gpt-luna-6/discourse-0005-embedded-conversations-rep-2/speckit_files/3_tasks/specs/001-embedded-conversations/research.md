# Research: Embedded Conversations

## Decisions

### Extend the existing embed host and topic import models

- **Decision**: Extend `EmbeddableHost` with team ownership, host-managed options, encrypted key material and feed configuration. Add explicit host ownership to each imported `TopicEmbed` so comments, reports and moderation can resolve the host without inferring it repeatedly from a URL. Keep ordinary posts and topics as the comment/discussion records.
- **Rationale**: `app/models/embeddable_host.rb` already normalizes allowed host URLs and owns a category. `app/models/topic_embed.rb` already creates and updates imported article topics, and `TopicEmbed.import` resolves host configuration from the article URL. An explicit association gives authorization a stable topic-level scope, including when different hosts share a category.
- **Alternatives considered**: Replacing `TopicEmbed` with a new article-discussion model would duplicate existing import and canonical URL behavior. Inferring host ownership on every request from the topic URL does not establish a durable moderation boundary.

### Use a per-host signed reader credential and a separate scoped embed token

- **Decision**: Have the host server sign a short-lived HS256 credential with its generated per-host secret. Require audience/forum origin, host identifier, stable host reader identifier, verified email, name, issue/expiry times and a unique token identifier. Exchange it in the embed for an opaque or signed bearer credential limited to the host's comment/read endpoints and expiry. Keep the embed credential in memory and send it in an `Authorization` header; do not depend on third-party iframe cookies. Use an atomic identity-link/create service keyed by `(host, external_reader_id)` and serialize first-link creation.
- **Rationale**: The repository already includes the `jwt` gem. The existing `DiscourseConnect` flow (`app/models/discourse_connect.rb`, `lib/discourse_connect_base.rb`, `app/models/single_sign_on_record.rb`) demonstrates signed external identity and email matching, but its site-wide configuration and account synchronization behavior are broader than this per-host feature. The embed's full-app authentication currently depends on browser cookie/storage access (`frontend/discourse/app/services/embed-auth-flow.js` and `app/instance-initializers/embed-storage-access.js`). A scoped bearer path supports cross-site iframe requests without granting a general forum session.
- **Alternatives considered**: Reusing DiscourseConnect directly would couple host setup to site-wide SSO settings and synchronization semantics. Relying on iframe cookies or Storage Access API does not meet the no-third-party-cookie requirement. Passing the host secret to browser code would expose it to every reader.

### Use a one-time top-level login handoff for the full discussion

- **Decision**: When an authenticated reader chooses “Open full discussion”, mint a one-time, short-lived handoff ticket bound to the same forum user and topic. Redeem it through a top-level POST to establish the normal Discourse session, then redirect only to the associated topic.
- **Rationale**: A standard session cookie works in a top-level forum context even where third-party iframe cookies are blocked. A one-time POST avoids carrying a reusable login credential in a URL and reuses normal forum authorization after handoff.
- **Alternatives considered**: Sending the reader directly to the topic loses identity continuity when the browser has no forum session. A reusable query-string token is replayable and may be copied into request logs or referrers.

### Keep host read and moderation access topic-scoped

- **Decision**: Apply normal `guardian.can_see?` checks to embed content and add host-specific topic checks for host-team review/moderation. Filter both review queue retrieval and action authorization by the host attached to the topic. Keep staff authorization paths unchanged.
- **Rationale**: The embed controller currently builds a `TopicView` under the current Guardian (`app/controllers/embed_controller.rb`). Existing group moderation is category-scoped: `Guardian#is_category_group_moderator?`, `TopicGuardian`, `PostGuardian#reviewable_post_scope`, and `Reviewable.viewable_by` use category moderation groups. A host group assigned as category moderator would see unrelated conversations in a shared category.
- **Alternatives considered**: Category-moderator assignment is simpler but violates the host boundary in FR-014. Hiding unrelated items in the UI alone would leave reviewable and moderation endpoints exposed.

### Reuse topic/post creation and existing moderation history

- **Decision**: Create and edit comments through normal post services and Guardian checks, with an explicit embed authorization layer that only relaxes topic-creation permission for replies on host discussions. Route moderation actions through existing topic/post/reviewable actions after host-scope authorization. Use `StaffActionLogger`/`UserHistory` for host setting and report events and normal moderation history for moderation actions.
- **Rationale**: `PostCreator` and post revision services implement the canonical validations and anti-abuse rules. Existing host CRUD already uses `StaffActionLogger#log_embeddable_host` in `app/controllers/admin/embeddable_hosts_controller.rb` and `app/services/staff_action_logger.rb`.
- **Alternatives considered**: Direct post writes would bypass trust, rate, spam and edit/deletion eligibility. A parallel moderation engine would duplicate established history and action behavior.

### Reuse feed polling and topic import patterns with stricter bounded fetches

- **Decision**: Add a host-feed polling job/service using the scheduling, locking and parsing patterns in `plugins/discourse-rss-polling/`. Validate each article URL against its host before calling `TopicEmbed.import`. Enforce a streaming 5 MB response limit, 100 new-entry limit, a bounded diagnostic excerpt, and host-level check results. Handle sitemaps as a separate parser mode. Keep normal private-network blocks; implement intranet fetching only through a narrowly scoped `FinalDestination` connection policy that still validates and pins each destination IP.
- **Rationale**: The RSS plugin has reusable `PollFeed`, `FetchFeed`, `AnalyzeItem` and poll-attempt patterns, while `TopicEmbed.import` already creates or updates imported discussions. `lib/final_destination.rb`, `lib/final_destination/http.rb` and `lib/final_destination/ssrf_detector.rb` provide URL, redirect and connection-time SSRF protections. The existing RSS fetcher does not enforce this spec's streaming byte cap, so it cannot be reused unchanged.
- **Alternatives considered**: Calling `TopicEmbed.find_remote` directly would not provide feed entry limits or host-team status. Disabling `FinalDestination` validation or allowing internal hosts globally would make intranet access unsafe for unrelated requests. Reusing the RSS polling plugin as a hard dependency would make core embedded discussions depend on an optional plugin.

### Separate team self-service from administrator host administration

- **Decision**: Keep host creation, deletion and team assignment on admin-only routes. Add non-admin host-management routes/services that authorize members of the assigned host group for key rotation, comment/sign-in/feed/category options, feed status, reports and host-scoped moderation.
- **Rationale**: Current host management is `Admin::EmbeddableHostsController` under `Admin::AdminController` and admin-constrained routes. Group membership and ownership already have normal management flows. Adding authorization to a distinct self-service controller avoids weakening the existing admin boundary.
- **Alternatives considered**: Removing the admin constraint from existing host CRUD would expose create/delete/team assignment to team members, contrary to FR-011. Making host configuration a plugin admin page would not fit the core host model or satisfy team self-service.

### Aggregate engagement without exporting contact or network identifiers

- **Decision**: Record host/topic/day engagement aggregates for signed-in embed readers and “open full discussion” continuations, with daily de-duplication by host-reader identity. Derive comment totals and active commenters from host-associated topics and ordinary posts. Export only the stable host reader identifier and public profile fields; exclude email and IP.
- **Rationale**: The report needs participation counts and a host-side reconciliation identifier, while the spec explicitly rules out email and IP disclosure. Aggregates avoid retaining a request-level page-view trail for the primary metrics.
- **Alternatives considered**: Raw view events would collect more behavioral data than necessary. User-history or page-view tables do not provide the requested host-scoped signed-in and continuation measures by themselves.

## Repository Findings

- `app/controllers/embed_controller.rb` and `app/views/embed/comments.html.erb` implement the current read-only embed. The controller currently skips XHR, preload and CSRF checks; authenticated write APIs must not inherit that skip implicitly.
- `config/routes.rb` exposes `/embed/comments`, `/embed/status`, `/embed/count` and `/embed/info`. Existing comments are rendered from `TopicView`, which applies the current user's visibility.
- `plugins/discourse-rss-polling/app/jobs/jobs/discourse_rss_polling/poll_feed.rb` and `plugins/discourse-rss-polling/app/services/discourse_rss_polling/rss_feed/action/fetch_feed.rb` are polling patterns. `FinalDestination::HTTP` and `FinalDestination::SSRFDetector` are the relevant fetch security boundary.
- `app/models/embeddable_host.rb`, `app/controllers/admin/embeddable_hosts_controller.rb`, `app/serializers/embeddable_host_serializer.rb` and `StaffActionLogger#log_embeddable_host` are existing host configuration and audit extension points.
- `lib/guardian/topic_guardian.rb`, `lib/guardian/post_guardian.rb` and `app/models/reviewable.rb` are the topic/action and review queue authorization points that need host-specific scoping.
- Existing host URLs can be shared by topics in one category. Therefore the team must be associated with the `TopicEmbed`/topic boundary rather than elevated to a category moderator.

## Resolved Questions and Assumptions

- The site-level feature setting defaults off; host-level commenting also defaults off for existing hosts.
- A reader credential uses a host-specific signing secret and is accepted only for the configured audience, host, issued-at window and configured maximum age. Current and prior secrets are accepted during the one-hour rotation overlap. Already exchanged embed credentials remain valid only to their original expiry.
- Email matching is permitted only for a host-asserted verified email. Host reader IDs are unique within a host and can map to an existing forum account; no email or IP is added to the report schema.
- Team category selection is validated with the group's ability to create topics in that category. Commenting replies do not grant topic creation or other category posting abilities.
- `FinalDestination.with_url_policy` alone is not an intranet allow-list: it rejects URIs but does not override connection-time private-IP checks. Intranet support requires a narrow extension to the vetted connection policy, not `validate_uri: false`.
- The existing `/t/:topic_id/wordpress` endpoint is a WordPress-facing topic data integration, not a server-side host identity signer. The integration examples should extend the supported WordPress setup path with server-side credential issuance rather than placing the host secret in client JavaScript.
