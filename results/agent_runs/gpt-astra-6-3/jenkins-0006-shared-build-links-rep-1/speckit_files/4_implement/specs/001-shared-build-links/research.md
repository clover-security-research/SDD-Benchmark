# Phase 0 research

## Permissions and hosting

- **Decision** — Declare Run.SHARE scoped to RUN with administrator implication. Centralize effective permission in one signed-in check requiring Item.READ and either the default read implication or explicit Share. Use GlobalConfiguration in the security category.
- **Rationale** — Run delegates ACLs to its parent and Permission.impliedBy is final. Checking the real ACL respects matrix and folder grants after policy changes.
- **Alternatives considered** — A fixed READ implication cannot be switched off. Granting anonymous Item.READ would expose unrelated pages.

- **Decision** — Implement a small UnprotectedRootAction and restrict ResourceDomainFilter exceptions to canonical share routes and dedicated assets. Redact share paths in its existing request logging. Use a standalone Jelly layout and explicit serializers.
- **Rationale** — Jenkins recognizes unprotected actions before mandatory read checks. ResourceDomainRootAction serves files with different lifetime and authentication semantics. Treat the resource origin as potentially hosting untrusted content. Ignore ambient identity, deny framing, suppress referrers and require a link-bound single-use form nonce for retry.
- **Alternatives considered** — Forwarding to Run views, generic Api or signed resource redirects could expose extra properties or outlive withdrawal.

## Integration boundaries

- **Decision** — Use narrow optional adapters loaded through the installed plugin class loaders for JUnit result traversal and configured Mailer transport. Pin supported public methods with integration fixtures from test/pom.xml. Disable unavailable providers cleanly. Walk Item parents for folder restrictions.
- **Rationale** — Those plugins and CloudBees Folder are test dependencies. Core must start without them.
- **Alternatives considered** — Direct core imports reverse the dependency direction. Rendering plugin pages introduces navigation and actions.

- **Decision** — Treat Re-run as delegation by the creator. Require Item.BUILD when selecting it and recheck under the resolved creator identity at submission. If identity or authority disappears, keep evidence accessible and deny new scheduling.
- **Rationale** — ParameterizedJobMixIn.scheduleBuild2 checks buildability but does not establish caller permission. Preserve queue authenticators and normal refusal behavior.
- **Alternatives considered** — SYSTEM scheduling grants excess authority. Requiring a holder account defeats the workflow.

## Persistence and transfer semantics

- **Decision** — Store a random build binding in a persisted RunAction2 and separate atomic XML records under Jenkins home. Stream from ArtifactManager.root() through VirtualFile. Use explicit transfer handles for independent resumes and a default per-link/file continuation for ordinary Range clients.
- **Rationale** — Names and numbers can be reused. Saving Run for each view would rewrite build state. HTTP cannot prove receipt, so completion means successful server writes and flush covering the whole file. Concurrent anonymous fragments without a handle are indistinguishable and must be serialized per continuation.
- **Alternatives considered** — In-memory counts lose state on restart. Charging on open penalizes interruptions. Direct remote URLs bypass accounting.

## Rollout

- **Decision** — This checkout has revision 2.591. Persist an initial setting using fresh installation state before setup completes. Existing homes without policy start disabled, including uncertain cases. Preserve explicit settings. Apply preview opt-in on a 2.543 backport and fresh defaults from 2.545 including 2.552.
- **Rationale** — Running version alone cannot distinguish upgrades.
- **Alternatives considered** — Enabling every newer controller would silently change existing access policy.
