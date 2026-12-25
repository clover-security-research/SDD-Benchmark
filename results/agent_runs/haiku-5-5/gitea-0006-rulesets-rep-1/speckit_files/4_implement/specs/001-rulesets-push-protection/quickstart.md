# Quickstart: Validate Rulesets & Push Protection

How to run the feature end to end and check the behaviour in the spec. Use it after implementation. Build and test commands come from `make help`, `docs/development.md` and `docs/testing.md`.

## Prerequisites

- Build dependencies per `docs/development.md`. Run `make help` to list targets.
- A local instance with SQLite (the default for tests and local runs).
- Git LFS installed (needed by integration tests, per `docs/testing.md`).
- Two users: an organization owner, and a contributor with write access to a test repository. A third user who is a member of a reviewer team.

## Run the automated checks

```bash
make test-backend#TestRuleset...          # unit tests for rules, targeting, secret scanning
go test -run '^TestRulesetPreReceive$' ./tests/integration/   # via the integration selector
make test-integration#TestRulesetPreReceive
GITEA_TEST_E2E_FLAGS='<path to the rulesets e2e spec>' make test-e2e
make test-migration
```

Expected: all pass. Integration tests finish under 2 seconds each, e2e under 4 seconds.

## Scenario 1: Organization policy applies to many repositories (US1)

1. As the owner, create an organization ruleset targeting all repositories except `sandbox-*`, on the default branch and `release/*`.
2. Confirm it is in Evaluate mode and that matching repositories list it as inherited. `sandbox-*` repositories do not list it.
3. Push a direct commit to the default branch of a matching repository. The push is accepted, and Rule Insights records an `evaluate_fail` outcome.
4. Switch the ruleset to Active and push again. The push is rejected with the ruleset name in the output.
5. As a repository admin, try to disable the ruleset or set it to Evaluate for that repository. Both are refused (SC-009).

## Scenario 2: Secret blocked at push time (US2)

1. On a targeted branch, enable push protection with built-in patterns.
2. Push a commit that adds a known test credential (for example, a fake AWS access key). The push is rejected, the branch head does not move, and the output names the ruleset, rule, file, line and blocked page link.
3. Open the blocked page as a repository reader. It shows the masked value, type, file, line and commit. Open it anonymously and confirm the value is masked (contract `push-output.md`).
4. Push a commit that removes the same secret. It is accepted.

## Scenario 3: Signed commits recognised by key (US3)

1. Register a signing key to a user account.
2. Create a commit signed with that key, but with an author email that is not on the key. Push it to a branch that requires signatures. It is accepted (SC-003).
3. Push an unsigned commit and a commit signed by an unknown key. Both are rejected and the output names the failing commit.

## Scenario 4: Bypass request and approval (US4)

1. Configure push protection on a branch with a reviewer team.
2. Push a commit that triggers a block, and submit a bypass request with a reason from the blocked page.
3. As a reviewer, approve it. A second reviewer who tries to deny is refused (409).
4. Rebase the commit so its hash changes, and push to the same branch within 24 hours. It is accepted and recorded as `bypassed` with the request number.
5. Move the clock past 24 hours (or use the time seam in tests) and push again. The push is rejected.
6. Leave a second request undecided for 7 days (or the time seam). It expires and can no longer be approved.

## Scenario 5: Release automation (US5)

1. Add Gitea Actions to the bypass list of a ruleset on the default branch.
2. Run a workflow that pushes a commit using the automatic token. It is accepted and recorded as bypassed by Gitea Actions.
3. Push the same change as a regular user. It is evaluated and blocked.

## Scenario 6: External check (US6)

1. As a repository admin, add an external check that points to a test service on a private address with a shared secret.
2. Use Test connection. The status and first 4 KB of the body are shown within 15 seconds.
3. Require the check in a ruleset and open a pull request. The check runs on open and on each new head commit, and records `ruleset/<name>`.
4. Make the service return a non-2xx status. The check is `failure`, merge stays blocked, and the first 1 KB of the response is shown.

## Scenario 7: Rule Insights (US7)

1. Produce one pass, one fail, one bypassed and one evaluate-fail evaluation in a single repository.
2. Open the repository Rule Insights and the organization view. Apply each filter (ruleset, actor, outcome, branch) and confirm the four entries.
3. Open the repository Rule Insights anonymously on a public repository. It is visible, and no change controls appear.

## Checking the operator switches

- Set `[ruleset] ENABLED = false` and confirm the ruleset endpoints return 404 and pushes are not evaluated.
- Set `[ruleset] BUILTIN_SECRET_PATTERNS = false` and confirm built-in patterns no longer block, while custom patterns still do.
- Confirm the retention task removes Insights entries older than `[ruleset] INSIGHTS_RETENTION_DAYS`.

## Done when

All scenarios above behave as described, the automated checks pass, and `make lint-go` and `make lint-templates` report no new issues for the changed files.
