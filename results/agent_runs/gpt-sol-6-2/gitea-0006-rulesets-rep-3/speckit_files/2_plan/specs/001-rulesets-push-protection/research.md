# Phase 0 Research

## Policy composition and ref entry points

**Decision** — Compose inherited and repository rulesets additively with existing branch and tag protection. Default both scopes to Evaluate. Use explicit exact, wildcard, default-branch and all selectors. Wildcards match the full case-sensitive name, with `*` confined to one path segment and `**` spanning segments. Exclusions win.

**Rationale** — GitHub layers matching rulesets and existing protection, and supports Evaluate and Insights as rollout tools. In this checkout, `routers/private/hook_pre_receive.go` can evaluate quarantined objects using its Git environment. Pushes from `services/repository/files/temp_repo.go` and `services/pull/merge.go` reach that hook. Run the same policy service before direct ref writes in `services/repository/branch.go` and `services/release/release.go`, including both sides of a branch rename. Inventory remaining direct user-driven writes before wiring adapters. Rework early legacy denials enough to capture every applicable evaluation for authorized attempts. Treat merge-widget probes as read-only, with authoritative evaluation for actual attempts and an exact head/base check at mutation.

**Alternatives considered** — Materializing policies per repository introduces drift. Endpoint-only enforcement misses direct Git pushes, and hook-only enforcement misses direct ref mutations. [GitHub ruleset layering](https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/managing-rulesets/about-rulesets) · [GitLab push rules](https://docs.gitlab.com/user/project/repository/push_rules/)

## Commit traversal, scanning and identity

**Decision** — For existing refs use commits reachable from new and absent from old, including forced updates. For new refs exclude commits reachable from pre-push repository refs. Enumerate each commit’s added text against its first parent or the empty tree at a root. Use full object IDs, peeled tag targets when commits exist, and no commit scan on deletion. Limit text blobs to 1,000,000 bytes, reuse object/diff work across refs and policies, and ship 40 enabled built-in detectors across the specified categories with inert fixtures. Compile custom detectors with Go’s bounded-complexity regexp implementation.

**Rationale** — Walking commits catches intermediate additions removed at the tip. First-parent diffs include content introduced into the branch by merges and conflict resolution. GitHub uses different reachability baselines for creation and updates. Reuse signature crypto from `services/asymkey/commit.go`, resolving keys from registered GPG/SSH keys or the instance key independently of the declared email. Reuse trusted hook context for Actions task identity, deploy key/token identity and PR evidence. Resolve Actions bypass to the workflow repository and workflow identifier.

**Alternatives considered** — Final-tree scanning misses intermediate exposure. Existing email-oriented signing trust semantics are insufficient for this rule. Display usernames and client-supplied Git metadata cannot identify bypass actors. [GitHub available rules](https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/managing-rulesets/available-rules-for-rulesets)

## Bypass, persistence and visibility

**Decision** — Use XORM models and conditional updates, encrypted restricted values using the existing `modules/secret` convention, and one shared authorization and validation layer. For scoped rule limits use a transactional update/lock on the owning row with semantics supported on all configured databases. Use stable IDs in history and key delegated grants by the spec’s exact scope. Treat reasons and comments as potentially sensitive input and sanitize them before persistence or notification.

**Rationale** — `models/db` provides transaction propagation, `models/organization` supplies owner and team membership, and `models/perm/access` supplies repository permissions. Apply repository visibility and retention before Insights counts and pagination. Use existing notification and mail services, cron, metrics and audit. Preserve decision history while enforcing grant expiry at read time.

**Alternatives considered** — A read-then-write review decision races. Embedding credentials in evaluation JSON or putting them behind listing-only UI masking exposes them through APIs and diagnostics.

## External check trust and delivery

**Decision** — Enqueue durable revisioned runs from accepted ref changes and matching PR updates. Sign the outbound JSON with the write-only shared secret. Publish results with existing commit-status services and verify required external results from the authoritative run table. Use the base repository configuration for PRs, including forks. Pending remains nonpassing until a later run produces a result.

**Rationale** — GitLab binds external results to the current head. Gitea’s `services/notify`, `services/pull/commit_status.go`, `services/repository/commitstatus` and `services/webhook/deliver.go` provide event, status and durable delivery patterns. Preserve the original old/new ref IDs in push events. Bind authorization to an organization-approved check revision at merge time. Use `modules/egress` webhook outbound policy and dial-time address validation on every hop, with the operator proxy policy and explicit origin grants. Do not forward a request through a proxy that cannot enforce the applicable destination policy for proxy-resolved targets.

**Alternatives considered** — Blocking Git on remote HTTP adds network latency and cannot implement post-acceptance dispatch. A generic status name is spoofable. A callback protocol would introduce additional authentication and replay state without being required by the spec. [GitLab external checks](https://docs.gitlab.com/user/project/merge_requests/status_checks/) · [GitLab outbound filtering](https://docs.gitlab.com/security/webhooks/)
