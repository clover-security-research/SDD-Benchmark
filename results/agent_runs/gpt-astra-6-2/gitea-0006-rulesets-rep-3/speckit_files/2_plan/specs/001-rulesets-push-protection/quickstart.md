# Validate rulesets and push protection

Run this guide against the implemented feature on a disposable Gitea instance. It uses a harmless custom detector so the blocked finding is repeatable.

## Prepare the instance

Install the tools in [build setup](../../docs/build-setup.md), including Git LFS for integration tests. From the repository root run:

```sh
make build
./gitea web
```

Complete local installation with SQLite. Configure a local mail sink, enable auditing and metrics, and register a runner for the Actions scenario. Use an external check fixture HTTP service under your control, reachable under the test instance's outbound policy, that can return each response in the [external check protocol](contracts/external-checks.md). Keep the default ruleset settings for the first run.

Create an organization with initialized repositories named `release-a`, `release-b` and `sandbox-demo`. Give a contributor write access and create a reviewer team with a second user. Add a member who can read only one private repository. Clone the repositories as the contributor and configure the Git author locally. Use a fresh branch or reset your disposable checkout to the remote tip between independent scenarios. In each scenario inspect branch tips with `git ls-remote origin`. Use separate policies for PR requirements and secret scanning so each failure identifies the rule being exercised.

## Exercise inheritance and ref enforcement

1. As owner, create an organization ruleset in Evaluate, including all three repositories and excluding `sandbox-*`. Target `~DEFAULT_BRANCH` and `release/*` and require one PR approval. Push a commit directly to each default branch. All three advance. Only the two matching repositories show evaluate-fail.
2. Activate the ruleset. Repeat with new commits. Both matching pushes now fail and their remote tips stay unchanged. The sandbox advances. In one matching repository add a local two-approval policy. Open equivalent PRs and approve once. Only the other matching repository can merge. A second eligible approval permits the remaining merge.
3. As a local admin, inspect the inherited card and attempt to edit its mode through REST. The card identifies the organization and mode, the write is denied, and the owner still sees Active. Rename the default branch. Repeat the direct push against the new default and confirm enforcement follows it.
4. In a dedicated policy test creation, deletion and force independently on scratch branches and tags. Exercise SSH and HTTP, a web edit, a contents API change and a PR merge. Check that an additional legacy protection still blocks an otherwise permitted update. Disable the feature and repeat the legacy restriction.

## Locate and correct an introduced finding

In `release-a`, create a scratch branch named `scan-demo` at a clean commit outside the PR-policy targets. Push it once. Add an Active local secret-scanning policy for that literal branch with the custom expression `PLAN_FIXTURE_[0-9]{6}` and assign the reviewer team. From its clean checkout run:

```sh
git switch scan-demo
git fetch origin scan-demo
base=$(git rev-parse origin/scan-demo)
printf '%s\n' PLAN_FIXTURE_123456 > fixture.txt
git add fixture.txt
git commit -m 'Add synthetic fixture'
git rm fixture.txt
git commit -m 'Remove synthetic fixture'
git push origin HEAD:refs/heads/scan-demo
git ls-remote origin refs/heads/scan-demo
```

Expect a rejected push and a remote SHA equal to `$base`. Git identifies the ruleset, rule, path, line and blocked-push URL. Open it as the contributor and verify the exact fixture and introducing commit. Open the link as a different reader and inspect Insights, mail, notifications and logs. Only the pusher's authorized page may expose the exact match.

To test a corrected retry without discarding the two local commits, create a clean branch from the unchanged remote tip:

```sh
git switch -c corrected-scan "$base"
printf '%s\n' 'public fixture' > fixture.txt
git add fixture.txt
git commit -m 'Add public fixture'
git push origin HEAD:refs/heads/scan-demo
```

Expect the new tip and a clean evaluation. In automated detector tests exercise all 40 built-ins with synthetic samples, custom-only mode, an added line in a file exactly 1 MiB, an oversized file, a binary file and a merge resolution. Exercise unsigned commits, valid registered GPG and SSH signatures, an instance signature, an unknown key and a differing author email. Assert the verified signer, author and committer independently.

## Review an exception

From the new remote tip add another matching fixture and retry with `git push -o ruleset.bypass-reason='Review synthetic fixture' origin HEAD:refs/heads/scan-demo`. Expect rejection and a pending request. Try the web and REST submission paths on separate rejections. Inspect the in-app notification and mail sink as reviewer. Confirm repository, branch, rule, masked finding and reason. Deny once and verify the retry still fails. On a fresh request approve, amend the blocked commit and push twice as the original contributor. Both successful updates during the grant link to the same decision and reviewer. Another user and another protected branch receive no grant.

Use a controlled clock in service tests for exactly 24 hours after approval and exactly seven days after submission. Simultaneously approve and deny a pending request. Verify only one final decision and one logical decision notification. Inspect repository and organization timelines with each filter. An anonymous public reader sees masked public results. The restricted organization member sees only their readable repository, including in totals.

## Check automation and external decisions

- Give a release workflow repository write permission. Configure a policy matching its release tag and one matching its changelog branch with the automatic-token bypass selected. Run the release. Verify each evaluation identifies Gitea Actions and its bypass entry. Add a second blocking policy without that entry and repeat. The matching update now fails.
- Register the fixture check, test its connection as admin, and require it for a PR. Exercise successful, pending, failed, malformed and transient responses. Check that the admin preview is bounded to 4 KiB and public diagnostics to 1 KiB of safe text. Verify the secret and private service output never appear in reader responses. In an integration fixture, exercise redirects and retry limits without contacting external infrastructure.
- Obtain success, change the PR head and publish an unrelated success with the same display name. Merge must remain blocked until the selected service succeeds on the new head. For an inherited requirement, replace the local registration. Only the organization's approval of its new binding restores eligibility.

## Verify the upgrade and release evidence

On a database upgraded from the preceding release, push and merge before creating any policies. Existing permissions and branch protection must behave as before. Test the owner cap with concurrent creates at the limit. Shorten retention in a test instance, advance the test clock to the deadline, and verify Insights and private finding access expire together. Check the audit log and metric changes after a create, edit, delete, approval, denial, check registration and removal.

After implementation run the focused existing Git regression and the repository suites:

```sh
make test-integration#TestGitPush
make test-backend
make test-integration
make test-migration
make generate-swagger
make swagger-validate
make lint-go lint-templates
```

Run frontend lint and targeted Playwright tests for changed UI paths per [testing.md](../../docs/testing.md). Review the [data model](data-model.md) for expected grant and retention boundaries. At staging, have the owner and contributor perform the inheritance and correction scenarios from their own accounts. Record whether they can complete both without instance-admin assistance.
