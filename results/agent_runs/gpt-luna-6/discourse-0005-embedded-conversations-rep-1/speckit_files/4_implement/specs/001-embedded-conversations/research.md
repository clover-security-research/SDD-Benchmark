# Research: Embedded Conversations

## Existing Discourse Architecture

### Decision: Extend the core embed host and topic import pipeline

**Rationale**: `EmbedController` already serves `/embed/comments`, `/embed/status`, `/embed/count`, and `/embed/info`; it resolves registered publisher URLs and uses Guardian and `TopicView` to enforce article access. `EmbeddableHost` already stores host, path, category, and import-user configuration. `TopicEmbed` maps article URLs to topics and imports/updates article content. Keeping these as the source of truth preserves current embed compatibility and category visibility behavior.

**Alternatives considered**: A new plugin or a separate conversation/post store. Both would duplicate host matching, topic ownership, category visibility, and post/moderation semantics without helping the specified integration.

### Decision: Keep all comment mutations on native Discourse post services

**Rationale**: The feature requires normal length, rate, content, edit/delete, and moderation behavior. The plan uses native post creation/revision/deletion and Guardian checks, adapting only the identity and host scope at the embed boundary.

**Alternatives considered**: A custom comment model or accepting writes directly in an embed controller. These risk divergent validation, rate limits, moderation history, and account identity.

### Decision: Add host-specific moderation authorization and topic scopes

**Rationale**: Category group moderation exists through `CategoryModerationGroup` and Guardian, but it grants access to discussions across a category. Hosts can share a category and the spec limits team power to discussions under the host's articles. A host-scoped Guardian integration and reviewable/post query scopes preserve normal moderation actions while avoiding access to unrelated topics. Recompute access from current host team/category relationships so changes do not revoke a different host's access.

**Alternatives considered**: Assign the host group as a category moderator. Rejected because it broadens access to all category topics and depends on a separate global setting. Maintaining a second moderation history is also rejected; actions remain in normal history.

### Decision: Use an iframe token exchange rather than third-party cookies

**Rationale**: Embedded pages cannot rely on browser acceptance of third-party cookies. The publisher sends the assertion to the registered Discourse iframe through an exact-origin `postMessage`; the iframe exchanges it with Discourse over HTTPS. Discourse returns a short-lived, host-scoped bearer token. The client keeps it in memory and sends it in an Authorization header. For the full discussion, a one-time POST handoff establishes a regular Discourse session during top-level navigation. The original assertion expiry bounds the embed session, and the host key rotation does not invalidate already-issued Discourse sessions.

**Alternatives considered**: Put a signed assertion or session token in the iframe URL (leaks through history, logs, and referrers), or rely on third-party cookies/storage access (browser-dependent and inconsistent).

### Decision: Use HS256 host assertions and encrypted, one-time-display keys

**Rationale**: Each host has a generated symmetric key suitable for Node/PHP/Python examples. Assertions require `iss`, `aud`, `sub`, verified email, `iat`, and `exp`; the server pins the accepted algorithm, issuer, audience, and maximum age. Store current and previous keys encrypted at rest, reveal a generated key only in the rotation response, accept the old key for exactly one hour, and never include key material in audit history. Discourse signs runtime tokens with a server-controlled secret.

**Alternatives considered**: Host-managed public/private key/JWKS setup. It provides asymmetric signing but adds key publication/rotation machinery not required by the specification. Existing Discourse JWT usage confirms the project's Ruby JWT library is already available.

### Decision: Link stable host identity once; never silently relink on email changes

**Rationale**: A unique `(embeddable_host_id, external_id)` identity record makes one stable host subject map to one forum user. On first assertion only, verified email can locate an existing account or support account creation. A later email change does not move the link or merge identities. Account matching/creation and identity insertion must be transactional to handle concurrent first sign-ins.

**Alternatives considered**: Re-resolve the user by email on every assertion. Rejected because it could transfer or merge a stable host identity after an email change.

## Feed and Network Access

### Decision: Reuse feed polling patterns, implement the host-specific job in core

**Rationale**: `plugins/discourse-rss-polling` provides in-repository examples for scheduled checks, RSS parsing, service organization, and `FinalDestination` requests. Core feed logic will use a recurring job at the supported minimum interval and poll hosts whose last check is due. RSS/Atom entries use the RSS parser; sitemap XML uses a bounded XML parser. Initial setup reads the current feed once and does not follow feed pagination to backfill history.

**Alternatives considered**: Add a dependency/plugin-specific integration or synchronously poll during page requests. These add deployment dependency or put network latency on reader traffic.

### Decision: Treat private-network support as an exact per-host exception

**Rationale**: `TopicEmbed.find_remote` and project guidance use `FinalDestination` to prevent SSRF. For an explicitly intranet-enabled host, permit private IP resolution only for the host's configured feed origin and matching article origins; validate every redirect hop, scheme, and host association, and reject entries outside the registered host. Never apply the exception to arbitrary feed links or unrelated hosts.

**Alternatives considered**: Disable `FinalDestination` checks for intranet hosts or trust the RSS entry URL. Both would expose internal services to arbitrary URLs, redirects, or DNS changes.

### Decision: Bound parser and import work per check

**Rationale**: Reject response bodies above 5 MB before parsing and process at most 100 new entries per host check. Persist only the most recent result and a sanitized excerpt no longer than 2,000 characters. Use `TopicEmbed` create/update behavior for imported article conversations, and do not backfill through older feed pages.

**Alternatives considered**: Unbounded parsing or persistent full response bodies. These create avoidable memory, job-duration, and sensitive-content retention risks.

## Management, Settings, and Reporting

### Decision: Extend the existing embedding admin surface and add a host-team surface

**Rationale**: Current host CRUD and the embedding settings live in the admin embedding routes/controllers/templates. Extend the current host editor for team assignment and add a host-team route/list for assigned hosts and activities. Administrators alone create hosts and assign groups; host team settings and moderation use explicit host policy. Group owners continue to change membership through existing group controls.

**Alternatives considered**: Expose host setup via the global site settings page or duplicate group membership management. Neither fits per-host records or normal group ownership behavior. Put host setup and Node/PHP/Python signing examples in the existing `docs/developer-guides/docs/06-general-guides/` tree and link them from host configuration.

### Decision: Add four core settings with safe defaults and server-side validation

**Rationale**: FR-025 specifies feature enablement (off), max assertion age (24 hours, max 168), polling interval (15 minutes, min 5), and minimum trust level (0). Put them in `config/site_settings.yml`, group them under the feature area, describe them for admins in `config/locales/server.en.yml`, and validate any dependent behavior server-side. Defaults preserve existing behavior.

**Alternatives considered**: Store these global controls on every host. Rejected because they are administrator-wide controls in the spec; host-specific commenting, team, feed, key, and sign-in destination remain on `EmbeddableHost`.

### Decision: Reuse normal history and keep exports explicitly public

**Rationale**: Existing host changes use `UserHistory` and `StaffActionLogger`; extend that action history for team/settings/key changes and report downloads without storing secrets. Build commenter CSV from a deliberate allowlist of public profile fields, comment count, and last-comment time. Query host topics only, and never serialize email or IP.

**Alternatives considered**: Reuse the admin user export (which may include private fields) or add a parallel audit store. Both conflict with existing audit patterns or the explicit privacy requirement.

### Decision: Aggregate reader activity over a rolling 30-day window

**Rationale**: The specification requires a signed-in reader count and the share who opened the full discussion but does not define a period. Use the same rolling 30-day window as active commenters. Count distinct forum users with a signed-in embed view and distinct users in that set with a full-discussion open; retain only the host/topic/user/event/time needed for this calculation and apply the same host visibility rules.

**Alternatives considered**: Count every page view (inflates readers) or retain IP/device identifiers (unnecessary and conflicts with privacy intent).

## Open Questions Resolved for Planning

- **Old-key overlap**: Accept assertions signed by the prior key for one hour after rotation; already-issued Discourse runtime tokens remain valid until their signed assertion expiry. This matches the specification's selected behavior.
- **Moderation attribution notices**: Continue using the generic “the moderators” label from the spec assumption; host teams do not alter public moderation identity.
- **First feed setup**: Import only entries currently present in the feed, bounded by the per-check entry limit; do not paginate older history.
- **WordPress integration**: The checkout contains no WordPress plugin implementation. Core defines the assertion/runtime contract and the plan records a coordinated WordPress plugin release as an external integration dependency; the absent plugin code is not copied into this repository.
- **Constitution gates**: `.specify/memory/constitution.md` is still the unfilled template. The plan therefore applies concrete repository `AGENTS.md` rules and does not invent constitutional principles.
