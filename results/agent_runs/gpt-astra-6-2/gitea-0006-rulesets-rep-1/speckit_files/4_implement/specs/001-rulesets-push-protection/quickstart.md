# Quickstart — validating rulesets and push protection

Run these scenarios on a disposable instance built from the implementation. Use the [interface contracts](contracts/) for API payloads and the [data model](data-model.md) for grant scope and lifetime.

## Start the instance

Install the toolchain from [build setup](../../docs/build-setup.md), plus Git LFS for integration tests. From the checkout root run:

```sh
make help
make build
./gitea web
```

Open the installation URL printed by Gitea, select SQLite and create the first account. Create organization `acme`, two initialized repositories `prod-a` and `prod-b`, and `sandbox-demo`. Use `main` as their default branch. Create a repository admin, two contributors with write access and a reviewer team with two members. Make `prod-a` public and keep `prod-b` private to exercise read permissions. For delivery scenarios configure a test SMTP inbox, an Actions runner and a test HTTP service allowed by the instance destination policy.

## Stage and activate a common policy

1. As organization owner, create a branch ruleset including repositories `*`, excluding `sandbox-*`, targeting `~DEFAULT_BRANCH` and `release/*`. Require a pull request and one approval. Both production repositories show the inherited Evaluate policy. The sandbox has no inherited entry.
2. Push a commit to the default branch as a contributor. The ref moves and Insights records evaluate-fail. Activate the policy once at organization scope. Repeat on both production repositories over HTTP and SSH. Both default branches retain their previous revision. Repeat using a web edit and a contents API update with the same expected result.
3. In one production repository require two approvals using existing branch protection. A repository admin cannot lower inherited enforcement. A PR with one approval remains blocked and merges with two qualifying approvals. Rename the default branch and repeat the targeting check. A tag named like the branch stays outside this branch ruleset. Restore the default branch name to `main` before the fixture scenario.

## Block an intermediate commit

In `prod-a`, create a separate Active branch ruleset targeting `fixture` and `fixture-other` with the reviewer team and a custom secret pattern `RULESET_FIXTURE_[0-9]{6}`. From a clean disposable clone authenticated as the contributor, run:

```sh
git switch -c fixture origin/main
git push -u origin fixture
base=$(git rev-parse HEAD)
printf '%s\n' RULESET_FIXTURE_123456 > fixture.txt
git add fixture.txt
git commit -m 'Add synthetic fixture'
git rm fixture.txt
git commit -m 'Remove synthetic fixture'
if git push origin HEAD:refs/heads/fixture; then exit 1; fi
test "$(git ls-remote origin refs/heads/fixture | cut -f1)" = "$base"
```

The rejection identifies the ruleset, rule, introduction commit or its linked evidence, file, line and blocked-push URL. Open the link as the pushing contributor to see the fixture. Check public Insights as an anonymous reader. The matched value must stay private. In a separate run, reconstruct the two commits without the matching line and push a harmless change from the original base. The ref advances.

## Request and trace a branch exception

1. From the rejected clone, retry with `git push -o ruleset.bypass-reason='Synthetic test fixture' origin HEAD:refs/heads/fixture`. The ref stays at its previous revision. Inspect both reviewers’ in-product and mail notifications for the scope, reason and masked finding.
2. Have both reviewers decide the same pending request concurrently through the API. Verify a single terminal decision, reviewer, timestamp and requester notification. If denial won, verify the retry is rejected and create a fresh incident to exercise approval.
3. For an approved request, amend the local tip and push again as the requester. Confirm the update succeeds and Insights links it to the grant. Repeat on another targeted branch and as another writer, using an incoming commit containing a fresh synthetic finding. Both attempts are rejected. In a clock-controlled integration run, check the grant just before and at 24 hours after approval, and an undecided request at seven days after submission.
4. Filter repository Insights by ruleset, actor, branch and outcome. Follow the approval link in a bypassed evaluation. As an organization member with access to only `prod-a`, check the same filters on organization Insights and via the API. All returned rows, counts and request summaries must respect repository visibility.

## Gate a merge on the policy service

1. Register a named repository check pointing to the test service. Configure the service to verify the signed sample and return a known description and details URL. Test the connection and check the displayed status and 4 KiB limit. Select the service in an applicable organization policy as owner.
2. Open a PR, return success for its head, then push a new commit and return pending for the new head. Inspect the delivered repository, ref, revisions, PR and pusher. Attempt the merge before success. The earlier success and an ordinary status with the same display name cannot satisfy this requirement.
3. Return failure for a subsequent head. Confirm failure and reader-safe diagnostics bounded to 1 KiB in the PR and Insights. Return success for the next head and merge after the other requirements pass. Remove and recreate the service under the same name. The organization requirement remains unsatisfied until the owner binds the replacement.

## Authorize a signed release

Create release branch and tag rulesets, list Gitea Actions as a bypass actor in each, and enable workflow write access. Run a release workflow with its automatic token to push a version bump and tag. Both evaluations identify Gitea Actions. Repeat with ordinary credentials and the same author metadata, then add another applicable Active restriction without the exception. Confirm both violating attempts are blocked. Separately, require verified commits on a test branch. Push commits signed with registered GPG and signing-enabled SSH keys using alternate author emails, plus a commit signed by the instance. Inspect the signer, author and committer separately. An unsigned commit must leave the ref unchanged.

## Run the regression suites

From the checkout root on the implemented branch:

```sh
make test-backend
make test-integration
make test-migration
make test-e2e
make swagger-validate
```

SQLite runs locally. Apply the [test guide](../../docs/testing.md) for other supported databases. Include automated fixtures for creation, deletion, force and multi-ref updates, new-branch history, binary files and the inclusive 1 MiB boundary. Use a controlled clock for expiry and retention and a controlled HTTP receiver for redirect policy, timeout, retry counts and diagnostics. Verify an upgraded instance starts with zero rulesets and preserves existing protected branches.
