# Research: Directory Sync

## SCIM protocol and interoperability

**Decision**: Implement the SCIM 2.0 contract from RFC 7643 and RFC 7644. Advertise supported User and Group resources, schemas, and service-provider capabilities. Support resource lookup, create, replacement with `PUT`, partial update with `PATCH`, delete semantics, filtered list results, and `startIndex`/`count` pagination. Return a standard SCIM error for unsupported filters. Normalize documented provider payload variations before invoking provisioning commands; ignore password attributes.

**Rationale**: The specification explicitly requires SCIM discovery, CRUD, filtered and paginated imports, and compatibility with four providers. Keeping the protocol contract standard while adapting input forms at its boundary avoids provider-specific behavior spreading through account and group business logic. Stateless pagination is appropriate because SCIM clients must tolerate changes between page requests.

**Alternatives considered**: Implement a provider-specific API; only accept `PATCH` or only accept `PUT`; accept arbitrary filter expressions. These options reduce interoperability or make query behavior and validation difficult to bound.

**Sources**: [RFC 7644: SCIM Protocol](https://www.rfc-editor.org/rfc/rfc7644), [RFC 7643: SCIM Core Schema](https://www.rfc-editor.org/rfc/rfc7643).

## Provider behavior

**Decision**: Cover both replacement and partial updates, equality filters for the required identifier fields, and standard `startIndex`/`count` pagination. Add narrow compatibility normalization for string booleans, omitted email type, object-shaped patch values, and password attributes as specified. Pin provider-specific conformance cases to Okta, Microsoft Entra ID, JumpCloud, and OneLogin in implementation tests.

**Rationale**: Okta's official SCIM guidance describes `PUT` and `PATCH` behavior and common filtering/pagination expectations. The supplied feature specification defines the compatibility cases beyond the baseline protocol. Tests should exercise each normalization branch before shared commands receive the request.

**Alternatives considered**: Use a single canonical provider payload shape or infer unsupported provider behavior dynamically. A canonical-only parser rejects real provider requests; unconstrained inference risks silently applying unintended changes.

**Sources**: [Okta SCIM FAQ](https://developer.okta.com/docs/concepts/scim/faqs/), [Okta SCIM 2.0 implementation guide](https://developer.okta.com/docs/api/openapi/okta-scim/guides/scim-20).

## Outline integration patterns

**Decision**: Implement SCIM as a dedicated public Koa router with its own workspace-scoped bearer authenticator, separate from the authenticated and CSRF-protected Outline RPC API. Use Sequelize models and migrations, thin route handlers, transactional commands, explicit policies, presenters, and existing Bull tasks and email templates.

**Rationale**: The API middleware in `server/routes/api/index.ts` assumes a signed-in user and verifies CSRF. SCIM provisioning is initiated by an identity provider using a workspace connection credential. The codebase already has account provisioning, group sync, workspace allowed domains, suspension, API/OAuth credentials, queues, and settings patterns that can be extended without adding another framework.

**Alternatives considered**: Put SCIM endpoints behind user authentication or reuse API keys; store the whole connection and identity relationship as loosely typed JSON on `Team` or `User`; place all work in Koa route handlers. These approaches conflict with identity-provider authentication, weaken uniqueness/indexing, or bypass established transaction and policy boundaries.

**Repository references**: `server/routes/api/index.ts`, `server/models/User.ts`, `server/models/Group.ts`, `server/models/ExternalGroup.ts`, `server/commands/userProvisioner.ts`, `server/commands/groupsSyncer.ts`, `server/models/Team.ts`, `server/middlewares/authentication.ts`, `server/policies/`, `server/queues/tasks/`, `app/hooks/useSettingsConfig.ts`, and `app/scenes/Settings/`.

## Data and lifecycle choices

**Decision**: Store directory identities and group links as connection-scoped relational entities, with explicit role source and last-known group membership. Store only hashes for connection and welcome credentials. Redact request and response bodies before writing diagnostic records. Revoke interactive sessions immediately on suspension while attaching the 14-day handover deadline to API/OAuth credentials that remain usable temporarily. Use existing allowed domains to discover same-company workspace accounts.

**Rationale**: A relational connection scope supports retry-safe uniqueness and efficient lookup at 9,000 accounts. Retained group membership enables the specified reactivation behavior. Credential hashes allow one-time display and rotation without retaining reusable bearer secrets. Credential-level handover can be enforced without restoring interactive access to a suspended user. The spec identifies allowed domains as the temporary company boundary.

**Alternatives considered**: Reuse authentication-provider external groups as the SCIM source of truth; retain plaintext credentials; consume the welcome token after one use; continue all access for the suspended user during handover; infer company identity from email alone without checking shared allowed domains. These options conflate separate systems or contradict explicit security and lifecycle requirements.
