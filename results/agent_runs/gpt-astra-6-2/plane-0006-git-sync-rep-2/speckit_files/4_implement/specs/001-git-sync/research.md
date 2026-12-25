# Git Sync research decisions

## Provider integrations and connection tests

**Decision.** Use two backend adapters, GitHub (hosted and Enterprise Server) and GitLab (hosted and self-managed). Implement the same operations for discovery, event normalization, webhook registration, comments and branch/draft actions. Keep installation-token issuance, OAuth refresh and header handling private to the adapter. Register personal authorizations separately from Plane sign-in, with short-lived state bound to the initiating member, workspace and provider. Configure application credentials through instance administration. Serialize concurrent token refresh per connection.

**Rationale.** The existing OAuth modules under `apps/api/plane/authentication/provider/oauth/` concern login. Separating synchronization consent preserves workspace ownership, scopes and revocation. The existing `requests` dependency supports per-connection TLS trust, timeouts and provider pagination. Preserve the configured scheme, port and base path in host identity. Test provider version and installation/group access independently, reporting status, elapsed time and sanitized excerpts even for non-JSON proxy responses.

**Alternatives considered.** A separate integration daemon would introduce a deployment dependency. A browser-side provider client would expose credentials. Reusing the existing outbound webhook sender would couple unrelated trust policies. Allow explicitly configured private destinations, restrict authenticated redirects and pagination to the configured provider origin, report off-origin login redirects without credentials, and protect platform metadata and control-plane destinations at egress.

## Credential persistence, diagnostic data and provider limits

**Decision.** Store encrypted credential material separately from connection metadata. Use the existing Fernet-based encryption facility in `apps/api/plane/license/utils/encryption.py` with fail-closed handling of empty encryption/decryption results for required inputs. Use write-only credential inputs and explicit metadata outputs. Return generated webhook secrets once. Use provider-native delivery authentication through supported libraries, before accepting or parsing retained payloads. Validate signed GitHub installation identity against its bound workspace. Verify GitLab's per-connection token before selecting a tenant.

**Rationale.** The pinned dependencies in `apps/api/pyproject.toml` include requests, cryptography, Redis and Celery. A shared Redis limiter per connection must account for API and worker requests, pagination, redirects and retries together. Allow at most 50 calls in a rolling second, 15 seconds to connect and 30 seconds per read. Honor provider retry timing for throttling and use bounded delayed retries with jitter for transient server errors. Reconcile ambiguous remote writes before retry. Sanitize URLs, headers, text and structured bodies before storage, truncation to 2 KB or presentation. Retain replay-safe payload fields separately from diagnostic presentation. Keep breadcrumbs to IDs and outcome.

**Alternatives considered.** Process-local throttles multiply the allowed rate by worker count. Logging immediately before redaction or only masking fields in settings leaves stored and diagnostic secrets exposed.

## Authenticated receipt, effects and workspace boundaries

**Decision.** Commit the authenticated event and its source/delivery uniqueness key before returning success. Dispatch via Celery after commit and sweep pending rows to recover missed enqueues. Snapshot work scoped to authenticated workspace, base repository and eligible links. Recheck eligibility before applying new effects, including the explicit unlink tombstone. Use normalized event/artifact revision and per-item effect uniqueness across connections within a workspace. Lock the item for state decisions and atomically persist the effect and downstream work. Track progress at effect level for partial failure and replay. Scope project-admin replay to authorized link effects.

**Rationale.** `apps/api/plane/celery.py` and `apps/api/plane/bgtasks/` already provide worker infrastructure. Doing provider I/O in the request jeopardizes the one-second receipt target. A provider delivery key alone cannot protect two distinct connections receiving the same change. Compare provider revision/time when updating displayed data to prevent stale deliveries overwriting newer state. Keep a workspace/project-specific projection of history so global repository updates cannot alter an unlinked project's historical panel or disclose another workspace's data.

**Alternatives considered.** Redis-only deduplication expires independently of history. Treating a delivery as fully processed before item activity commits loses effects on worker failure.

## Reference resolution, state and identity

**Decision.** Normalize references to complete, boundary-delimited identifier/sequence pairs against known workspace project identifiers. Allow branch separators around pairs, retain source field and closing verb, and diff PR title/body references on edit. Map state only with authority from the item's project. Workspace defaults store reusable semantic state selections and resolve to project-local state IDs when initializing links. Skip unresolved defaults and leave the mapping empty. Preserve completed items against backward transitions.

**Rationale.** The existing issue model, project states and activity task provide actor-aware state reporting. Use the event-specific actor (including merging maintainer or individual commit author), then the specified email fallback and a workspace-specific bot on missing or ambiguous identity. Hold any state mutation, uniquely identified activity and downstream notification/reporting records to the same effect ID. Persist Git Sync origin and provider URL separately from the existing activity task's request-host `origin` parameter.

**Alternatives considered.** Applying the triggering link's state ID to a different project breaks project ownership. Counting text matches instead of distinct item/artifact associations duplicates visible activity.

## External writes and comment convergence

**Decision.** Serialize summary publication by workspace and base PR, using a single persisted writer, remote comment ID, stable workspace/PR marker and rendered-content digest. Coalesce updates within a fixed five-second window; reload current references, settings and states at publication. After ambiguous create responses, locate the existing marked comment before retrying. Empty references replace the content with a neutral placeholder. For draft creation, confirm the provider can open a draft from the selected branch; surface a provider rejection if it has no changes. Recover ambiguous creates by checking exact source, target and operation identity.

**Rationale.** Fork contributors can trigger work through their base repository link. Remote comments and refs cannot share a database transaction with Plane. Reconciliation handles the remote-success/local-failure interval.

**Alternatives considered.** Posting an independent comment per link leaks duplication to reviewers. Force updating an existing branch would overwrite the engineer's work.

## Legacy migration and rollout

**Decision.** Add schema through generated Django migrations. On first eligible settings access, serialize import per workspace and track durable legacy-to-new IDs. Source workspace integration configuration and repository-level provider credentials from `apps/api/plane/db/models/integration/{base,github}.py`. Distinguish Plane API tokens from provider credentials. Preserve differing repository authorizations as separate connections when necessary. Upsert canonical repositories by provider host/external ID and project links by workspace/project/repository. Keep legacy issue/comment rows and their foreign keys intact; associate old sync IDs with new links. Mark unsupported or revoked credential shapes for reauthorization without losing associations. Record migration completion after count and relationship reconciliation; repeat or resume safely.

**Rationale.** Legacy GithubRepository records inherit project scope and GithubRepositorySync uses a one-to-one repository relationship. Distinct legacy rows can designate the same physical repository. Reconciliation must cover every legacy primary key and item association even when several source rows map to one target. In the import transaction, verify encrypted copies before removing copied secret values from legacy JSON, preserving nonsecret configuration and all relationship keys. Disable legacy writes and redact legacy read serializers from the start of rollout. Preserve the banner until 1.17. Validate reconciliation across all 214 customer workspaces before retiring legacy readers.

**Alternatives considered.** A fleet-wide blocking data migration defeats lazy adoption. Deleting old rows cascades through issue and comment history.

## Product surfaces and release measurement

**Decision.** Extend workspace/project settings, profile connections and the existing item detail UI. Share TypeScript response types, use app-local MobX state and backend-authorized services. Apply the Cloud workspace gate server-side for March 15, 2027 beta, target May 3 GA, and default self-managed installations on in 1.16. Use the same gate on all entry points. Measure distinct active connections and links, distinct referenced PRs over all observed PRs, weekly committed transition effects, event-to-panel visibility latency and successful comment edits per workspace/PR. Use IDs and timings for metrics.

**Rationale.** Existing surfaces include `apps/web/services/integrations/` and `apps/web/components/integration/github/select-repository.tsx`. Database projections supply stable counts across replay. Request round-trip time alone misses worker lag.

**Alternatives considered.** Client-only gating leaves public API and inbound handlers enabled. Counting raw webhook attempts inflates product usage during retries.
