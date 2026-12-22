# Rulesets Validation Quickstart

Run after implementing this design. Use a disposable Gitea instance and synthetic detector fixtures. Install the repository’s Go toolchain, Node and pnpm, Git, Git LFS and Make per [build setup](../../docs/build-setup.md). Configure SQLite locally, an SMTP capture service, and a local HTTP check fixture allowed by the instance outbound policy. Use distinct organization owner, repository admin, reviewer, contributor and restricted organization member accounts.

From the repository root:

```bash
make build
./gitea web
```

Complete the local installation and sign in. Create an organization with `production-a`, `production-b`, `sandbox-test` and a private repository inaccessible to the restricted member. Initialize `main` and `release/1` and grant the contributor ordinary push rights. Create a public repository for anonymous-read checks and a reviewer team with read access. Follow the [policy contract](contracts/policy-surfaces.md) for API equivalents and the [external check contract](contracts/external-checks.md) for fixture responses.

## Acceptance scenarios

1. **Layered policy.** Create an organization rule targeting default and `release/*` branches, excluding `sandbox-*`. In Evaluate, push a violation and confirm a successful write with an Evaluate failure. Activate it and repeat across two matching repos and the sandbox. Add an overlapping local rule and legacy protection. An authorized attempt rejected by legacy protection still records every matching ruleset. A Disabled policy contributes no evaluation. Confirm inherited edits are denied and a changed default branch is resolved immediately. Extend the integration fixture to 340 matching repositories for SC-001.
2. **Git and internal writes.** Clone a matching repo and create a branch from its current tip. Commit the inert credential fixture, then remove it in a second commit. Run `git push origin HEAD:refs/heads/release/probe` and inspect the finding location and link. Verify `git ls-remote origin refs/heads/release/probe` shows no update. Retry with clean history and confirm the ref and Insights change. Cover force updates, deletions, branch renames, tag replacement, web edits, API contents mutations and merges. Exercise a rule for binary and oversized blobs to confirm they are outside scanning.
3. **Disclosure and delegation.** Open a public blocked-push link signed out, as an unrelated reader, as the requester and as a reviewer. Reveal succeeds only for the latter two. Check API lists, mail, notifications, logs and metrics for the absence of the fixture value. Submit a reason from the page, through API and via `git push -o 'ruleset.bypass-reason=synthetic fixture' origin HEAD:refs/heads/release/probe` on separate eligible attempts. Confirm captured mail and in-app notification, then race two reviewer decisions and verify one wins. Retry after rebasing and verify a linked bypass. Exercise scope mismatches, seven-day request expiry and 24-hour grant expiry using a controlled test clock.
4. **Review, signature and automation.** Require a PR, eligible approvals, statuses and signed commits. Direct push and insufficient approvals fail. Missing, pending, failed and stale statuses fail, then current success permits merge. Verify a registered GPG or SSH key despite differing author email, and check signatory attribution in Insights. Confirm unsigned and unverifiable commits fail. Exercise automatic-token workflow bypass for a version update and tag, with another independently failing policy still blocking.
5. **Check delivery.** Test the fixture connection and confirm commit status is unchanged. Configure local and inherited external requirements, then approve the repository revision as organization owner. Update the PR head and verify the exact payload and HMAC at the fixture. Run success, pending, timeout/retry, malformed and non-2xx cases. Check diagnostic limits and redaction. Stall an older run while completing a newer run, then allow the old response to arrive. Only current-head evidence should satisfy the merge. Attempt a generic status with the same name, rotate check configuration, remove the check and test disallowed direct and redirected destinations. Each required merge remains blocked until the applicable configuration has current trusted success.
6. **Insights and compatibility.** Compare UI and API filters and counts for anonymous, authorized and restricted readers. Query past the retention cutoff and verify expired records are absent. Verify audit events and aggregate metrics. Repeat ordinary push, web edit and merge on a pre-feature database with no rulesets, then with the feature disabled, and compare with baseline behavior.

## Automated verification

```bash
make fmt
make lint-go lint-js lint-css lint-templates
make generate-swagger swagger-validate
make test-backend
make test-integration
make test-migration
make test-e2e
```

Use the focused commands in [testing](../../docs/testing.md) while iterating. Repeat database-sensitive tests for MySQL, PostgreSQL and MSSQL. Use deterministic clock and delivery conditions for expiry and queue assertions. Validate additive schema setup on fresh and upgraded databases. For the timed usability exercise, record whether each participant locates and removes an inert finding or submits a reason in five minutes. Measure SC-006 with aggregate reporting after GA.
