# Quickstart: Rulesets & Push Protection

**Feature**: [spec.md](spec.md) | **Plan**: [plan.md](plan.md) | **Contracts**: [contracts/](contracts/)

This guide shows how to run the feature end to end and confirm each user story. It is a validation guide, not
an implementation guide. Implementation tasks are in `tasks.md`.

## Prerequisites

- Build dependencies as in `docs/build-source.md`. Run `make help` to list targets.
- A local Gitea built from this branch, with a SQLite database for quick checks.
- Three repositories in one organization named `app-1`, `app-2`, `app-3`, and one named `sandbox-1`. Two users: an
  owner of the organization (`alice`) and a contributor (`bob`).
- A second team in the organization named `reviewers`. `bob` is not a member; `carol` is.
- Optional, for the external check scenario: a small HTTP service on the local network that answers `success`
  (`200`) and can be switched to return `500`.

## Build and start

```bash
make backend
./gitea web --config custom/conf/app.ini
```

## Scenario 1: One ruleset across repositories (User Story 1)

1. As `alice`, create an organization ruleset `protect-default` with targets: all repositories except `sandbox-*`;
   refs `default-branch` and `release/*`.
2. Confirm it is created in `evaluate` mode.
3. Open `app-1` settings as a repository admin. The ruleset appears with an inherited marker and cannot be edited
   or disabled.
4. Open `sandbox-1`. The ruleset is absent.
5. Switch the ruleset to `active`. Push a commit that violates a rule to `app-1`'s default branch. The push is
   rejected and the branch does not move.

Expected: rejection names `protect-default` and the rule. `sandbox-1` accepts the same push.

## Scenario 2: Evaluate mode records without blocking (User Story 1, scenario 2)

1. With the ruleset in `evaluate`, repeat the violating push.
2. Confirm the push is accepted.
3. Open Rule Insights for `app-1`. The entry shows outcome `evaluate_fail`.

## Scenario 3: Secret blocked at push time (User Story 2)

1. Set a repository ruleset on `app-2`'s default branch with `push_protection` active.
2. Push a commit that adds a test AWS secret access key to a file.
3. Confirm the push is rejected and `git ls-remote` shows the branch unchanged.
4. Confirm the rejection shows the ruleset name, rule, file, line and a link to the blocked push page.
5. Open the link as `bob` (the pusher). The full value and the secret type are shown.
6. Open the link as another user. Only the masked value is shown.
7. Push a commit that adds a text string matching no secret pattern. Confirm it is accepted.
8. Push two commits in one push: the first adds a secret, the second removes it. Confirm rejection.

## Scenario 4: Signature recognized regardless of email (User Story 3)

1. Register a signing key on `bob`'s account.
2. Create a commit signed with that key, with an author email not on the account.
3. Set `require_verified_signatures` on the target branch. Push. Confirm acceptance.
4. Create an unsigned commit and push. Confirm rejection that names the commit.
5. Remove the key from the account. Push a new commit signed with it. Confirm rejection (edge case).

## Scenario 5: Bypass request and approval (User Story 4)

1. With a ruleset that names `reviewers` as the reviewer team, have `bob` push a test fixture that contains a
   secret. Confirm rejection.
2. Submit a bypass request from the blocked push page with a reason. Confirm `carol` is notified in the app and by email.
3. As `carol`, approve the request. As `bob`, confirm the message "Approved — push again within 24 hours".
4. Rebase the branch and push again. Confirm acceptance, and that Rule Insights records `bypassed` with the request number.
5. Confirm `bob` cannot approve his own request. Confirm a second reviewer sees the first decision and cannot change it.
6. Push to a different branch. Confirm the exception does not apply there.

## Scenario 6: Release automation with Gitea Actions (User Story 5)

1. Ruleset requires a pull request on the default branch, with `gitea_actions` in the bypass list.
2. Run a workflow that pushes a version commit to the default branch with the automatic token.
3. Confirm the push succeeds, and Insights shows "bypassed by Gitea Actions".
4. Remove `gitea_actions` from the bypass list. Run the workflow again. Confirm rejection.

## Scenario 7: External check (User Story 6)

1. As a repository admin, add an external check named `policy` with the test service URL and a shared secret.
   Run Test connection. Confirm the response status and body appear, and no commit status is created.
2. Require `ruleset/policy` in a ruleset. Open a pull request. Confirm the check runs and records `ruleset/policy`
   as `success`, and merge is allowed.
3. Switch the service to return `500`. Update the pull request head. Confirm the status is `failure` with the first
   1 KB of the response in the checks panel, and merge is blocked.
4. Stop the service. Confirm the call is retried 3 times and then recorded as `failure`.

## Scenario 8: Insights filters and retention (User Story 7)

1. Produce one pass, one fail, one bypassed and one evaluate-fail evaluation in one repository.
2. Open the repository's Rule Insights. Confirm all four appear. Filter by outcome and confirm only matching rows remain.
3. Open the organization view. Confirm the same records appear with the repository name.
4. Set the retention period to a short value in the test configuration and confirm older entries are not shown.

## Automated checks

```bash
# Unit tests for the new packages (secret patterns, glob targeting, evaluator outcome matrix, signature recognition)
go test -run '^TestRuleset' ./services/rulesets/
go test -run '^TestSecretScan' ./modules/secretscan/
go test -run '^TestVerifyByKey' ./services/asymkey/

# Integration tests: real pushes through the pre-receive hook
make test-integration#TestRulesetsPush

# API and migration tests
make test-integration#TestAPIRulesets
go test -run '^TestMigrateV30' ./modelmigration/...

# Lint and generated files
make fmt
make generate-swagger
make lint-go lint-templates lint-md
```

Test names above are targets for the tasks phase. They are not yet in the repository.

## Expected outcome

All eight scenarios behave as listed. Commit statuses, Insights and notifications show the same results as the
spec's Success Criteria.
