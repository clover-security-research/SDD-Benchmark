# Research decisions for rulesets and push protection

## Layering and rollout

**Decision.** Treat each matching ruleset as an independent decision on a ref. Evaluate is the default for new organization policies. Choose Evaluate as the initial local mode as well, with explicit activation in settings or REST. Exclusion wins within a target. Resolve ownership, repository name and default branch at evaluation time. Keep branch and tag protection in force.

**Rationale.** An owner can observe a policy across repositories before activation. Per-policy decisions explain which approval count or exception affected the outcome. GitHub also layers applicable rulesets with branch protection and exposes policy to repository readers. [GitHub rulesets](https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/managing-rulesets/about-rulesets)

**Alternatives considered.** Copying organization settings into each repository would make renames, exclusions and later owner edits hard to keep consistent. Selecting a single winning rule would lose attribution.

## Required check timing

**Decision.** Schedule external deliveries on targeted pushes and PR head changes. Evaluate PR requirements against the selected provider identity and the current source head when merging, including queued or automatic merges. Keep the eventual merge commit and the checked source head as separate evidence. Display results as commit statuses.

**Rationale.** Network requests and retries can outlive an individual Git operation. A persisted pending result lets the caller see why merge is blocked. GitLab associates external services with merge requests and ties results to the source head. [GitLab external status checks](https://docs.gitlab.com/user/project/merge_requests/status_checks/)

**Alternatives considered.** Looking up status by display name would accept unrelated results. Holding a database transaction or Git receive operation open through retries would tie up writers.

## Measuring resolution and adoption

**Decision.** Use the first subsequent completed update by the same pusher on the same repository and branch to close an open block once per rejected ruleset evaluation. Classify it as corrected only after a clean evaluation, and as bypassed when the affected ruleset used an exception. Link completion from confirmed ref movement. Use internal reporting over organization and repository counts at the 90-day milestone for SC-001. Include eligible organizations with zero rulesets in the denominator.

**Rationale.** Passing a pre-receive check alone does not establish that Git moved a ref. SC-002 counts resolved blocks once even when a grant is reused.

**Alternatives considered.** Counting attempts or recording a success as soon as a grant is approved would skew the correction rate.

## Ref updates and authenticated actors

- **Decision.** Run the common per-ref evaluator in `routers/private/hook_pre_receive.go` for branches and tags after write authorization and independently of legacy protected-branch lookup. Preserve legacy branch/tag checks and Git receive transaction semantics. Collect decisions across the input batch before returning rejection. Cover direct ref writers such as branch deletion in `services/repository/branch.go` at their final mutation boundary with the expected old object ID. Route web edits, contents writes and PR merges that already push through the hook through that single authoritative evaluation. Bind merge authority to the server-supplied PR, base repository/ref and current source head. Evaluate approvals and required checks against that source head, even if the merge strategy creates a different final commit.
- **Rationale.** The current pre-receive branch path returns early when legacy protection is absent. The private hook options carry the object quarantine environment, PR ID and authenticated extended doer data. Actions tasks and deploy keys already have distinct typed extended identities in `models/user/user_extdata.go`. Resolve their repository and effective write permission, record task/run or deploy-key ID, and carry credential kind from authentication when SSH key and HTTP deploy token must be distinguished.
- **Alternatives considered.** A web-only check misses Git pushes. Post-receive is too late to preserve a protected ref. A display name or account ID alone cannot identify a specific machine credential.

## Commit evidence before a ref moves

- **Decision.** Use quarantine-aware Git commands for the entire walk and diff. For existing refs enumerate commits reachable from the proposed tip excluding the previous tip, including force updates. For creation exclude commits reachable from existing repository refs and peel annotated tags to commit targets when applicable. Deletions and tags pointing to non-commit objects still undergo applicable ref restrictions. Inspect each commit against its first parent (empty tree for roots), including merge-resolution changes. Deduplicate commit work within a receive operation while retaining independent per-ref outcomes. Read added text with new-side line numbers, check actual postimage blob size before scanning, include exactly 1 MiB, and skip binaries. Ship 40 versioned family patterns plus validated ruleset-local Go regular expressions. Capture private evidence before quarantine disappears.
- **Rationale.** A final-tree comparison misses secrets removed later in a push. UI diff limits would silently omit in-scope additions. Existing signing services use established OpenPGP and SSH libraries, but `services/asymkey/commit.go` also uses committer email for legacy identity association. Add a signer-evidence operation that resolves a registered key or configured instance key and verifies the Git payload with the existing primitives, separately recording signer key/owner, declared author and committer.
- **Alternatives considered.** A repository-wide scan would repeatedly inspect old history. Treating the commit author or an email match as proof of signature fails FR-007.

## Persistence and lifecycle

**Decision.** Use XORM, additive v1_27 schema changes and db.WithTx. Serialize cap enforcement by owner with a conditional counter and finalize a request by a conditional update on its pending state and deadline. Preserve immutable policy and actor labels for audit. Store private exact matches encrypted using the instance secret facility separately from shared evidence. Filter expired records at read time and purge them with services/cron. Extend existing notification sources, mailer, scoped audit service and metrics collector.

**Rationale.** Readers can trace a historical decision after a rename, rebase or policy deletion. Rejected objects may already have disappeared from Git quarantine. Expiry must work between cleanup runs. [GitHub bypass requests](https://docs.github.com/en/code-security/concepts/secret-security/bypass-requests)

**Alternatives considered.** A count followed by an insert races. Recovering findings from Git or putting them in the normal audit payload would either lose evidence or expose credentials.

## Service identity and outbound transport

**Decision.** Bind inherited external checks per repository to an owner-approved check ID and configuration revision. Track ordinary statuses by context and authenticated producer, Actions by trusted workflow and job. Use the webhook egress policy and proxy for all deliveries, sign the request body using the existing HMAC-SHA256 convention, check each redirect, and restrict authenticated payloads to the approved origin. Use a durable job with increasing retry delays. A service returning pending completes the same delivery through a signed callback pinned to its revision and proposed head. This lets the result change without a new push. Render bounded safe diagnostics for admins and a separate allowlisted public diagnostic vocabulary.

**Rationale.** The external service controls its response and might return confidential information even in HTTP error text. Re-registration or endpoint replacement changes the identity the owner approved. GitLab similarly distinguishes services and ties decisions to a head. [GitLab external status checks](https://docs.gitlab.com/user/project/merge_requests/status_checks/)

**Alternatives considered.** Treating the public commit-status context as proof of delivery would trust any writer of that label. Forwarding arbitrary response bodies to readers would expose service output.
