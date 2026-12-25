# Phase 0 research

Decisions below are planning assumptions based on the checkout. Provider compatibility requires fixture and live validation before beta.

## Repository transport

**Decision** — Use typed server adapters for provider metadata, permission checks, comparisons and attribution. Use HTTPS Git smart transport for portable object reads and atomic expected-old-ref pushes where REST cannot guarantee them. Evaluate and pin a maintained Node Git protocol dependency with injectable HTTP against all four fixtures before adoption. Other requires smart HTTPS and a non-mutating capability check (see [contract](contracts/git.md)).

**Rationale** — A branch permission lookup plus receive-pack discovery can test advertised access without changing files. Neither guarantees a later push under changing branch rules. Fail closed on inconclusive rights. Support read-only deploy tokens via upload-pack even without API access.

**Alternatives considered** — A shell clone per run downloads unrelated history and bypasses Outline network controls. Unconditional per-file REST writes risk partial moves. Never probe by creating a test commit.

## Content and trust

**Decision** — Reuse OKFHelper v0.2 conventions and js-yaml with a bounded, single mapping and JSON schema. Keep the first resource stable across title changes. Omit generated actor email from exported metadata. Accept provider-confirmed author identity only when tied to the commit and verified email, otherwise retain owner credit.

**Rationale** — OKFHelper.frontmatter currently derives resource from document.path and generated.by from the actor. Separate these choices for Git without changing ZIP exports. MarkdownAPIImportTask demonstrates conversion but OKFAPIImportTask is a one-time import without persistent identity.

**Alternatives considered** — Filename identity loses history. Raw commit email cannot establish membership. Executing as the credited user would make viewer contributions fail.

## Scheduling and recovery

**Decision** — Use PostgreSQL for pending work and checkpoints, Bull BaseTask for wakeups and a periodic repair scan. Serialize both directions per link. Schedule the first flush at five seconds from the first durable edit, respecting the previous commit plus 60 seconds. Never slide the deadline for later edits.

**Rationale** — A resettable debounce starves active editors. Queue deduplication alone cannot recover a crash after remote success. Persist an intended commit before sending it.

**Alternatives considered** — Immediate commits break grouping. Strict rolling spacing and delivery within 60 seconds can conflict for an edit immediately after a commit with nonzero network delay. Prepare ahead of the next allowed send, measure from the original edit, retain spacing and report any miss against SC-001.

## Network and lifecycle

**Decision** — Use server/utils/fetch.ts for every transport including Git pack traffic. Respect ALLOWED_PRIVATE_IP_ADDRESSES, trusted TLS and deployment proxy policy. No host registration table. Reject redirects, scope credentials to the selected repository and its trusted provider API route. Use Encrypted model fields and exclude request inputs from tracing.

**Rationale** — Private reachability depends on operator policy. A public webhook URL cannot establish authority. Recheck link generation and current policy at execution and immediately before each side effect.

**Alternatives considered** — Blanket private-network access defeats deployment controls. Queue cancellation alone cannot stop running jobs. Abort active requests on revocation and reconcile uncertain results on recovery. A push already accepted by Git cannot be recalled.
