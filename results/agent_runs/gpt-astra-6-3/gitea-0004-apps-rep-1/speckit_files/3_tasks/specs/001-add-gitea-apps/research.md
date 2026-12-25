# Phase 0 research

## Identity and consent

**Decision** — Separate the registration, account installation and human consent. Link a dedicated models/user.UserTypeBot and a confidential models/auth OAuth2 application to each registration.

**Rationale** — [GitHub Apps](https://docs.github.com/en/apps/creating-github-apps/about-creating-github-apps/about-creating-github-apps) distinguish automated and personal actions. [GitLab OAuth applications](https://docs.gitlab.com/integration/oauth_provider/) provide ownership and delegated authorization precedents. Gitea already has authorization codes and grants. Use app-specific policy in routers/web/auth/oauth2_provider.go and services/oauth2_provider. Prevent generic OAuth settings, token exchange or sign-in from bypassing that policy.

**Alternatives considered** — A shared user obscures authorship. Ordinary OAuth grants alone cannot represent account selection or independent suspension.

## Live authority

**Decision** — Use jwt/v5 for short app proofs and opaque, separately identifiable access credentials with database lookups. Snapshot bot permissions and eligible repository IDs at issuance. Join live coverage on each use. Delegate against current rights. Require repository linkage for package operations.

**Rationale** — services/auth/group.go can continue after errors. Dispatch recognized credentials exclusively, including failures. A stored grant also lets secondary protocol requests recheck suspension. An all-repositories installation grows automatically, while existing bot tokens cannot expand.

**Alternatives considered** — Self-contained bearer claims or cached positive decisions delay revocation. Account-wide package access exceeds repository selection. Use server-mediated LFS transfers for app requests because independent download URLs could outlive authorization.

## Durable events and attribution

**Decision** — Use a dedicated webhook per app outside normal repository and owner enumeration. Extend HookTask and replay with installation context. Record immutable app attribution by object ID and repository plus SHA for API commits.

**Rationale** — services/webhook/webhook.go can return early without ordinary hooks. Dispatch app events independently before that return and revalidate in deliver.go. Existing activities notifications assume repository-related sources, so add an account source for requests and change summaries.

**Alternatives considered** — Per-repository hooks duplicate settings. Inferring provenance from the current user or commit email loses the initiating app.

## Registration and reporting decisions

**Decision** — Serialize quota checks on the owner and key changes on the app with transactional writes. Stage manifest credentials encrypted with instance-managed secret material until atomic claim or expiry. Use instance webhook outbound restrictions for logos. Record partner-supplied account matches explicitly in admin reporting.

**Rationale** — Unique constraints alone cannot enforce a configurable quota. Deferred handoff requires temporary recoverable material. Approved internal destinations need the same checks on redirects. Account names cannot establish replacement.

**Alternatives considered** — Process locks fail across nodes, persistent private keys exceed the handoff window, and automatic name matching distorts adoption. No unresolved design choices remain.
