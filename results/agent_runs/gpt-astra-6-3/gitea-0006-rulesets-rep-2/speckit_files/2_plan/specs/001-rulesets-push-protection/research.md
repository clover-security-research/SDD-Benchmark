# Phase 0 research

## Composition and targeting

**Decision** Use cumulative independent policies and live name matching with modules/glob. Resolve the default branch at evaluation. Default both scopes to Evaluate as a safe rollout choice.

**Rationale** [GitHub rulesets](https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/managing-rulesets/about-rulesets) demonstrate layering and reader visibility. [GitLab protected branches](https://docs.gitlab.com/user/project/repository/branches/protected/) illustrate how overlapping permissions can yield a more permissive result. FR-004 requires every Active constraint to hold.

**Alternatives considered** Gitea's protected_branch_list.go first-match ordering loses constraints. Materialized repository lists can miss transfers or renames.

## Publication boundary

**Decision** Collect outcomes across cmd/hook.go batches and routers/private/hook_pre_receive.go using generateGitEnv. Reject the whole receive on any hard failure. Use the same service before direct ref mutations. Follow hook_verification.go for creation, use proposed tip minus old ancestry for updates.

**Rationale** Quarantined objects disappear on rejection. Symmetric difference also visits dropped commits on force updates. A final tree diff misses secrets removed later.

**Alternatives considered** Post-receive scanning is too late. Transport-specific checks drift. Retain existing protection logic separately.

## Identity and evidence

**Decision** Carry authenticated credential IDs from modules/repository/env.go through private.HookOptions and validate ExtDoerData against current repository, task and key records. Reuse services/asymkey verification primitives with an independent signer result. Use Go regexp over added text and an explicit skipped-file result.

**Rationale** A bot name or commit email cannot prove identity. Existing email-based trust presentation must remain distinct from key verification. Go regexp bounds matching complexity.

**Alternatives considered** Storing diffs for review risks disclosure. Keep only locations and fixed masks. The ranked 40-pattern beta catalog remains an external release input. Use versioned synthetic positive and negative fixtures for each supplied entry and require family coverage before shipping. Do not invent rankings.

## External authority

**Decision** Use immutable service IDs, explicit owner bindings and durable queued delivery. Follow services/webhook/deliver.go for egress and signing and models/secret/secret.go for encryption. Check trusted verdict rows at merge.

**Rationale** services/repository/commitstatus requires an existing commit. Dispatch on accepted pushes and PR head events, including Evaluate in private evidence only. Merge gates concern the PR head, independent of the resulting merge SHA.

**Alternatives considered** A status name alone permits substitution. Synchronous partner retries would hold Git open. Rejected proposals have no published head and produce local evidence only.

## Consistency and operations

**Decision** Serialize additions per owner, use conditional database updates for reviews and deliver notifications after commit. Use UTC database timestamps with exclusive deadlines. Extend services/audit and modules/metrics.

**Rationale** Separate server processes must agree on the winning decision. Lazy deadline checks keep permissions correct between cron runs.

**Alternatives considered** Process locks and expiry jobs alone cannot guarantee these invariants. Avoid new infrastructure by using Gitea's database, queue and cron facilities.
