# Research — Team Accounts

The Spec Kit constitution contains only template placeholders. The planning gates use the repository's AGENTS.md and the feature specification.

## Account and roster

- **Decision** — Implement in core using a dedicated team record referencing the existing User and Group. Use GroupUser membership and ownership at request time. Default the site setting off for beta, with a cap of 10. Switch the default at general availability.
- **Rationale** — Conversion must preserve User identity and history, while core authentication, posting and session behavior must recognize the account. Existing group workflows cover automatic joins and roster administration.
- **Alternatives considered** — A new User would split history. Group-only authorship would require a new public identity type. Per-writer grants would duplicate the group roster.

## Authentication and switching

- **Decision** — Keep the authenticated personal principal and bind a switched team context to its session or scoped device credential. Apply team identity to explicitly supported account operations and personal authority to staff operations. Revalidate the binding on every request. Reject direct login centrally and at credential issuance boundaries.
- **Rationale** — Core request handling distinguishes browser sessions, API keys and device keys. Replacing the principal with a retained moderator account would give unrelated requests the wrong authority.
- **Alternatives considered** — Reuse staff impersonation or mint a normal team login token. Both put team privileges or return identity at the wrong trust boundary.

## Posting and review

- **Decision** — Resolve the personal actor and optional team server-side. Reuse `lib/new_post_manager.rb`, `lib/post_creator.rb`, `lib/post_revisor.rb` and the post Guardian policies. Add team-scoped review through the existing reviewable lifecycle, with separate team and submitter IDs. Store restricted attribution separately from public authorship.
- **Rationale** — The existing pipeline owns rate limits, counters, revision rules and delivery callbacks. A team-scoped review policy is needed for non-staff managers and to avoid visibility through unrelated review queues.
- **Alternatives considered** — Reassign authorship after creation, create unpublished Posts for queue items or use broad category moderation. These alter side effects or queue access.

## Notifications and external delivery

- **Decision** — Use persisted team Notification rows as the shared read state. Filter per personal viewer before counting, serializing or updating. Deliver team email only to the current configured group incoming address. Use a recipient-specific check for integration attribution and omit it when a recipient has no verifiable viewer context.
- **Rationale** — Existing notification storage and UI can be reused while preserving personal unread state and content permissions. A site-level webhook subscription alone cannot establish a viewer's right to see actors.
- **Alternatives considered** — Copy notifications per member, expose the team's full inbox to writers or attach attribution to the default webhook payload.

## Browser, mobile and reporting

- **Decision** — Use Ember/Glimmer UI kit and FormKit, existing JSON routes and DiscourseHub device authorization. Treat the matching DiscourseHub release as a rollout dependency. Calculate activity aggregates from attributed team posts, active team settings and review timestamps.
- **Rationale** — This checkout owns the server and web contract. It can verify compatibility with the app through device fixtures and a device smoke test when a compatible app build is available. Existing audits and reporting avoid collecting a parallel stream of actor details.
- **Alternatives considered** — A browser-only session switch, a mobile-only authentication system or telemetry containing post text and individual writer identities.

## Repository integration findings

- **Decision** — Use `User#with_credential_lock`, family-session and connected-app revocation, and `lib/auth/default_current_user_provider.rb`. Invalidate outstanding challenges across both conversion and reversion. Choose the first normalized group incoming alias. Validate normal email uniqueness and reject conversion if that address cannot be assigned safely. Use a unique reserved no-reply placeholder when no incoming address exists.
- **Rationale** — Family-session revocation alone retains authorized apps. Group incoming addresses support pipe-separated aliases, and using a group address as a user email must preserve group incoming routing.
- **Alternatives considered** — Rely on password removal alone or assign all aliases to the User.

- **Decision** — Scope list, count, direct fetch, claims, action and live updates consistently with `Reviewable.list_for`. Treat the queued-post approval bypasses as unsuitable for team approval. Keep public raw retrieval compatible and add an explicit edit-text operation. Redact every revision author slot for unauthorized viewers.
- **Rationale** — Existing review and serialization paths have multiple visibility entry points. The default post webhook is system-scoped in `config/initializers/012-web_hook_events.rb`.
- **Alternatives considered** — Filter the review UI or a single attribution serializer field alone.

- **Decision** — Integrate with `NotificationsController`, `Notification::Feed`, `NotificationEmailer` and `HubPushNotificationPusher`. Recheck email destination and push eligibility at delivery. Send viewer-safe invalidations that trigger refetch after access changes.
- **Rationale** — Delayed jobs can outlive roster changes, and Hub push registrations belong to personal device credentials.
- **Alternatives considered** — Snapshot eligible viewers or publish a team-wide unread count over MessageBus.
