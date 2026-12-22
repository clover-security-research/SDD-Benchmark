# Research for Team Accounts

## Account lifecycle

**Decision**. Implement in core with a durable conversion record and an active link to the original user and group. Reuse normal email validation and credential/session revocation primitives, with an active-conversion check at authentication boundaries independent of the beta flag. Serialize capacity checks and conversion state changes per site.

**Rationale**. The original user ID preserves content and presentation. Login and credential issuance have multiple entry points, and toggling availability must never restore login. A generated reserved-domain placeholder is unique and undeliverable. Conversion validates incoming-address collisions before mutation.

**Alternatives considered**. Copying the account breaks continuity. Clearing only the password leaves alternate sign-in and existing credentials.

## Authorization and switching

**Decision**. Resolve owners and writers from current GroupUser rows. Carry an initiating manager and selected team in server-side session/device context, with an explicit allowlist for switched functions. Use the same origin across web and DiscourseHub and couple revocation to a conversion generation and current ownership. Deactivation or ownership loss permanently invalidates old switched grants, even after role restoration.

**Rationale**. Discourse already has group administration, user auth tokens, and scoped device authorization in `app/services/user_api_key/device_auth`. The selected team's staff appearance cannot grant its privileges to the manager. Scope who can act and what they can do separately. Read inbox through the team's existing message permissions, with explicit manager authorization for that capability.

**Alternatives considered**. Existing impersonation elevates into the entire account. A normal team API key or cookie loses the original manager and exceeds the switch boundary.

## Posting and review

**Decision**. Use common delegation policy and context alongside `lib/post_creator.rb`, `lib/topic_creator.rb`, `lib/post_revisor.rb` and the reviewable pipeline. Check create permission for both identities and apply team limits. On edits require actor visibility and team editability under author rules, keeping existing lock, grace and revision behavior. Use a team-aware reviewable with original writer and publication state, combining team and ordinary site review requirements into one decision flow without weakening site moderation.

**Rationale**. Existing creators handle authorship side effects. Approval must revalidate publication eligibility and be atomic with storing the post and author mapping. A departed writer stays attributable and approval can proceed if extant destination and site review requirements are satisfied. If ordinary moderation also applies, require its authorized reviewer before publication. Keep team scope for new switched sends. Inbox replies are the explicit exception because PMs lack categories and are separately authorized.

**Alternatives considered**. Assigning authorship after creation risks wrong counts and outbound events. Independent review queues risk duplicate publication and moderation bypass.

## Visibility and integration

**Decision**. Centralize attribution permission and default to omitted fields across serializers and event payloads. Use an explicitly authorized principal for enriched integration events, with a content and roster check at dispatch. Query the team's existing notification records and filter for recipient-specific eligibility before returning counts, items or read-state writes.

**Rationale**. `CurrentUserSerializer`, `NotificationsController`, and webhook serializers are separate surfaces. Public webhook subscriptions and visibility of the profile or group alone are insufficient. Existing notification rows give one shared read state and preserve personal notification isolation. A separate email recipient selection for active teams preserves ordinary account mail behavior on reversion.

**Alternatives considered**. Copying notification rows per writer creates divergent read state. Generic actor fields or shared enriched payloads would disclose attribution through unrelated surfaces.

## Rollout and reporting

**Decision**. Add a site-wide beta-off enable setting and default cap of 10. Schedule the default change for GA and preserve administrator overrides. Disable suspends pending actions and revokes switched grants, while reversion remains available. Lowering the cap blocks subsequent conversions at capacity. Aggregate weekly post counts, per-team distinct writer counts, active review adoption, and approval latency from durable records within normal reporting authorization.

**Rationale**. Per-user rollout cannot safely control a shared conversion state. Use existing settings, history and report systems. Collect password-sharing, support and usability outcomes separately from operational reporting.

**Alternatives considered**. Permanently closing pending items on feature disable would lose submissions during temporary suspension. Per-manager latency and native client code belong outside this checkout's deliverables.
