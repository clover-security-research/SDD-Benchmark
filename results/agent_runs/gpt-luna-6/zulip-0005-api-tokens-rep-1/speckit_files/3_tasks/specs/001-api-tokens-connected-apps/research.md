# Research: API Tokens and Connected Apps

## Existing credential authentication

**Decision**: Resolve new token credentials in the shared API credential path in `zerver/decorator.py`, while preserving `UserProfile.api_key` and its existing lookup path. Attach the resolved token record to request-scoped context; do not impersonate a synthetic user or change the owner's role. Apply scopes and channel IDs as restrictions in addition to existing Zulip access checks. Cover standard REST, upload authentication, query-string credential routes, and webhook views.

**Rationale**: `authenticated_rest_api_view` parses Basic credentials and calls `validate_api_key`; upload auth and query-string paths have related but separate wrappers. `access_user_by_api_key` validates format, ownership/email, and realm/subdomain. Legacy keys are looked up through `get_user_profile_by_api_key` in `zerver/models/users.py`, cached for a week, and rotated by `do_regenerate_api_key` in `zerver/actions/user_settings.py`, which also clears the legacy cache and push-device registrations. Keeping this path separate avoids changing existing clients and mobile behavior.

**Alternatives considered**: Store many keys in `UserProfile`; rejected because token lifecycle, scopes, revocation, audit, and expiry need independent database records. Treat the token owner as a separate or synthetic account; rejected because all current access-control and action attribution must continue to use the actual owner. Enforce restrictions only in feature UI; rejected because API clients and webhooks bypass that UI.

## Scope and channel enforcement

**Decision**: Define the catalog once and maintain an explicit mapping from each supported authenticated API action/endpoint to one or more catalog permissions. Scoped-token requests without a mapping are denied. Apply channel restrictions to message query results, search, message details, live events, sends, uploads associated with messages, and webhook payload destinations. Continue to evaluate the owner's current membership and permissions on every request.

**Rationale**: Zulip's API surfaces include REST views, upload paths, event registration/delivery, and `zerver/webhooks/`; applying scope checks only to ordinary views would leave authorization gaps. Existing message and channel authorization remains the source of current user access, while the token layer narrows it.

**Alternatives considered**: Infer permission from endpoint names or HTTP verbs; rejected because endpoints can perform multiple actions. Fall back to unrestricted behavior for unmapped endpoints; rejected because an incomplete mapping would grant unintended access. Treat allowed channels as a replacement for membership checks; rejected because the spec requires both token restrictions and current owner access.

## Credential and claim secret handling

**Decision**: Generate high-entropy API credentials and claim credentials; store only a one-way digest for active API and claim authentication. Do not cache token lookup initially, so revocation, password change, deactivation, expiry, and rotation take effect on the next request. Redact all new secret fields and authorization headers from logs. Keep the current and previous rotation credential digests with a strict previous-secret validity time. Encrypt callback signing secrets and pending rotation secrets that must survive retries, using a server-managed encryption key.

**Rationale**: The existing key cache lasts up to a week and has bespoke invalidation. Reusing that pattern risks stale authorization on revocation. Callback signing and reliable retries require recovering those secret values, which a one-way digest cannot provide; encryption limits database-only exposure. A new credential's owner is still checked against the supplied email and organization.

**Alternatives considered**: Store new API secrets in plaintext; rejected because database reads would disclose working credentials. Cache scoped credentials with the legacy TTL; rejected because timely revocation is a stated security property. Hash callback signing material; rejected because it must be used to sign later deliveries. Encrypt every active API credential; rejected because API authentication only needs a verifier.

## App request, approval, and claim lifecycle

**Decision**: Give each app request a private claim capability stored as a digest. Lock request/connection rows during state transitions. Increment a request version on every update; require approval to reference the version displayed to the approver. Keep the app's claim state distinct from approval state. Deliver a newly approved API credential once; subsequent claim calls return an already-claimed status without the secret. Existing connection scope upgrades modify the existing credential after approval, keeping its secret stable.

**Rationale**: This directly implements pending/update/claim-once semantics and prevents an approver from authorizing a request that changed after review. Zulip's action layer is the appropriate place for atomic user-visible state changes and event/audit emission.

**Alternatives considered**: Permit repeated claims to reveal the credential; rejected because secrets are one-time values. Approve without an expected request version; rejected because request updates can race review. Issue a new credential for each access upgrade; rejected because FR-015 explicitly preserves the existing app secret.

## Outbound rotation delivery

**Decision**: Validate HTTPS destinations and reject redirects. Resolve and validate destination addresses at connection time, reject loopback, private, link-local, and other non-public destinations, and revalidate at delivery to reduce SSRF and DNS-rebinding risk. Use bounded timeouts, send signed payloads, and persist retry state. Generate one pending replacement secret per rotation and reuse that candidate on retries. Keep the old credential current until delivery succeeds; then atomically activate the new digest and retain the old digest for 24 hours. A final failed delivery leaves the old credential active and notifies its owner. Revocation/expiry cancels pending delivery and invalidates both active and overlap credentials.

**Rationale**: The app controls the destination and receives a live credential, so redirect following and private-network destinations could expose credentials. Persisted idempotent retry state avoids changing secrets between attempts. The old key remains usable until a destination confirms receipt, while no failed delivery silently extends the token's expiry.

**Alternatives considered**: Follow arbitrary redirects; rejected because credentials could be sent to a different host. Commit the new key before callback success; rejected because the integration may not have received it. Generate a new secret for each retry; rejected because earlier attempts may have delivered a different candidate and state becomes ambiguous. No callback attempt timeout was supplied; use a short fixed timeout per attempt and tune it against the existing worker's operational limits.

## Default expiry for app requests

**Decision**: Require an expiry for personal token creation, using one of the durations or date choices in FR-002. When an app request omits an expiry, default the issued connection to 90 days from approval, then cap it by the organization maximum if one is configured.

**Rationale**: Personal token expiry is mandatory in the spec. App-request expiry is optional, but credentials should not become perpetual merely because the app omitted a value. Ninety days is an available duration, sits below the longest explicit choice, and is a clear default for users reviewing a request.

**Alternatives considered**: Treat omission as no expiry; rejected because it conflicts with the feature's expiring-credential purpose. Reject omission; rejected because FR-009 explicitly makes expiry optional. Choose seven or 30 days; rejected because it could interrupt integrations sooner than needed without a stated policy. The 90-day default is recorded as a planning decision and can be revisited during product review.

## Persistence, scheduled work, and audit

**Decision**: Use additive Django models/migrations for tokens, app requests/connections, per-token activity, and rotation delivery. Run reminder, expiration cleanup, and due delivery through durable database-backed work and worker/management-command patterns. Recheck token status and expiry at job execution. Use `RealmAuditLog` for organization policy changes and a dedicated activity model for per-credential actors, IP address, sampled use, and retention.

**Rationale**: `zerver/models/scheduled_jobs.py` and `deliver_scheduled_emails` use persisted due-time state and locking. Zulip's existing `user_activity` is aggregate usage, not the per-credential audit history required here. Realm policy writes follow `zerver/actions/realm_settings.py` and emit audit records.

**Alternatives considered**: In-memory timers or immediate synchronous callback delivery; rejected because work must survive restarts and retries. Reuse `user_activity`; rejected because its aggregated dimensions cannot represent per-token lifecycle and sampled action events. Store the whole audit trail in the existing realm audit log; rejected because disconnected-app activity has a separate deletion rule and high-volume API use needs credential-specific sampling/retention.

## Organization policy and server flag

**Decision**: Register token-creation and app-approval groups through `Realm.REALM_PERMISSION_GROUP_SETTINGS`, defaulting to members and administrators as specified. Store the maximum token lifetime as a validated Realm setting. Add a default-on server setting in `zproject/default_settings.py` (and operator configuration documentation) to disable issuance and connection flows globally. Continue to deny guests regardless of group membership.

**Rationale**: Zulip already stores owner-configurable group permissions on `Realm` and updates them through realm actions. A separate operator-level switch is needed because the requirement is deployment-wide and must be server controlled.

**Alternatives considered**: Reuse an unrelated existing group setting; rejected because policy semantics and defaults differ. Put the global switch only in each organization; rejected because the server operator needs a deployment-wide control. Allow guest overrides through groups; rejected by FR-030.

## Interface documentation and UI integration

**Decision**: Document the app request, update, status, and claim API in OpenAPI and API docs. Implement user-facing management in account settings and organization-wide inventory/policy in admin settings using existing TypeScript settings modules. Keep connected-app approval in the signed-in browser flow, including mobile-originated links.

**Rationale**: Zulip routes typed endpoints through `zerver/views/` and `zerver/urls.py`; API descriptions live in `zerver/openapi/zulip.yaml` and `api_docs/`. Account and organization settings follow `web/src/settings_account.ts`, `web/src/settings_org.ts`, and settings section wiring. Help center conventions are in `docs/documentation/helpcenter.md`.

**Alternatives considered**: Build a native mobile approval screen; rejected because the spec says the connection link opens in the browser. Add an external public app directory; rejected because cross-organization provider discovery is out of scope.

## Technical unknowns resolved

- **Constitution**: `.specify/memory/constitution.md` is an unfilled template; apply the repository's `AGENTS.md` instructions, including tests, additive schema changes, and security review.
- **Python and framework**: `pyproject.toml` requires Python 3.10 or newer; current production dependency pins Django 5.2.
- **Project layout**: This is Zulip's Django web service and TypeScript web application, not a standalone service.
- **Persistence**: Use the existing PostgreSQL-backed Django ORM and migrations.
- **Callback redirects**: Reject redirects; this resolves the spec's open mention of redirects with a safer deterministic policy.
- **Callback delivery behavior after final failure**: Leave the previous credential active (up to its original expiry), discard the pending candidate, and notify the owner.
- **Omitted app-request expiry**: Default to 90 days from approval, then apply the organization maximum; personal token creation always requires an explicit supported expiry choice.
- **Manual rotation overlap**: Activate the manual replacement immediately and invalidate the prior secret immediately; the 24-hour overlap is reserved for automatic callback rotation as explicitly required by FR-017.
- **Missing API scope mapping**: Deny scoped-token requests. Legacy full-access keys continue through the existing path.
- **No numeric performance target**: Require indexed digest lookups and measure the added authentication cost during implementation rather than inventing a product SLO.
