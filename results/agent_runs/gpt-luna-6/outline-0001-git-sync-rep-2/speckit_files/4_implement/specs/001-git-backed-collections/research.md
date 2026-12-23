# Research: Git-Backed Collections

## Repository findings

- The repository has no Git repository client or sync implementation. `octokit` and GitHub webhook types are present, but there are no GitLab/Gitea clients and no shared Git transport abstraction.
- Backend APIs use thin Koa RPC routes, Zod request schemas, `authorize`, transactions, and presenters. Relevant examples are `server/routes/api/collections/` and `server/routes/api/integrations/`.
- Sequelize models and migrations are the persistence convention. `server/models/IntegrationAuthentication.ts` uses encrypted binary attributes for credentials.
- Asynchronous work uses Bull tasks extending `BaseTask`, registered from `server/queues/tasks/index.ts`. Optional work that follows a transaction should be scheduled after commit and must not fail the committed request.
- Markdown imports use `DocumentConverter`, `documentImporter`, `MarkdownAPIImportTask`, `ProsemirrorHelper`, and attachment helpers. Existing `documentUpdater`, `documentMover`, archive/delete commands, and collaborative updater preserve document identity and normal events.
- Document write authorization is centralized in `server/policies/document.ts` and collection capabilities in `server/policies/collection.ts`. Client editability is passed through the document editor’s `readOnly` and `canUpdate` properties.
- `server/middlewares/validateWebhook.ts` validates HMAC-SHA256 signatures using the exact raw request body and constant-time comparison.
- `server/utils/url.ts` has a general private-address rejection policy. The feature explicitly requires private Git hosts, so that global policy must not be weakened. Git sync needs a narrowly scoped validator for the explicitly configured repository host.
- `.specify/memory/constitution.md` is still the generated template with placeholder principles, so there are no ratified project-specific gates to apply.

## Decisions

### 1. Use native Git Smart HTTP behind a repository client boundary

**Decision**: Implement a typed `GitRepositoryClient` interface around `git` subprocess operations for fetch/clone, ref and tree inspection, blob reads at a pinned commit, and atomic commit/push. Invoke Git with Node `execFile` or an equivalent no-shell process API from worker tasks, in a fresh bounded temporary directory. Require Git Smart HTTP over HTTPS for the initial release. Provide normalized connection diagnostics and provider-neutral operations; GitHub, GitLab, Gitea, and compatible servers use the same transport. Provider adapters are used for webhook validation and provider-specific event parsing, not for repository file reads.

**Rationale**: Native Git supports read and write operations across the named providers and compatible servers without duplicating provider-specific REST APIs. A narrow interface keeps transport details out of routes and commands. The repository has no Git SDK, and the existing `octokit` dependency alone cannot satisfy private Gitea/GitLab and generic-server requirements.

**Alternatives considered**: Octokit or provider REST clients (do not cover compatible servers and multiply provider-specific commit behavior); implementing Git Smart HTTP in-house (unnecessary protocol complexity); a Git wrapper package (still depends on a system Git binary and adds a package without avoiding subprocess security/runtime needs).

**Implementation constraints**: Verify Git is installed in every supported worker image/deployment. Never invoke through a shell or interpolate user-controlled values into arguments. Disable interactive prompts, external credential helpers, hooks, and unsafe protocols. Keep repository credentials out of command arguments and logs, provide them through a short-lived isolated authentication mechanism, and remove temporary credentials and working directories on all exit paths. Bound timeout, output, repository size, and file count. Restrict protocols to HTTPS; reject URL userinfo after parsing and store it only in encrypted credential fields. The proxy must preserve end-to-end TLS and only permit the configured repository origin and explicitly validated redirect targets.

### 2. Honor private Git hosts with scoped egress validation

**Decision**: Validate the configured repository URL at link creation and every connection. Allow HTTPS hosts resolving to private unicast addresses because private-network support is a product requirement. Reject loopback, link-local, multicast, unspecified, and known metadata-service destinations. Route each Git subprocess through a per-run HTTPS CONNECT egress proxy that resolves and pins the approved destination for the connection, revalidates each new host/redirect, and rejects unapproved cross-host redirects. Scope this exception to Git worker requests; keep the shared URL validator unchanged.

**Rationale**: Blanket private-IP rejection conflicts with the feature’s private-host acceptance criteria, while a global allowlist bypass would affect unrelated outbound requests. A narrow repository-specific policy supports the required use and limits SSRF exposure.

**Alternatives considered**: Reuse the generic validator unchanged (private repositories cannot connect); globally allow private networks (unrelated features become exposed); validate DNS only before launching Git (the subprocess may resolve a different address); allow arbitrary redirects (can redirect credentials to a different destination).

### 3. Parse credentials from repository URLs and encrypt secrets

**Decision**: Parse accepted HTTPS userinfo into a clean canonical remote URL and an encrypted credential payload. Persist only the cleaned URL for display, plus encrypted credentials and a separately encrypted webhook signing secret. Omit both secrets from reader/public presenters, logs, sync diagnostics, and API errors. Return webhook secret only from manager-only configuration operations.

**Rationale**: Meets the credential-in-URL requirement while preventing secrets from escaping through ordinary model serialization or errors. Matches `IntegrationAuthentication` encrypted-field patterns.

**Alternatives considered**: Persist the raw URL (risks exposure through logs and presenters); show secrets to every collection reader (violates the sync panel security requirement); store plaintext credentials in JSON (no field-level protection).

### 4. Treat webhooks as signals and verify provider signatures

**Decision**: The public notification endpoint stores no provider-supplied document contents. Validate recognized GitHub/GitLab/Gitea signatures or tokens against the raw request body using provider adapters and the stored per-link secret. For generic notifications, accept only a bounded signal, rate-limit and deduplicate it, then fetch the selected branch from the configured repository and reconcile canonical contents. Reject notifications for the wrong branch when branch metadata is present. Recheck workspace enablement and link status in the worker.

**Rationale**: Prevents forged content from entering Outline and makes generic providers usable when notifications contain only commit IDs or ref updates. The configured repository remains authoritative.

**Alternatives considered**: Trust webhook file contents (unverified and inconsistent); require provider-specific webhook APIs (excludes compatible servers); process each announced commit payload as ordered truth (can regress on duplicate or out-of-order delivery).

### 5. Persist link, file checkpoint, and run history separately

**Decision**: Add `GitLink` (configuration and current cursor/status), `GitFileLink` (per-file Outline document identity/path/blob checkpoint), and `GitSyncRun` (append-only attempt summary and scrubbed diagnostics). Enforce one active link per collection, serialize all work per link, reconcile against the fetched selected-branch head, and commit the new cursor only with successful reconciliation.

**Rationale**: Stable document identity, safe moves/deletions, compare-before-write conflict behavior, replay control, and reader-visible history need durable records. Existing collection JSON is not suited to secret separation or per-file synchronization state.

**Alternatives considered**: Put all fields on Collection (mixes secret and public presentation paths); infer file identity from front matter only (no reliable prior path/checkpoint for deletion or compare-and-write); reuse generic `Import` rows (that model is for user imports and serializes per team rather than per link).

### 6. Use `outline_id` front matter and reconcile by canonical document ID

**Decision**: Add a reserved `outline_id` UUID field to YAML front matter for files written by Outline. On import, accept it only when the document exists in the same team and linked collection; otherwise treat the file as new or report invalid metadata without modifying another document. Keep the file path and last blob object ID in `GitFileLink` as the authoritative checkpoint. For imported files with no valid ID, create a document and add the mapping after creation.

**Rationale**: A stable reference allows Git renames to retain Outline history and relationships. Collection-scoped validation prevents a forged or stale reference from updating unrelated content.

**Alternatives considered**: Match by title/path (ambiguous and fails on moves); trust arbitrary UUIDs (cross-collection mutation risk); store identity only in a GitLink JSON map (poor indexing and concurrent updates).

### 7. Reuse document commands and existing collaboration behavior

**Decision**: Convert Git Markdown and image references at the fetched commit, then call established document create/update/move/archive paths with an actor context derived from matched Git author email or link owner. Update existing documents in place, use the collaborative updater/state locking path for server-side content replacement, and schedule normal update events after commit. For removed tracked files, archive their documents with request context. Process a missing image as a file-level diagnostic while continuing other files.

**Rationale**: Preserves revisions, comments, stars, inbound references, attachment handling, and open editor updates using existing application semantics.

**Alternatives considered**: Direct Sequelize writes (bypass hooks, revision history, and collaboration events); recreate moved documents (breaks stable IDs and relationships); fail the entire sync on one image (violates partial progress expectation).

### 8. Serialize incoming and outgoing tasks per link

**Decision**: Use Bull tasks with a stable link-scoped job identity and a database/Redis lock that prevents overlapping reconciliation. Incoming work fetches the latest selected branch state and refuses to apply a commit older than the persisted cursor. Outgoing document changes schedule optional delayed work after commit; a link/document job coalesces edits for up to 60 seconds, reads the latest document state at execution, checks the remote blob against the last checkpoint, and schedules one follow-up if an edit races with an active push.

**Rationale**: Supports duplicate/out-of-order webhook delivery, bounded debounce, retries, and idempotent recovery without worker overlap.

**Alternatives considered**: Process each webhook independently (can apply older state after newer); perform Git I/O in the API request (long-running and fragile); enqueue one outbound commit per keystroke (unnecessary commits and violates debounce intent).

For an outbound push that races with a new remote commit after fetch, treat a non-fast-forward push rejection as a signal to fetch again. Recompare tracked blobs against their checkpoints before writing: preserve changed remote files and generate conflict copies for the corresponding Outline versions instead of force-pushing over remote history.

### 9. Enforce Git-only mode in backend policy and client affordances

**Decision**: Make linked Git-only documents read-only in the editor and deny content, title, publish, move, and delete mutations at the policy/command boundary for ordinary users. Keep collection read permissions unchanged and allow collection managers to manage the Git link. Two-way links continue to use existing Outline collection edit permissions.

**Rationale**: UI-only read-only state is bypassable through API calls. The policy layer already centralizes document write permission and is the correct enforcement point.

**Alternatives considered**: Disable only editor controls (API writes remain possible); change collection membership permissions (would alter existing access rules beyond the sync direction).

## Resolved technical unknowns

- **Repository transport**: Git Smart HTTP over HTTPS using native Git subprocess operations; runtime Git availability is a deployment prerequisite to verify.
- **Provider coverage**: GitHub, GitLab, Gitea, and other servers supporting the required Git Smart HTTP operations; provider adapters handle notification signatures.
- **Secret persistence**: encrypted model fields; canonical remote URL is stored without userinfo.
- **Private-network policy**: a scoped, redirect-safe HTTPS egress proxy pins private unicast destinations for Git workers while rejecting unsafe address classes.
- **Document identity**: validated `outline_id` front matter plus a dedicated per-file mapping and last blob checkpoint.
- **Ordering and retry**: per-link serialized Bull work reconciles the selected branch’s canonical current state.
- **Public contract**: Outline RPC routes for management/status and a public provider notification endpoint. No new standalone REST service is required.
