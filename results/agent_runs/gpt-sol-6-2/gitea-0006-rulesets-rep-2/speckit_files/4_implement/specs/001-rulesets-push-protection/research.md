# Research and design decisions

## Scope and matching

**Decision** — Resolve repository-local policy and current owner policy by indexed owner IDs. Match repository short names and case-sensitive short ref names. Use slash-aware globs, with `*` matching one segment and `**` permitting nested segments. Exclusions win. Default empty include lists to all within the selected scope. Resolve `~DEFAULT_BRANCH` at evaluation time and reject it for tags.

**Rationale** — Organization ownership supplies a single policy floor and dynamic matching accommodates renames and default-branch changes. GitHub documents cumulative inherited rules and slash-aware matching. [GitHub organization rulesets](https://docs.github.com/en/organizations/managing-organization-settings/creating-rulesets-for-repositories-in-your-organization)

**Alternatives considered** — Copying organization policy into each repository adds fan-out and synchronization. Repository overrides conflict with the inherited floor.

## Enforcement and evidence

**Decision** — Evaluate each applicable policy on each proposed ref before publication. Use authenticated provenance and explicit server-owned merge context, including reviewed head and final proposed tip. Derive introduced commits with Git reachability and reuse work per update. Scan destination text blobs up to 1 MiB and evaluate newly added lines including intermediate commits. For merge commits scan lines added relative to every parent, with newly introduced parent commits evaluated independently. Peel annotated tags for commit traversal and use raw tag object IDs for force detection. Scan root commits against an empty tree. Use stable pattern IDs for the initial 40 built-ins across the specified families, curated against synthetic positive and negative samples. Compile custom expressions at save and limit expression length and count. Keep match bytes encrypted and restrict reveal with fresh authorization.

**Rationale** — A final-tree scan loses findings removed by later commits. A single policy decision path keeps behavior consistent. Keeping secret bytes out of general evidence prevents accidental disclosure across API, logs and templates.

**Alternatives considered** — Post-receive scanning cannot block ref movement. Rendering raw diffs in findings broadens exposure. Existing author-oriented signature presentation cannot serve as the rule verdict unless the signer is resolved from a trusted key independently of commit email.

## Bypass

**Decision** — Match configured actors from server-authenticated user, team/role, deploy or automatic Actions identity. Record one granting actor or approved request per evaluation. Accept branch-push requests only from the original actor and only for a blocking policy with eligible reviewer teams. Deduplicate requests by rejection and rule set. Check current reviewer membership and repository read permission at decision and reveal time. Use a conditional update on pending and unexpired requests. Use current time at eligibility checks and materialize expiry through cleanup.

**Rationale** — Rewrite-safe scope follows the contributor and protected branch. Seven-day pending expiry aligns with delegated bypass precedent. [GitHub delegated bypass](https://docs.github.com/en/code-security/concepts/secret-security/delegated-bypass)

**Alternatives considered** — SHA-bound approvals break rebased retries. Unconditional reviewer updates permit later decisions to overwrite the first.

## External checks

**Decision** — Queue a signed JSON POST on accepted updates and PR head events. Accept typed success, failure and pending replies. Poll pending with bounded delayed deliveries and treat exhaustion as failure. Tie authorization to a live registration and current PR event generation, with standalone push results tracked separately. Project a reserved commit-status context for display. Reuse policy-controlled HTTP transport and configured proxy, limiting redirects to five within the original approved origin with outbound validation on each hop. Apply the configured timeout to each delivery, count initial delivery plus up to three delayed retries, and sanitize and bound visible diagnostics.

**Rationale** — GitLab documents project-specific checks and exact-head protection. Gitea's dedicated result ownership distinguishes external check success from ordinary commit statuses. Operator policy controls network reachability. [GitLab external status checks](https://docs.gitlab.com/user/project/merge_requests/status_checks/) · [GitLab outbound filtering](https://docs.gitlab.com/security/webhooks/)

**Alternatives considered** — Synchronous checks would couple push latency to external service availability. A status context string alone cannot prove check provenance. A callback API would introduce another authentication surface.

## Operations and measurement

**Decision** — Default the instance feature and built-ins to enabled, check timeout to 10s, Insights retention to 180 days and owner limit to 75. Enforce the count with serialized owner mutations across workers using existing locking and transaction patterns. Retain redacted evaluation and bypass metadata for Insights, encrypted evidence only while the finding is retained, and audit events on their own policy. Use bounded metric labels and histograms for decision time and check latency. Count each blocked branch push as resolved at its first accepted corrected or bypassed retry by the same actor, repository, branch and ruleset within seven days.

**Rationale** — Empty policy tables preserve upgrade behavior. Stable bounded labels support operational measurements without exposing repository or actor IDs in metrics.

**Alternatives considered** — Seeding policy on upgrades changes behavior. Using Insights for audit retention would couple independently configured lifecycles.


## Repository integration anchors

- `cmd/hook.go` chunks pre-receive refs and `routers/private/hook_pre_receive.go` exits on the first ref error. Collect ruleset decisions across chunks with a server-controlled push identifier and reject before Git publishes any ref. Retain legacy authorization and protection results. Use the quarantine-aware environment and evaluate even when legacy protection has no match.
- `services/repository/files/temp_repo.go` and `services/pull/merge.go` push via Git. Carry the captured reviewed head from the merge flow and validate its binding to the repository, base ref and proposed commit. Cover direct deletion and rename in `services/repository/branch.go` and tag creation/deletion in `services/release/release.go`. Evaluate rename as paired deletion and creation.
- Reuse signature primitives in `services/asymkey/commit.go`, encryption in `modules/secret`, and authenticated deploy and Actions provenance from `routers/private/serv.go` and `models/user`. Use dedicated bounded Git traversal because the display diff parser truncates output.
- Use accepted push and PR open/synchronization events in `services/notify`; persist runs before dispatch and recover undelivered rows. A run is superseded when the PR event generation or registration changes. Reuse `modules/egress` policy transport, including destination validation when proxying, and `services/webhook/deliver.go` signing conventions. Use body-preserving redirects.
- Extend `models/activities/notification.go` for request links, use `services/audit/scoped.go` for audit events and `services/cron` for retention.
