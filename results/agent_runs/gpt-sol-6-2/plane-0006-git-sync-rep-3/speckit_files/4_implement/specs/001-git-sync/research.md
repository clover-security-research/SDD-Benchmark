# Git Sync research decisions

## Provider integration

**Decision** — Define GitHub and GitLab adapters with a shared event and capability interface. github.com uses instance app credentials and routes authenticated events by app and installation. GHES uses a customer app per configured connection. GitLab supports group or personal tokens for workspace connections, registers hooks when scopes permit and shows manual setup otherwise. Personal authorization uses provider OAuth through instance configuration with user-bound callback state and exposes explicit per-workspace consent. Choose webhook proof by capability, using GitHub body signatures and GitLab signing tokens where available with a per-connection secret token for compatible older versions.

**Rationale** — Installation identity is supplied in authenticated GitHub events, and GitLab hook APIs vary by version and scope. Existing provider login views offer callback patterns. Integration credentials have their own lifecycle. [GitHub installation tokens](https://docs.github.com/en/apps/creating-github-apps/authenticating-with-a-github-app/generating-an-installation-access-token-for-a-github-app) · [GitLab webhook authentication](https://docs.gitlab.com/user/project/integrations/webhooks/) · [GitLab project hooks](https://docs.gitlab.com/api/project_webhooks/)

**Alternatives considered** — Forking the entire workflow per provider would duplicate authorization, replay and mapping logic.

## Provider transport and credentials

**Decision** — Use the existing Python HTTP stack behind one outbound client. Require HTTPS on the deployment's approved ports (default 443). Verify hostnames with the platform trust store or a connection-scoped CA. Enforce trusted deployment egress policy against resolved and actual connection addresses, including on redirects and pagination. Permit private ranges only by explicit policy and restrict credentials and credential-bearing requests to the approved provider API origin. Use explicit connect/read and total deadlines, connection-wide Redis throttling and bounded retries with provider retry hints. Stage discovery pages and report continuation or explicit partial status when the listing boundary or a transient error is reached.

**Rationale** — Workspace configuration can select approved destinations without changing global CA settings. Centralized transport gives consistent controls on every provider call. Use the cryptography primitive already available in Plane, with explicit failure on decryption errors and key-version support. Keep secret inputs write-only, one-time webhook issuance out of caches and logging, and redact by allowlist with omission when sanitization cannot be established.

**Alternatives considered** — Per-adapter transport and global trust settings increase the number of paths that handle credentials and widen trust across workspaces.

## Delivery, ordering and effects

**Decision** — Use PostgreSQL receipts, per-target processing state and durable effect records with Celery dispatch and periodic recovery. Preserve a short-lived encrypted normalized replay envelope with diagnostic projections stored separately. Use authoritative provider reads where event revision comparisons are unsafe. Use transactional item effects and durable operation records for provider writes. For a timed-out provider create, reconcile by branch ref, PR head/base or integration-owned comment marker before retry. Leave ambiguous results recoverable rather than creating a second artifact.

**Rationale** — Duplicate delivery IDs, multiple connections, late events and retries after partial failure all require persistent coordination. Independent reference sources allow edited PR text to retract its own associations without deleting commit or branch evidence.

**Alternatives considered** — Broker-only deduplication cannot make a database write atomic or reconcile an unknown provider outcome.

## Visibility and publishing

**Decision** — Use existing Plane item visibility, including restricted guest access. Repository details are additionally projected by workspace and applicable grants. Cross-project references can display under item permissions unless that project explicitly unlinked the repository. Only an active link on the item's own project enables automation or publishing. Publish to public repositories or fork reviews only with explicit audience authorization. Keep one global claim per provider change request and serialize ownership changes, cleaning up the old comment before allowing a replacement when editing in place is impossible.

**Rationale** — Item visibility, automation authority and permission to reveal item details to a review audience require separate checks. A workspace toggle alone cannot grant publication.

**Alternatives considered** — Per-workspace comments would expose multiple summaries on one request and complicate publication revocation.

## Legacy data and rollout

**Decision** — Import legacy WorkspaceIntegration, GithubRepository and GithubRepositorySync records and preserve GithubIssueSync associations as typed historical links. Track source keys and separately reconcile related GithubCommentSync pointers before retirement. Show migration progress, error category and retry through workspace settings. Use workspace entitlement plus deployment channel and release configuration. Store the dates as rollout targets with an operator-controlled GA enablement.

**Rationale** — Existing GitHub synchronization includes provider issues and comments. Stable source keys and independent count reconciliation protect older associations on retry. Deployments and provider apps can be configured independently of feature rollout.

**Alternatives considered** — Eager migration at deploy time conflicts with the first-visit trigger. Treating provider issues as pull requests corrupts historical meaning.
