# Quickstart: Rulesets and Push Protection

## Prerequisites

- A local Gitea development instance with SQLite or another supported test database.
- An organization with owner access, two test repositories, and a repository administrator/contributor account.
- A Git client with a remote configured to the local Gitea instance.
- For external-check validation, a local HTTP test service and an instance outbound policy that permits its destination. Configure internal addresses through the existing Gitea egress allow-list; do not disable the policy globally.

Build and start Gitea using the repository’s development setup:

```sh
make build
./gitea web
```

Complete the local installation if prompted. The feature is enabled by default, built-in patterns are enabled, external-check timeout is 10 seconds, insights retention is 180 days, and the per-owner ruleset cap is 75.

## Validate policy inheritance and modes

1. As an organization owner, create an organization ruleset targeting the default branch and `release/*`, excluding the sandbox repository. Leave it in its default Evaluate state and enable a rule such as blocking force pushes.
2. Attempt a force push to a matching branch. It should succeed, with an evaluate-fail entry visible in repository and organization Rule Insights.
3. Change the organization ruleset to Active and repeat. The push should be rejected and the ref must remain unchanged.
4. Add a repository ruleset and legacy branch protection with separate requirements. Verify that all applicable requirements are enforced, and that a repository administrator cannot change the inherited organization enforcement state.
5. Push to an excluded repository or nonmatching ref. The organization ruleset must not affect it.

## Validate push protection and bypass

1. Push a newly added line matching one enabled built-in or custom pattern to a targeted ref. The receive must reject before changing the ref; the blocked-push page should identify the rule, file, line, commit, type, and matched text for the pusher.
2. Repeat with a binary file or a file larger than 1 MB. It must be skipped. Existing unchanged history should not produce a finding.
3. Retry with `git push --push-option=gitea.ruleset-bypass-reason="reason" origin HEAD:branch`, or submit through the blocked-push page. The push option submits a request and does not bypass the rejection. Confirm designated reviewer teams receive in-product and email notifications; decide once and verify a second decision conflicts.
4. After approval, retry on the same branch within 24 hours, including after amending or rebasing. The push should be recorded as bypassed. Try another user or branch and verify the approval does not apply. Verify a pending request expires after seven days.

## Validate required checks and signatures

1. Register a test external check and verify its connection; response content shown by the connection view must not exceed 4 KB.
2. Require that check and push a commit. Confirm its named status begins pending, then becomes success or failure for that exact head commit. Use a failing or malformed response and verify the merge is blocked and details are limited to 1 KB.
3. Update the pull-request head while an earlier execution is in flight. Its late result must not satisfy the newer head.
4. Require verified signatures and test a commit signed by a registered key whose email differs from the account email, plus an unsigned commit.

## Validate permissions, insights, and retention

Generate passing, failing, evaluate-fail, bypassed, approved, denied, and expired records. Filter insights by ruleset, actor, outcome, and branch. Verify repository readers can see repository insights, only organization members can see organization-wide insights, only the rejected pusher can submit a request, and only designated reviewers can decide. Verify settings changes affect the configured limits and that records older than the retention period are pruned.

## Automated validation

Run focused service logic, integration and migration tests, then the targeted end-to-end flow:

```sh
go test ./services/ruleset ./services/pull -run '^(TestMatchesRepositoryAndRefTargets|TestEvaluateModesCompose|TestEvaluateRefAndPullRequestRulesWithBypass|TestSecretDetectorsAndEncryptedMatches|TestScanAddedLinesFindsOnlyNewTextAndSkipsLargeFiles|TestSecretScanSkipsBinaryAndOversizedFiles|TestBypassAuthorizationScopeAndExpiry|TestBypassDecisionRequiresPendingUnexpiredRequest|TestExternalCheckSignatureAndResponseParsing|TestValidateExternalDestinationRejectsUnsafeURLs|TestExternalCheckTimeoutAndConnectionResponseCap|TestRulesetRequiredContextsAndApprovals)$'
make test-integration#TestRulesetAPI
make test-migration
GITEA_TEST_E2E_FLAGS='tests/e2e/ruleset.test.e2e.ts' make test-e2e
```

Expected results are a successful build and tests, rejected Active-policy violations before ref movement, recorded but nonblocking Evaluate violations, no stale external-check success, and correct permission-filtered insight and request views.
