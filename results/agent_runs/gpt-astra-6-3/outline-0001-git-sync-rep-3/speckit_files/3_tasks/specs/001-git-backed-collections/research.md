# Phase 0 decisions

## Repository access
**Decision.** Use typed provider HTTPS adapters for GitHub, GitLab and Gitea. Support Other through Git smart HTTPS with partial clone support and receive-pack discovery. Use the same Git data path for named hosts when supported. For hosts without filtering use provider tree, blob and atomic commit/ref APIs with explicit expected-head semantics. Qualify each combination before release.

**Rationale.** No Git client is declared. Package Git in runtime images for the generic path. Run a bare, per-link object cache with no checkout, hooks, inherited config, interactive prompts, external helpers or automatic network fetch. Broker Git protocol requests through a dedicated local transport helper over pipes. Only the Node broker holds credentials. Fetch commit/tree metadata with blob filtering, then explicitly request needed objects. Bound pack size, disk, CPU, time and concurrency. Evict caches safely using durable checkpoints. Use read-only branch permission metadata plus receive-pack discovery where available. Generic advertisement proves service access only. Report branch protection uncertainty and handle actual write refusal safely.

**Alternatives considered.** A full clone downloads unrelated blobs. Ordinary clone URLs bypass request controls. A probe commit changes history. Reject incompatible servers early when required capabilities are absent.

## Trust and identity
**Decision.** Derive fixed repository endpoints from normalized HTTPS input. Allow reachable private hosts only on the Git path. Pin approved DNS results through TLS with original hostname verification, bypass re-resolving proxies, reject redirects, mixed unsafe answers, local interfaces, loopback, link-local, unspecified, multicast and metadata destinations including mapped addresses. Restrict requests to repository service operations. Use separate public-only image transport. Apply streaming byte limits before decoding and after decompression.

**Rationale.** server/utils/fetch.ts alone cannot express these two policies. Reuse Encrypted and validateWebhook where compatible. Filter request bodies before tracing. Require trusted provider evidence binding commit and author email plus verified workspace identity evidence. If either is unavailable use owner attribution with a plain-text via Git label. Never infer verification from a Git header or email similarity.

**Alternatives considered.** A blanket private network ban excludes internal installations. Trusting payload identity confuses attribution with authority.

## Content and scheduling
**Decision.** Reuse OKFHelper frontmatter, OKFAPIImportTask parsing patterns and ExportOKFZipTask serialization. Treat index.md as content here. Use PostgreSQL for pending versions and progress, Bull for wakeups and a periodic recovery scan. Freeze the deadline at first edit plus 60 seconds and enforce 60 seconds between successful page commits.

**Rationale.** ZIP import creates new records and cannot preserve page identity. Queue delays and remote writes add time after the fixed window. Measure actual end-to-end SC-001 separately. A strict 60-second outbound maximum cannot be guaranteed with that window. Retain the explicit batching rule and flag any misses for product review.

**Alternatives considered.** Resetting debounce can starve continuous edits. Immediate publication defeats the one-minute aggregation scenario. Queue-only state loses pending content across retries.

## Lifecycle
**Decision.** Store a durable generation per configuration and a separate workspace enablement epoch. On disable freeze pending snapshots. On re-enable revalidate and reconcile before rescheduling. Preserve valid pending content through takeover with fresh authority. Scope changes invalidate old work and detach obsolete mappings without archiving. Keep mapped From Git only protections while paused or disabled until unlink or direction change.

**Rationale.** Permissions can change after enqueue. A remote operation already accepted cannot be recalled. Serialize revocation and final dispatch with the same short authorization fence and reconcile uncertain outcomes before retry.

**Alternatives considered.** Removing jobs alone misses running workers. Reimporting everything after every interruption risks duplicate activity.
