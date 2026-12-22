# Research: Gitea Rulesets & Push Protection

## Policy stacking and selectors

- **Decision** — Evaluate repository and organization policies independently. Resolve repository names and the current default branch at evaluation time. Use case-sensitive, slash-aware globs with explicit recursive matching, exclusion precedence, and validated special selectors. Check both names on rename and both default-branch identities when changing the default.
- **Rationale** — Independent enforcement preserves the organization floor and legacy protection. GitHub documents additive layering, repository ruleset limits and glob-based targeting. [GitHub rulesets](https://docs.github.com/en/enterprise-server@3.23/repositories/configuring-branches-and-merges-in-your-repository/managing-rulesets/about-rulesets)
- **Alternatives considered** — Repository overrides would weaken inherited policy. Materialized copies would require propagation on each repository or default-branch change.

## Ref changes and commit evidence

- **Decision** — Share evaluation logic across ref writers and supply trusted merge context where Gitea performs a merge. Use Git reachability, quarantined objects in receive hooks and the actual proposed result of server-side writes. For each incoming commit inspect added lines, including merge-resolution additions, with bounded blob reads and compiled Go regular expressions. Use opaque per-finding identifiers with fully masked display. Verify signatures against eligible registered and instance keys and report signer separately from author and committer.
- **Rationale** — A final tree diff misses credentials added and later removed. Checking the PR head alone misses server-generated commits. Opaque masking avoids disclosing portions of short custom matches.
- **Alternatives considered** — Post-receive scans cannot prevent a ref change. Legacy signature trust decisions include concerns beyond key verification and remain separate.

## External check identity and delivery

- **Decision** — Queue delivery after accepted updates and PR creation or head changes. Sign the request body with HMAC-SHA256. Bind inherited policy authorization to an immutable repository check revision. Keep trusted verdicts keyed by revision, target ref and PR context where applicable, and evaluated SHA. Use a delivery generation to guard against late results. Provide a retry action for pending checks on the current head.
- **Rationale** — A display name can be reused and a public commit status can have the same context. GitLab's current-head contract illustrates why old results must lose authority after head changes. The Gitea service publishes a status for display and reads its own verdict for enforcement. [GitLab external status checks](https://docs.gitlab.com/user/project/merge_requests/status_checks/)
- **Alternatives considered** — Blocking ref updates on HTTP delivery couples Git availability to the service. Trusting a status context alone allows a status publisher or check replacement to satisfy inherited requirements.

## Approvals and retained evidence

- **Decision** — Scope approvals to user, repository, ruleset and full branch ref. Use a conditional database update for the first decision and resolve expiration on reads and writes. Retain safe policy and actor snapshots in Insights, and link an eligible subsequent retry to the latest unresolved block for that actor, repo, policy and ref.
- **Rationale** — Rebases change commit IDs. Historical records need intelligible context after settings change. Correlation supports the rollout measure without scanning or tracking unrelated history.
- **Alternatives considered** — Commit-bound or one-use approvals conflict with the specified retry window. Logging raw matcher output would disclose credentials.

## Operational choices

- **Decision** — Interpret the 75 limit per repository or organization owning the rulesets. Measure outcomes with bounded labels and decision time as a histogram. Use indexed, paginated Insights queries and a scheduled bounded purge. Keep existing configuration and relational migration mechanisms.
- **Rationale** — Repository and organization are the policy ownership boundaries. Bounded labels avoid cardinality increasing with repositories and users.
- **Alternatives considered** — Dedicated storage and delivery infrastructure would add deployment dependencies. Per-repository metrics would duplicate Insights and expand series cardinality.

## Repository integration decisions

- **Decision** — Use pre-receive for hook-driven writes including the final internal merge push. Guard direct ref writers at their mutation boundary. Implement named repository-scoped HTTPS deploy tokens with revocation and hashed secrets through existing Git HTTP authentication. Bind bypass to the resulting credential identity and require ordinary repository write authorization.
- **Rationale** — Receive hooks already supply quarantine and trusted internal PR context. Direct release tag operations use Git commands outside receive. The checkout has SSH deploy keys and scoped user tokens, with no repository deploy-token type found in Git authentication.
- **Alternatives considered** — A hook-only design misses direct writers. Treating a user's personal access token as a repository deploy token would conflate credentials and bypass identity.

- **Decision** — Reuse webhook egress policy and encrypted secret storage, existing durable queue patterns, and the commit status service. Validate each redirect and use the configured outbound policy for the resolved destination. Store sanitized diagnostic summaries for live checks and render test output as bounded plain text behind admin authorization.
- **Rationale** — This preserves operator controls and existing pull request status presentation while giving external results a trusted source.
- **Alternatives considered** — A general-purpose HTTP client would add a separate outbound policy surface. Storing full response bodies would exceed diagnostic needs.
