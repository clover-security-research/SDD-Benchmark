# Research | Git-Backed Collections

## Repository transport and provider boundaries

**Decision** — Use server-side smart HTTPS Git transport through an isolated, bounded Git worker using the system Git executable, with provider adapters for webhook verification and any independently verified author metadata. Build and verify Git availability in supported worker images. Pass arguments directly and route all remote HTTP through a destination-enforcing egress boundary. Resolve the configured branch to a trusted commit, fetch into an isolated temporary repository, inspect trees and blobs without checking out or executing repository content, and push a descendant of the observed tip with an expected-head lease. Reconcile on lease rejection. Probe read access and report write checks separately from branch protection when the server cannot attest write capability without a mutation. A two-way link requires positive write authorization evidence from the provider or a non-mutating authenticated Git receive-pack probe. Report actual branch restrictions on push.

**Rationale** — A common protocol covers compatible hosts and gives one commit/tree and compare-and-swap model. Webhooks are signals and can arrive out of order. Verify provider-specific notification formats against upstream docs during implementation and cover them with request fixtures. Use provider-proven author identity bound to a workspace account plus document edit permission when available. Otherwise credit the owner as the actor and attach the Git author's display name as source metadata.

**Alternatives considered** — Provider REST APIs for every read and write would duplicate reconciliation and leave generic hosts without coverage. Trusting the webhook's old and new commits or a bare commit email would let untrusted input determine the sync cursor or Outline actor.

## Egress and credentials

**Decision** — Allow public HTTPS destinations subject to address validation. Require workspace-admin approval for exact private Git origins and approved address ranges. Resolve and validate at connection time, connect only to a validated address, retain hostname and TLS verification, and repeat the checks on redirects. Pass credentials only to the configured origin and only on repository requests. Use the same policy for image downloads with separate size, time, and redirect budgets. Keep Git helpers, inherited proxy settings, hooks, submodules, and LFS disabled. Use ephemeral credential injection and discard temporary repositories after each run. Reuse the model encryption convention in `server/models/decorators/Encrypted.ts` and map upstream failures to a finite set of diagnostic codes.

**Rationale** — Workspace approval enables reachable private hosts while bounding the service's network access. A structured credential-free origin also supports public provenance.

**Alternatives considered** — DNS validation at save time alone leaves subsequent requests unchecked. Allowing arbitrary Git URLs or using a single shared token widens credential exposure.

## Ordering, retries, and cancellation

**Decision** — Keep committed state in PostgreSQL and run Git I/O in the existing Bull worker infrastructure. Use a renewable per-link Redis lock for work serialization and a persisted generation plus database fences for authority. Persist scheduling intent in the same transaction as the triggering event, dispatch after commit, and recover missed dispatches with a periodic sweep. Lock and recheck current workspace, link and owner authority around commit points. A bounded push shares the lifecycle mutation fence so disable, unlink, or takeover cannot acknowledge completion while an old push is still in flight. Record push intent with parent and candidate commit before attempting it, then reconcile ambiguous results from trusted Git state.

**Rationale** — Queue delivery and Git acknowledgments can repeat or fail independently. The cursor, mapping and processed intents make retries safe across process failure. Fences protect both local writes and the remote side effect.

**Alternatives considered** — Redis locking alone cannot fence a worker that stalls past its lease. Holding transactions across imports or network reads would delay ordinary application requests.

## Document identity, paths, and concurrent edits

**Decision** — Use the existing editor Markdown conversion and document commands. Generate canonical resource URLs and validate them against the linked collection and mappings. Resolve the final tree and validate all identity claims before changing any affected documents. Use stable paths with deterministic collision disambiguation, folder nesting via `index.md` and managed folder parent documents where a folder lacks an index. Keep per-file last-common blobs independently from the inbound cursor. Compare the live Outline revision and Git blob against the last common version before overwriting either side. For simultaneous edits on two-way links, preserve the Outline snapshot for conflict export before applying Git's version. Preserve an unmatched or concurrently edited Outline document when its remote path cannot be safely reconciled. Surface a scoped diagnostic and retain retry state.

**Rationale** — Existing commands preserve ACLs, collaborative state and events. Distinct cursors and version anchors let a link advance past invalid files without forgetting failed work or overwriting pending edits.

**Alternatives considered** — Reimporting whole collections would discard continuity. Path-only matching would mistake identity-preserving renames for removals and additions.

## Rollout

**Decision** — Use an operator-controlled design-partner eligibility gate during beta, layered over a workspace admin setting that defaults to enabled for existing and new workspaces at GA. Put sync in core collection flows and keep provider-specific logic scoped to sync.

**Rationale** — Collection policies, public sharing, and document mutation paths must behave consistently across hosted and self-hosted deployments.

**Alternatives considered** — Reusing existing unfurl handlers would couple their independent authentication and event behavior to collection sync.
