# Research: Git-Backed Collections

## Decision: use a provider-neutral Git smart HTTP adapter

Implement a server-only `GitRepository` adapter around `isomorphic-git` for fetch, branch/head lookup, tree and blob reads, diff discovery, commit creation, and push. Keep GitHub, GitLab, Gitea, and Other connection settings and webhook parsing outside this adapter. The existing dependency set has no Git client, and a native CLI dependency would add a host binary requirement. The upstream project describes its client as pure JavaScript and supports reading/writing repositories and fetching/pushing remotes; this fits Outline's Node workers and the generic server requirement ([project overview](https://isomorphic-git.org/en/), [upstream README](https://github.com/isomorphic-git/isomorphic-git)).

**Rationale**: A generic smart HTTP client supports compatible self-hosted remotes without implementing separate provider REST APIs. A narrow adapter isolates the new dependency and allows implementation-time compatibility and performance checks. Use a temporary per-run repository directory with strict object/file limits and cleanup; do not retain a full working clone as application state.

**Alternatives considered**: Shelling out to `git` was rejected because the deployment would have to guarantee a native Git executable. Provider REST APIs were rejected as the sole transport because they do not cover arbitrary Git servers. Direct Git protocol implementation was rejected as unnecessary protocol work.

## Decision: use three durable records and serialize work by link

Create `GitLink`, `GitSyncRun`, and `GitDocumentLink` Sequelize models. `GitLink` is unique per active collection and owns repository configuration and encrypted credentials. Each accepted inbound event or scheduled outbound change creates a durable ordered `GitSyncRun`; provider delivery identifiers are idempotency keys. `GitDocumentLink` maps one Outline document to one repository path and stores the last common repository blob/commit and Outline revision used for conflict detection. Workers serialize runs per link with a database lock and process only the oldest pending sequence. Enqueue after commit; failed runs remain visible and do not advance the successful base.

**Rationale**: Bull task state alone is not a suitable source for user-visible history, durable ordering, webhook deduplication, or two-sided conflict comparison. Existing Outline async work uses Bull `BaseTask` and DB-backed models; transactions, migrations, and post-commit scheduling are established conventions (`server/queues/tasks/base/BaseTask.ts`, `server/queues/index.ts`, `server/storage/transaction.ts`).

**Alternatives considered**: Store only the latest commit on the collection was rejected because it loses path identity, per-document base state, ordering, and run history. Put unbounded run history and mappings in JSONB on one row was rejected because runs and mappings need uniqueness, independent lifecycle, and indexed queries.

## Decision: reuse OKF and document commands for content changes

Reuse and extend `server/models/helpers/OKFHelper.ts` and the existing Markdown/OKF import/export conversion path. Front matter supplies title; folder paths supply hierarchy; `index.md` becomes its folder's parent document. Match a valid Outline `resource` reference by its stable document URL identifier and persist the resulting `GitDocumentLink`. Apply inbound updates, moves, and removals through existing document commands and model save/context paths so identity, revisions, activities, notifications, and websocket events are preserved.

**Rationale**: Outline already exports OKF with YAML front matter and a canonical document `resource` URL. Its Markdown import, document creator/updater/mover, ProseMirror helpers, and attachment helpers provide existing conversion and persistence behavior (`server/models/helpers/OKFHelper.ts`, `server/queues/tasks/ExportDocumentTreeTask.ts`, `server/queues/tasks/MarkdownAPIImportTask.ts`, `server/commands/documentImporter.ts`, `server/commands/documentCreator.ts`, `server/commands/documentUpdater.ts`, `server/commands/documentMover.ts`). Git's commit and path semantics require an incremental sync command rather than reusing the archive-oriented import task.

**Alternatives considered**: Treat each push as a new import was rejected because it cannot preserve document identity/history on moves or safely detect deletions and conflicts. Store an unrelated resource format was rejected because it would diverge from existing OKF bundles.

## Decision: verify provider notifications using raw bodies and provider-specific rules

Read the raw body before parsing and validate signatures/secrets before queueing a run. GitHub uses the `X-Hub-Signature-256` HMAC-SHA256 header; compare in constant time as recommended in GitHub's documentation ([GitHub delivery validation](https://docs.github.com/en/webhooks/using-webhooks/validating-webhook-deliveries)). Gitea signs the raw body with HMAC-SHA256 and sends `X-Gitea-Signature` (also supports the GitHub-compatible SHA-256 header; [Gitea webhook delivery headers and validation](https://docs.gitea.com/1.27/usage/repository/webhooks/)). GitLab can send a signing-token HMAC in `webhook-signature`, `webhook-id`, and `webhook-timestamp`; support its configured `X-Gitlab-Token` secret-token mode for older instances and validate timestamps when present ([GitLab delivery headers](https://docs.gitlab.com/user/project/integrations/webhooks/)). Other accepts a generic JSON post-receive payload only when its unguessable link URL token matches; require a selected-branch ref and before/after commits when supplied.

**Rationale**: Provider event formats and signature headers differ. Mount a dedicated raw-body receiver before the application catch-all in `server/routes/index.ts`; do not pass the delivery through authenticated RPC parsing or session CSRF. No payload is trusted until authentication, shape, repository/ref, and commit checks pass. Redact the opaque URL token from request tracing and access logs.

**Alternatives considered**: Authenticate by source IP was rejected because provider egress IP ranges can change and self-hosted providers do not share a fixed range. Parsing JSON before signature checks was rejected because it changes the bytes covered by signatures. Accepting unsigned generic requests was rejected; the per-link random URL token is required.

## Decision: encrypt repository access tokens and webhook secrets

Store normalized repository URL separately from the supplied credential. If a token is embedded in the submitted URL, extract it, remove it from the stored/displayed URL, and save it in an encrypted BLOB field using the existing `@Encrypted` decorator. Apply the same encryption to webhook secrets. Presenters expose only whether a credential is configured, a safe repository URL, webhook URL, sync state, and sanitized diagnostics.

**Rationale**: Existing `IntegrationAuthentication` and `WebhookSubscription` use `@Encrypted` fields. `Integration.presentSettings` and presenters use allowlisted projections (`server/models/decorators/Encrypted.ts`, `server/models/IntegrationAuthentication.ts`, `server/models/WebhookSubscription.ts`, `server/presenters/collection.ts`).

**Alternatives considered**: Plaintext JSON settings were rejected because they can be included in accidental serialization and logs. Environment-only credentials were rejected because a collection manager supplies repository-specific credentials at runtime.

## Decision: use a team preference, collection policies, and a safe public projection

Add a `TeamPreference` entry for Git sync, defaulting to enabled, and expose the toggle in workspace security settings. Add collection management abilities for link actions and gate link creation/update on the preference; inspection and unlink remain possible when disabled. From Git only adds to the collection writeability predicate and applies in server authorization, not just editor UI. Extend the collection presenter and public-share presenter path with an explicit safe projection of repository, branch, last successful commit/time, and source link.

**Rationale**: Preferences flow through `shared/types/team.ts`, `shared/constants.ts`, `server/routes/api/teams/schema.ts`, `teamUpdater`, and `app/scenes/Settings/Security.tsx`. Collection permissions are centralized in `server/policies/collection.ts`. Authenticated and public collection data are formatted by `server/presenters/collection.ts` and share loaders; those are appropriate places to allowlist metadata.

**Alternatives considered**: A client-only setting was rejected because callers can invoke RPC directly. A global deployment environment flag was rejected because the requirement is workspace-specific. Hiding public status was rejected because the spec requires it on public collection shares; secret-bearing values remain excluded.

## Decision: explicitly constrain remote access and untrusted content

Allow HTTPS repository hosts on public or RFC1918 private networks as required by the spec, while rejecting malformed URLs, non-HTTPS schemes, URL credentials after extraction, loopback and link-local destinations, known cloud metadata addresses, and redirects that fail the same checks. Resolve/validate redirect targets and avoid forwarding credentials across origins. Bound request/response bytes, Git object and tree counts, file sizes, external image downloads, path depth, and diagnostic excerpts. Resolve relative images from the exact imported commit and reject path traversal. Sanitize URL credentials, tokens, webhook secrets, and sensitive response headers before logs or run records.

**Rationale**: Repository URLs and content are user-controlled and this feature intentionally makes outbound requests to user-selected hosts. Blocking every private address would violate the supported self-hosted use case; allowing unbounded redirects or metadata endpoints would expose server-local services.

**Alternatives considered**: Relying only on generic URL parsing was rejected because it does not prevent redirects, DNS changes, path traversal, or large-body exhaustion. A blanket private-IP denylist was rejected because reachable private Git hosts are an explicit requirement.

## Resolved implementation choices

- Branch filtering is exact against the configured branch. Ignore non-push event types and pushes for other branches.
- For provider payloads, use the advertised commit range; fetch the selected branch head for initial import. Validate that commits belong to the configured remote branch before applying changes.
- A file's matching Outline resource reference updates the existing document. Missing or ambiguous references, malformed Markdown, path collisions, and removals with uncommitted Outline edits fail or create an explicit conflict outcome without silently overwriting content.
- Inbound Git commits from a matching member email are attributed to that member. Otherwise use the link owner as the Outline actor and preserve the Git author name/email separately as Git-origin metadata.
- `From Git only` suppresses outbound jobs and rejects Outline writes through policies. `Two-way` enables both directions.
- Use the repository's normal migrations and add dependency changes only in the implementation step. This planning step creates design artifacts only; it does not add code, dependencies, or tests.
