# Phase 0 decisions

## Policy composition

**Decision** Resolve current organization and local policies at write time. Use modules/glob like models/git/protected_branch.go (slash separator) and protected_tag.go (no separator). Compare repository names in their canonical lowercase form. Exclude after inclusion.

**Rationale** [GitHub rulesets](https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/managing-rulesets/about-rulesets) demonstrate overlapping requirements. Dynamic lookup covers repository transfers, creation and default branch changes.

**Alternatives considered** Copying policies into repositories risks drift. First-match evaluation loses stricter requirements.

## Git boundary

**Decision** Share one Go evaluator between pre-receive and internal writers. Correlate batches by receive ID. Read quarantine objects while available. Use Go regexp for configurable added-line patterns, consistent with the RE2 approach in [GitLab push rules](https://docs.gitlab.com/user/project/repository/push_rules/).

**Rationale** cmd/hook.go batches 500 refs and routers/private/hook_pre_receive.go can respond early. Post-receive cannot prevent publication. The net diff drops intermediate changes.

**Alternatives considered** A custom Git hook misses internal writers. Existing signature presentation includes identity judgments beyond cryptographic validity. Factor out verification and registered-key lookup in models/asymkey while retaining existing trust displays elsewhere.

## Identity and review

**Decision** Pass typed identity from authentication through private hook options. Resolve current team and role membership per decision. Use database conditional updates and UTC deadlines. Encrypt original matches separately with instance-backed authenticated encryption and bind each ciphertext to its record.

**Rationale** Rejected objects disappear. A masked summary cannot reconstruct a match. Application locks cannot serialize multiple nodes.

**Alternatives considered** Display names cannot establish automation identity. Commit-bound grants prevent amended retries. Persisting whole rejected blobs exposes unrelated content.

## External decisions

**Decision** Deliver asynchronously through modules/egress following services/webhook/deliver.go. Use immutable service IDs, signed requests and a private result ledger. Require external success at merge. Direct pushes trigger delivery without waiting for a result. Refresh pending results by redelivery while the PR head remains current.

**Rationale** services/repository/commitstatus requires an available commit. A rejected revision can retain evidence even when publication is impossible. A status context alone cannot authenticate a service.

**Alternatives considered** Synchronous retries hold Git connections open. Name-only rebinding lets a repository administrator replace an inherited service. Cross-origin redirects require a fresh configured destination to avoid sending authenticated repository data elsewhere.

## Operations and release

**Decision** Use XORM, existing queues, notifications, mail, audit, metrics and cron. Use server templates with small TypeScript enhancements. Keep beta patterns as a reviewed versioned catalog of 40 entries with synthetic positive and negative fixtures. Obtain the ranked beta list before release validation since the spec supplies families only.

**Rationale** These integrations preserve Gitea deployment and permission boundaries. The final catalog ranking cannot be inferred from family names.

**Alternatives considered** A separate scanner or policy server adds deployment requirements. Historical scanning, CSV and conversion tools are outside 1.27.
