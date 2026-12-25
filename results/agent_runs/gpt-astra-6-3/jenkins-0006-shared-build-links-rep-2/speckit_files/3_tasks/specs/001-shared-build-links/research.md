# Phase 0 research

## Authorization and routing

**Decision** — Add Run.SHARE with PermissionScope.RUN and administrator implication. A single signed-in check accepts that grant or Item.READ when the GlobalSecurityConfiguration option is on (default). Evaluate at the run using its job ACL, including inherited grants. Verify permission visibility and grant persistence with matrix and folder strategies.

**Rationale** — hudson/security/Permission.java fixes impliedBy at construction. A permanent read implication would survive strict mode. A request-time check also covers CLI and REST.

**Alternatives considered** — Changing ACL implementations would require synchronized plugin releases. Granting holders anonymous read would widen all routes.

**Decision** — Use UnprotectedRootAction and a closed dispatcher. Amend jenkins/security/ResourceDomainFilter.java for canonical share paths only and redact its request URL logging. Validate configured origins, serve isolated assets locally and exclude only the exact holder retry POST from crumbs.

**Rationale** — ResourceDomainRootAction is built for static resources. Its redirects and user context cannot enforce live link scope. Delegating to Run or its exported API would expose additional actions.

**Alternatives considered** — Reusing ordinary Jenkins pages would introduce session-dependent navigation and authorization.

## Durable state and identity

**Decision** — Use dedicated XmlFile records under Jenkins home, a nontransferable item UUID and a persisted RunAction2 UUID. Keep the item ID in a separate item-root file, regenerate on copy and move with the item. Bind run IDs to the item ID. Rebuild indexes on startup and validate identity on lookup. Use Secret for recoverable bearer and destination values.

**Rationale** — Run externalizable IDs include mutable names. Build numbers can repeat. Separate atomic record writes avoid rewriting build.xml during polling.

**Alternatives considered** — A database adds deployment requirements. A digest alone prevents deferred delivery from constructing a URL.

## Evidence and optional integrations

**Decision** — Read Run.getLogText through AnnotatedLargeText with a fresh annotation context per view. Preserve masking and safe visual annotations, strip navigation and active markup. Isolate optional JUnit and Mailer access through version-checked PluginManager.uberClassLoader adapters following HudsonPrivateSecurityRealm. Use Item parents and ItemGroup for folder policy.

**Rationale** — AbstractBuild.getTestResultAction illustrates optional test access. test/pom.xml supplies plugin fixtures while core must start without them. Project case data explicitly. Use the configured Mailer session and sender.

**Alternatives considered** — Hard plugin imports reverse module dependencies. Embedding plugin pages bypasses filtering.

## Completion semantics

**Decision** — Treat successful server write and flush of complete byte coverage as transfer completion. Associate resumes with a durable transfer handle. Use a link lock around reservation and settlement. Use persisted per-destination delivery attempts with stable identifiers.

**Rationale** — HTTP cannot confirm a recipient saved bytes. Independent ranges have no reliable client identity. Remote acceptance followed by a crash before local recording can cause duplicate notification unless the receiver supports idempotency.

**Alternatives considered** — Counting requests charges interruptions. Tracking IP or session merges independent holders. In-memory timers lose pending work.

## Release defaults

**Decision** — Use Jenkins install-state detection in jenkins/install/InstallUtil.java and persist the initial decision once. Explicit preview opt-in on 2.543, fresh installs from 2.545 on, upgrades without a setting off. Preserve explicit settings through 2.552 LTS and later.

**Rationale** — pom.xml already targets revision 2.591. Exercise historical boundaries with fixtures and assess backports separately.

**Alternatives considered** — Runtime version alone incorrectly enables upgrades. No version changes belong in this feature.
