# Phase 0 research

## Policy composition

**Decision** Apply each scope independently at write time. Use modules/glob on short names with slash separators for refs, * within a component and ** across components. Resolve symbolic targets from current repository metadata.

**Rationale** [GitHub ruleset layering](https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/managing-rulesets/about-rulesets) preserves independent protections. [GitLab push rules](https://docs.gitlab.com/user/project/repository/push_rules/) demonstrate pre-receive validation. Live resolution also covers transfers and new repositories.

**Alternatives considered** Copying organization rules into each repository introduces drift. Selecting one winning policy loses evidence and can relax restrictions.

## Publication boundary

**Decision** Share a service between private receive and direct Git mutations. Carry authenticated principal metadata and trusted merge context through internal calls. Scope token exemptions to the exact token ID and repository pair, even for a multi-repository token.

**Rationale** cmd/hook.go batches refs and routers/private/hook_pre_receive.go can return early on legacy checks. services/repository/files pushes through Git, while services/repository/branch.go and services/release/release.go also mutate refs directly. A receive rejection rejects the whole push.

**Alternatives considered** Post-receive alone is too late. A user ID alone cannot distinguish an automatic workflow token from other credentials. Client options cannot establish a merge or exemption.

## Evidence and verification

**Decision** Extract key verification from services/asymkey/commit.go and models/asymkey/gpg_key_commit_verification.go before email/trust classification. Preserve SSH Git namespace checks, signing usage, GPG subkeys and instance verification. Use Go regexp and a versioned built-in catalog. Interpret 1 MB as 1024 × 1024 bytes. Compare merges to first parent, roots to empty tree, and map multiline matches to added line ranges.

**Rationale** Author identity differs from key possession. Tip comparisons omit transient leaks. First-parent comparison captures merge resolutions relative to the destination. Use modules/secret.EncryptSecret as in models/secret for private fields.

**Alternatives considered** Changing existing trust badges would change unrelated behavior. No substitute list can establish parity with the 120 beta patterns. Obtain the authoritative catalog and synthetic fixtures before release, verify count and family coverage, and block release on missing entries.

## Checks

**Decision** Reuse modules/egress.NewWebhookPolicy transport and proxy semantics from services/webhook/deliver.go. Use a dedicated queued client and revision-specific result store. Require explicit owner pins per repository for inherited services.

**Rationale** models/git/commit_status.go and services/actions/commit_status.go distinguish context hashes and workflow IDs, but display fallback cannot establish provenance. Internal destinations must already be permitted by instance policy. Proxy-resolved addresses rely on the configured proxy's controls.

**Alternatives considered** Generic webhook delivery risks retaining bodies. Matching by name permits substitution. Synchronous partner calls inside receive would delay pushes and could disclose rejected changes. Dispatch on accepted updates, and gate merges on stored results.

## Lifecycle

**Decision** Persist conditional decisions with database time values expressed in UTC, enforce expiry on reads and writes and use cron for reconciliation. Add opt-in structured audit logging if no configured audit sink exists.

**Rationale** Multiple processes can review simultaneously. A process lock or nightly expiry alone cannot guarantee the deadlines. The checkout has notification, mail and metrics packages but no evident general audit API.

**Alternatives considered** Requiring exact commit hashes would invalidate approved rebases. One-use grants conflict with the specified repeated 24-hour use. Retain linked decisions through the last retained use.
