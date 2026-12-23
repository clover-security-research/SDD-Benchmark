# Research: API Tokens and Connected Apps

## Existing repository patterns

- `UserProfile.api_key` is a distinct per-user credential in `zerver/models/users.py`. `get_user_profile_by_api_key` performs cached lookup; `do_regenerate_api_key` in `zerver/actions/user_settings.py` rotates the legacy key, invalidates its lookup cache, and writes the legacy-key audit event. Keep this field and behavior unchanged.
- `validate_api_key` and `access_user_by_api_key` in `zerver/decorator.py` are shared by REST/basic authentication, uploads, and webhook wrappers. The resolved `UserProfile` becomes the API actor. Token-specific identity and restrictions therefore need separate request context so ordinary requests keep acting as the same user while gaining token restrictions.
- Channel access is not enforced in one place: message views, stream helpers, history/search, uploads, event registration, and Tornado event delivery have separate code paths. An auth-only check cannot enforce the channel limit. Both request-time resource checks and event filtering need token context.
- The directory guide (`docs/subsystems/directory-structure.md`) assigns persistent models to `zerver/models/`, user-facing writes and event publication to `zerver/actions/`, HTTP handlers to `zerver/views/`, and Django tests to `zerver/tests/`.
- The account API-key experience is in `web/src/settings_account.ts` and `web/templates/settings/account_settings.hbs`; organization settings use `web/src/settings_org.ts`, `web/src/admin.ts`, and settings section dispatch. Keep legacy key controls independent from new token controls.
- Zulip's public contract is `zerver/openapi/zulip.yaml`; `docs/processes/api-design.md` requires compatibility review and approval for API changes. Implementation must update OpenAPI and the API changelog as well as tests.
- `RealmAuditLog` records organization lifecycle changes but does not provide the sampled endpoint/IP data and retention rules required by FR-022/024. `send_future_email`, scheduled email models, and scheduled-delivery commands are useful patterns, but do not implement the signed callback delivery and exact retry policy required for rotation.

## Decisions

### 1. Keep scoped tokens separate from the legacy API key

**Decision**: Add a token model and resolve its credential through the common API-key authentication path. Preserve `UserProfile.api_key` and its fetch/regeneration behavior. Set token-auth metadata on the request separately from `request.user`.

**Rationale**: Legacy keys are full-access and used by existing REST clients and incoming webhook integrations. Reusing or replacing the field would couple migration, rotation, and compatibility behavior. A separate token record allows independent limits, scopes, expiry, revocation, and activity.

**Alternatives considered**: Add scope fields to `UserProfile.api_key`; rejected because a user has only one legacy key and integrations currently expect it to remain full access. Use a new authentication scheme; rejected because the specification explicitly requires existing API-key methods to accept the new credentials.

### 2. Use digest lookup and short-lived encrypted delivery envelopes

**Decision**: Generate high-entropy opaque secrets, index a one-way digest for authentication, and never persist active secret plaintext. During a delayed one-time claim or rotation callback, retain the not-yet-delivered replacement only as an authenticated encrypted envelope with an expiry. Destroy the envelope after successful delivery or expiry. Retain both credential digests during the 24-hour rotation overlap.

**Rationale**: Token details must not reveal a secret after issuance, while app claim and automatic delivery need a secret after approval/rotation has been prepared. A digest is sufficient for authentication; encryption is needed only for the bounded period before the one-time delivery.

**Alternatives considered**: Store plaintext until claim; rejected because a database read would disclose active credentials. Store only a digest before app claim; rejected because the original secret cannot be reconstructed for the required app delivery. Generate the secret at claim; rejected because that would make the app's approved credential differ from the credential created and recorded during approval, complicating the approval transaction and owner receipt.

### 3. Carry token restrictions through every access path

**Decision**: Use a fail-closed token-scope-to-operation map and request-scoped token context. Apply scope checks to API operations and channel ceilings in resource helpers; separately enforce the same ceilings when registering/filtering real-time events and checking uploaded-file ownership. Intersect all grants with current user, channel, and organization permissions.

**Rationale**: Authentication wrappers share identity resolution, but Zulip's resource authorization and event delivery are distributed. Token restrictions must be honored regardless of which API or delivery path is used, including incoming webhook APIs and the `register`/event flow.

**Alternatives considered**: Restrict only token creation/UI or add checks only in the authentication decorator; rejected because neither blocks downstream API actions or filters real-time delivery. Cache effective permissions on the token; rejected because removed memberships, permission changes, revocation, and expiry must apply immediately.

### 4. Model token activity separately from general audit logs

**Decision**: Add token activity records for lifecycle actions and sampled use, with actor, timestamp, IP, normalized endpoint, and non-secret metadata. Use a uniqueness key for the token/endpoint/hour sample. Apply the feature's 90-day use retention, 30-day retention after ordinary revocation, and immediate disconnect cleanup.

**Rationale**: Existing realm audit records are organization-centric and lack the required sampled-usage fields and distinct retention policy. Lifecycle actions still use existing audit/event conventions where they complement the detailed token record.

**Alternatives considered**: Put all activity in `RealmAuditLog`; rejected because retention, token-specific ownership, and per-endpoint sampling would require unrelated changes to the shared audit model and its consumers.

### 5. Use explicit state transitions for app authorization and claiming

**Decision**: Persist connection requests with an opaque public identifier, a separately generated app-held secret (store its digest), current requested scope/channel/expiry data, a 24-hour unresolved deadline, and a state. Guard mutation, approval, credential creation, and one-time claim with database transactions and row locks/conditional updates. A request to add access references the existing connection and mutates its token grants only after approval, keeping its secret unchanged.

**Rationale**: The specification requires mutable pending requests, approval routing, polling, single claim, and in-place access additions. Explicit state and atomic transitions prevent polling races from issuing credentials twice or using stale approval data.

**Alternatives considered**: Keep request state in client-held tokens or session data; rejected because apps poll independently of browser sessions and state must survive worker/process restarts. Issue a new token when access is added; rejected because FR-016 requires the existing credential to remain valid.

### 6. Reuse worker and settings patterns, with dedicated callback security

**Decision**: Persist rotation/retry/reminder deadlines and process them through existing worker/management-command conventions. Keep callback delivery in a dedicated bounded worker flow with HTTPS and destination checks, request signing using a separate per-token HMAC key that is disclosed once during delivery setup and stored encrypted, time/size limits, and an explicit maximum of five attempts over two hours. Add an off-by-default server setting for the beta feature.

**Rationale**: Durable scheduled work and current account/organization settings fit Zulip's existing architecture. The existing email worker does not provide signed arbitrary-URL delivery or the exact retry contract, so callback handling needs its own state and security checks.

**Alternatives considered**: Perform rotation in the API request path; rejected because it would tie user-visible requests to remote callback availability. Reuse generic email retries for callbacks; rejected because their delivery semantics and retry policy differ.

### 7. Interpret beta approver policy as a role threshold

**Decision**: Use the existing organization role/system-group policy semantics for who may create tokens and who may approve app connections. Default approval to administrators and allow the organization to choose an eligible role cutoff. Do not add an arbitrary new user-group permission framework in this feature.

**Rationale**: FR-001 configures roles, Zulip has established role cutoff conventions, and this keeps beta policy explainable and consistent. The feature's phrase “approver group” is interpreted as the set selected by the configured role policy.

**Alternatives considered**: Add a new configurable arbitrary group model; rejected for beta because it expands policy and membership management beyond the stated role-based control.

## Clarifications resolved by planning assumptions

- A token channel allowlist constrains all channel-resource operations and real-time delivery, not just message reads/sends; direct messages are never visible to a channel-limited token.
- A channel-scoped mutation may affect only a channel in the allowlist; a channel-limited token cannot use channel-management scopes to create an unlisted channel.
- The server-level setting defaults off. When off, token management and app-connection issuance are unavailable; legacy full-access API keys continue to authenticate.
- The scope catalog remains the one in the feature spec. Endpoint mapping must be explicit and fail closed; unmapped endpoint behavior is denied to scoped credentials until mapped.
- A request's app-held secret authorizes polling and claiming; a browser approval action additionally requires an authenticated eligible Zulip user. The public app request identifier alone is not a bearer authorization credential.
- “Signed delivery” requires a verifier that the destination can configure independently of the API credential. The plan uses a per-token HMAC key disclosed once when the destination is configured and stored encrypted; it is separate from the API token secret.
- The API path inventory in `contracts/rest-api.md` is a planning-level contract. Final endpoint naming and wire schemas must be reviewed through Zulip's API design process before implementation is merged.
