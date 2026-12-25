# Directory Sync decisions

## Availability and ownership

**Decision** Use a server eligibility helper with an injected clock. On cloud, configure immutable team IDs for Halvorsen, Arcadia and Pinecrest from 2027-03-15 UTC until 2027-06-01 UTC, then require Business or Enterprise. Missing cloud evidence denies access. Self-hosted availability defaults on unless SCIM_ENABLED=false. Workspace processing always requires admin enablement.

**Rationale** Team.plan in server/models/Team.ts returns PlanHelper.defaultPlan here. Cloud deployment must supply authoritative per-team plans and pilot IDs before rollout. Test with injected team plans.

**Alternatives considered** Mutable names and the existing GroupSync flag could admit unrelated teams.

## Transport and identity

**Decision** Mount a dedicated Koa service alongside MCP. Reuse validation conventions, User, Group, GroupUser and TeamDomain. Add connection-owned links. Resolve direct domain neighbors once per request, in team ID order. Use primary database reads for identity and cache versions.

**Rationale** RPC envelopes differ from SCIM. ExternalGroup requires an AuthenticationProvider. Directory assignment can precede SSO. Preserve verified email attachment in server/commands/userProvisioner.ts.

**Alternatives considered** Fabricating an SSO provider changes login behavior. Recursive domain traversal exceeds company authority. TTL alone leaves stale list results.

## Lifecycle

**Decision** Preserve User last-admin checks and reject the whole conflicting mutation with 409. Use a separate purpose-bound reusable welcome grant. Retain group edges. Adapt UserSuspendedProcessor and UserDemotedProcessor so directory suspension preserves eligible integrations. Check handover in authentication and OAuth refresh on every use.

**Rationale** Current suspension cleanup destroys OAuth authorizations. WebsocketsProcessor and CollaborationAuthorizationProcessor already consume suspension events. Existing email login policy cannot represent the onboarding exception.

**Alternatives considered** Delaying suspension leaves browsers active. Allowing all suspended users through authentication broadens access. Scheduled cleanup alone cannot enforce exact expiry.

## Consistency and diagnostics

**Decision** Commit version increments and durable effect intents with mutations. Dispatch after commit with retry recovery. Capture masked exchanges independently, synchronously before finishing the response when possible, with a bounded timeout. Use indexed PostgreSQL logs and Redis.ephemeralClient for transient results and limits.

**Rationale** Failed requests need evidence even on rollback. Durable intents survive worker outages. Read-time cutoffs enforce retention between nightly runs.

**Alternatives considered** Raw request logging exposes secrets. Queue-only logging risks missing the one-second setup target. Separate search infrastructure adds deployment work for self-hosters.
