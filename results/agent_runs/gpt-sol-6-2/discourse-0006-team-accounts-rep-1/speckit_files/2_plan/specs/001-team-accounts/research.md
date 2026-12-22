# Research — Team Accounts

## Identity and lifecycle

- **Decision** — Implement in core. Keep the original User as the public author and use a separate team configuration linked to one Group. Serialize conversion and cap checks at site scope, and perform configuration, optional group creation, credential invalidation and audit writes in a transaction. Put direct-login denial at shared session issuance and at flows that can restore or bind credentials. Recheck at session resolution to close races with requests already in flight.
- **Rationale** — Existing topic, profile, staff and notification behavior is keyed by User ID. Group membership and ownership already support manual, self-service and automatic enrollment. A site-level lock plus unique database constraints handles simultaneous conversions.
- **Alternatives considered** — Group authorship would change existing author relationships. A flag alone would leave alternate credential issuance and session paths exposed.

## Authorization and publishing

- **Decision** — Keep an explicit personal operator and team author in the publishing context. Compose the operator's current delegation and visibility with the author Guardian's create or edit checks. Use the ordinary creation and editing pipelines under the team author after those checks. Evaluate writer review alongside existing moderation, recording the original writer and making the terminal decision and publication atomic.
- **Rationale** — A personal Guardian alone cannot implement authorized team replies to closed topics. A team Guardian alone could disclose content and inherit privileges. The ordinary posting pipeline owns limits, revisions, counters and publication side effects.
- **Alternatives considered** — Switching sessions for routine posting widens access to inbox and preferences. A second publishing pipeline would duplicate moderation and post side effects.

## Switched sessions and delivery

- **Decision** — Bind switched access to the initiating manager and a revocable personal session using the existing auth token lifecycle. Resolve the actor and current ownership on each authenticated request and push delivery. Restrict switched routes to the team functions in scope and require equivalent personal permissions for any privileged action. Use the existing mobile registration and notification envelope where the client supports it, and validate the full flow in DiscourseHub.
- **Rationale** — The switched context needs ordinary expiry, remember-me and session history, plus an explicit boundary around the team identity. A durable relationship to the personal session also supports safe switch-back.
- **Alternatives considered** — Reusable team credentials and unrestricted impersonation sessions do not express the necessary scope or revocation.

## Shared state and integration

- **Decision** — Keep one team-owned notification and filter by current content and role at query, count, mutation and delivery time. Keep standard event payloads free of operator identity and add it only to explicitly entitled deliveries after checking a current principal. Use existing REST authentication, staff/group logs and report infrastructure.
- **Rationale** — Copying notification rows makes cross-delegate read state and revocation harder. Shared visibility checks prevent leaks through badge counts and direct lookup. Public authorship already fits the ordinary post representation.
- **Alternatives considered** — Per-delegate notification fanout and unconditional serializer or webhook attributes risk stale state or disclosure.

## Rollout and measurements

- **Decision** — Use admin-editable site settings for enablement and cap. Ship the beta default off and opt the four named sites in operationally. Change the shipped default at GA while preserving explicit site choices. Report weekly posts by publication time, bucket teams by distinct attributed writers in the reporting window, use active configurations as the denominator for review adoption, and measure median elapsed submission-to-approval time for published approvals.
- **Rationale** — Release-controlled defaults support the two dates and ordinary admin overrides without a runtime calendar or hostname checks. Historical attribution and completed submissions preserve the reporting inputs after reversion.
- **Alternatives considered** — A timed server-side toggle risks overriding site preferences. General post, review and login counts cannot distinguish delegated actions.

## Repository integration details

- Use `User#with_credential_lock`, `User#revoke_credentials!` and `Auth::DefaultCurrentUserProvider` as lifecycle anchors. Expire EmailTokens and separately audit all personal API, passkey, recovery and external account credential paths. Exclude built-in automatic groups without a normal membership roster and protect the last directly sign-in-capable admin. Ordinary groups with domain/provider auto-enrollment remain eligible.
- Extend the existing browser session with a separate server-side switch binding and keep its cookie principal personal. Use the existing DiscourseHub webview for the switch UI and register eligible manager devices through existing user API keys and `HubPushNotificationPusher`. Include the initiating manager in team session history. A revoked binding cannot target a Hub notification.
- Use a dedicated Reviewable subtype and policy. `ReviewableQueuedPost` can skip Guardian and validations during publication, so its base approval path is unsuitable without the specific team checks. Carry attribution through ordinary moderation too. Run live authorization before `NewPostManager` returns any memoized API response, and bind memoization to actor and team.
- Route new inbound team-address PMs to the preserved team User with a team inbox marker. `Email::Receiver` ordinarily grants the group access via PM recipients. Preserve established team-user PMs and existing unrelated group PMs. A delegate explicitly included as a personal PM participant retains their ordinary personal access. Pick the first valid configured group incoming mailbox for outgoing team notification mail when aliases exist.
- Use `WebHook.enqueue_post_hooks`, `EmitWebHookEvent` and `RedeliverWebHookEvents` as touchpoints. Persist the public payload and internal event-time attribution references. Enrich only at authorized delivery time, including redelivery. Keep attribution out of generic reviewable events and delivery histories for unentitled subscribers.
