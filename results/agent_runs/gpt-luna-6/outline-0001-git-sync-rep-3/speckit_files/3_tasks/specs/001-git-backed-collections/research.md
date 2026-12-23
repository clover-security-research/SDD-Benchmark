# Research: Git-Backed Collections

## Repository Findings

- Outline stores server models in `server/models/`, migrations in `server/migrations/`, action-style API routes and Zod schemas in `server/routes/api/<namespace>/`, queue jobs in `server/queues/tasks/`, presenters in `server/presenters/`, and client models/stores under `app/models/` and `app/stores/`.
- `server/models/decorators/Encrypted.ts` provides the existing at-rest secret mechanism. `IntegrationAuthentication`, `WebhookSubscription`, and OAuth models use encrypted BLOB columns. Git credentials belong in dedicated encrypted fields and must be omitted from public presenters and errors.
- `server/queues/tasks/base/BaseTask.ts` uses Bull with retry/backoff, stable job IDs, and `scheduleOptional`; use it for long-running imports and outbound pushes. Use `afterCommit` for queue scheduling that depends on committed DB state. Existing debounced document events provide a pattern, but Git sync needs keys scoped by link and document.
- OKF bundle import uses `OKFImportsProcessor`, `MarkdownImportsProcessor`, `MarkdownAPIImportTask`, and `APIImportTask`. That pipeline creates collections from archives and is not suitable for reconciling repeated changes into one existing collection. Reuse its document conversion and attachment helpers while implementing a dedicated path-indexed reconciler.
- `server/models/helpers/OKFHelper.ts` writes OKF front matter, including the canonical `resource` URL. `DocumentConverter` parses Markdown but does not persist the OKF resource association. Git sync needs a typed OKF metadata parser and stable identity lookup based on validated resource URLs.
- Use document creation/update commands, `Document.saveWithCtx`, collaboration state helpers, and `documentMover`; use `Document.archiveWithCtx` for removals. Avoid direct content/state/tree SQL updates because they bypass revisions, model events, notifications, and live collaboration updates.
- `MarkdownAPIImportTask` and `documentImporter` provide attachment workflows. Git sync must add revision-pinned relative-image retrieval and bounded reads; it can reuse attachment creation and Markdown replacement utilities.
- Workspace preferences are defined in `shared/types/team.ts` and persisted through the `Team` model. Add a Git-sync preference with a default of true and gate link creation and worker execution whenever it is false. Team plan entitlements are not the requested administrator toggle.
- Metrics use `server/logging/Metrics.ts`. Record bounded-cardinality provider/direction/result tags and run/latency/file-count measures without identifiers or secrets.
- Existing Git dependencies are centered on Octokit. There is no Git-backed document sync package or generic contents client; existing GitHub/GitLab/Gitea embed and OAuth support is not a repository synchronization abstraction.
- `.specify/memory/constitution.md` is the untouched template, not an adopted constitution. No additional constitutional design gates are available.

## Decisions

### Provider Integration

**Decision**: Define a narrow `GitRepositoryProvider` interface for connection test, branch/ref lookup, recursive or paginated tree listing, revision-pinned file reads, commit comparison, and branch writes. Implement adapters for GitHub, GitLab, and Gitea/Forgejo, and use the compatible Contents/commit API surface for other supported servers. Keep provider webhook header/payload parsing separate from repository operations. Use HTTPS APIs and existing dependencies where available; do not shell out to a local Git executable.

**Rationale**: Provider REST APIs integrate with Outline's existing Node service and avoid command execution, checkout lifecycle, local disk cleanup, and repository credential leakage risks. A shared interface lets reconciliation logic stay provider-independent. Existing Octokit support can be reused for GitHub; GitLab and Gitea can use typed `fetch` wrappers without adding dependency churn.

**Alternatives considered**: A local `git` subprocess would provide universal Git compatibility but requires safe process construction, checkout isolation, disk management, and server executable availability. One provider's SDK would not meet the multi-provider requirement. The phrase “compatible Git server” is interpreted as a server exposing a supported GitHub/GitLab/Gitea-compatible repository API, not arbitrary Git protocol access.

### Outbound Repository URL Safety

**Decision**: Accept HTTPS repository URLs only, normalize and store the credential-free URL, and reject embedded credentials after extracting them into the encrypted token field. Validate the host and every resolved/redirect destination before connecting. Permit private/self-hosted endpoints only through an explicit deployment host allowlist; reject loopback, link-local, and metadata-service destinations by default. Do not forward credentials across hosts or redirects.

**Rationale**: The repository URL is user-controlled and used by a server-side HTTP client, creating SSRF and credential-forwarding risks. Explicit private-host configuration supports self-hosted installations without allowing arbitrary workspace members to probe internal services.

**Alternatives considered**: Trusting any HTTPS URL would be simpler but would expose internal network targets. Blocking all private destinations would make common self-hosted deployments impossible. An administrator-controlled allowlist keeps that capability deliberate.

### Persistence and Identity

**Decision**: Add `GitLink` (one per collection), `GitLinkFile` (one per current repository Markdown path), and `GitSyncRun`. Persist the last observed commit and per-file blob/base commit, path, resource URL, document ID, and last sync direction. Parse OKF `resource` metadata and match only a valid canonical Outline document URL in the same collection/team scope. Do not use file path as stable document identity.

**Rationale**: A file mapping is required to detect renames, deletions, and remote edits against the last synchronized base; run records support visible diagnostics and latency metrics. A current path is mutable and cannot preserve document history by itself.

**Alternatives considered**: Storing mappings and run history in JSON on the Collection row would make querying, locking, retention, indexes, and concurrent updates fragile. Using existing Import/ImportTask records would conflate repeat synchronization with one-time user imports and would not model provider revisions or outbound commits.

### Inbound Reconciliation and Ordering

**Decision**: Webhook handlers verify provider authenticity, persist a run, enqueue, and return immediately. Workers acquire a per-link lock, verify that the feature and link remain enabled, fetch the configured branch's current head, and reconcile from the persisted cursor to that head. Coalesce redundant notifications and never apply an older head over a newer cursor. Build and validate the full relevant tree/file delta before mutating Outline; persist path/document changes and cursor together. Use provider commit comparisons for removals and rename detection where available; reconcile by `resource` when a rename is represented as delete/add.

**Rationale**: Notifications can be duplicated, delayed, or delivered out of order. Refreshing the latest configured ref under a per-link lock makes the visible collection converge to branch state and avoids a stale task overwriting a later update. Staging protects against incomplete provider responses and partial imports.

**Alternatives considered**: Processing raw webhook payloads synchronously risks provider timeouts and partial collection writes. Applying one job per push in arrival order allows duplicate or stale updates. A separate clone-and-pull workspace introduces persistent checkout and cleanup complexity.

### Document Mutation and Attribution

**Decision**: Convert incoming OKF Markdown into Outline document content using existing converters and commands. Resolve a Git commit author by exact case-insensitive email match within the workspace; otherwise attribute the mutation to the link owner and retain the Git author name in source metadata/activity. Reuse document mover/archive flows for path changes/removals, preserve Yjs state and generate normal revision/activity events, and ensure active clients receive the standard collaboration updates. Interpret each configured folder's `index.md` as its folder's parent document per the feature spec, independently of archive-root index semantics.

**Rationale**: Existing mutation paths maintain histories, comments, references, collection tree caches, and real-time updates. Stable resource URLs preserve identity; folder paths determine nesting. OKF `resource` is already the canonical export convention.

**Alternatives considered**: Direct SQL or bulk model updates are faster to prototype but bypass Outline event, revision, and collaboration behavior. Reusing the ZIP bootstrap's root index handling would not satisfy the feature's folder-parent `index.md` rule.

### Outbound Writes, Debounce, and Conflicts

**Decision**: On eligible Outline create/publish/edit/move events, enqueue an optional delayed Bull task keyed by link and document; debounce for 60 seconds by default. At execution, serialize by link, load current branch/file state, and compare the remote blob/base commit against `GitLinkFile`. Commit current OKF output with the editor as Git author and Outline as committer when the base is unchanged. If the remote has advanced, preserve it and commit Outline output as a deterministic sibling conflict copy, then mark the document/link status and create visible conflict activity. Ignore outbound events for From-Git-only links.

**Rationale**: The debounce matches the product requirement while Bull provides retry and coalescing behavior. A base comparison prevents overwriting a Git edit. Stable conflict paths and run linkage make retries idempotent and auditable.

**Alternatives considered**: Pushing every keystroke creates excessive commits and API traffic. Force-writing or blindly retrying a stale SHA loses Git content. Storing the entire remote base file in a sync row is unnecessary when Git blob IDs and commit cursors provide an immutable comparison point.

### Workspace Setting, Permissions, and Secrets

**Decision**: Add an enabled-by-default `TeamPreference` for Git synchronization and expose it only to workspace administrators. Check it on link create/test where appropriate and again before workers apply work. Add collection-management policy checks for create, test, update, take over, and unlink. Store access token and webhook verification secret in encrypted BLOB columns; never include them in reader presenters, errors, logs, metrics, or run detail. Unlink stops/invalidates queued work and leaves Outline documents intact.

**Rationale**: This matches existing workspace preference, authorization, encrypted-field, and management patterns. Worker-side checks cover jobs that were queued before a setting was disabled or a link was removed.

**Alternatives considered**: A global environment flag would not support per-workspace administrators. Keeping credentials in JSON preferences or presenting model fields would make redaction and access boundaries difficult to guarantee.

### Webhook and API Contracts

**Decision**: Use Outline's action-style authenticated API namespace (`gitLinks.*`) for manager operations and a separate unauthenticated route under `/webhooks/git/:gitLinkId` for signed provider callbacks. Return only a run identifier/status from the webhook after validation and enqueue. Document the request/response and provider-header contracts in `contracts/git-sync-api.md`.

**Rationale**: This mirrors current API routing while allowing providers to call a webhook without an Outline session. Signature checks occur before accepting a run; public status is separately presenter-controlled.

**Alternatives considered**: Exposing the webhook through authenticated RPC cannot be called by Git providers. A webhook URL that relies only on its obscurity is insufficient authentication.

## Resolved Specification Decisions

- “Other compatible Git server” means an HTTPS provider API compatible with one of the implemented repository adapters; generic post-receive notifications can trigger a fresh head reconciliation but do not imply arbitrary Git-protocol support.
- A link may keep working when its owner is suspended or removed from the workspace because the link and encrypted credentials are owned by the link record. A manager takeover updates the recorded attribution owner; it does not transfer or expose the repository token.
- From Git only is enforced in both UI and server mutation paths for linked documents, while normal collection and document read permissions remain unchanged.
- Disabling the workspace preference blocks new links and pauses queued/new inbound and outbound activity. Existing links, mapping rows, run history, and Outline documents remain stored; re-enabling permits subsequent reconciliation.
- Relative images are resolved from the document's exact Git commit tree. Absolute external images are fetched into Outline attachments using bounded downloads and the same outbound URL safety policy.
- Deletions archive documents through Outline's archive flow; they do not destroy revisions or dependent references.

