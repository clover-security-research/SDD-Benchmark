# Validate rulesets in a development instance

Run these scenarios against the implemented feature in a disposable checkout and SQLite instance. Install the repository toolchain (Go 1.27.4, Node 22.18 or later and pnpm 12.17 or later), Git and Git LFS. Start from the repository root.

```sh
make deps
make build
./gitea web
```

Complete local setup, enable test mail capture and create an organization with an owner, contributor, two members of a reviewer team and a reader who can access only one private repository. Create two production repositories and one named sandbox-demo. Grant the contributor code write access. Configure SSH and HTTP remotes, a repository Actions runner for the release scenario, and a controlled HTTP check service reachable under the instance webhook outbound policy. Use disposable, nonfunctional credential fixtures.

1. **Layering and targeting.** Push before creating a policy and verify normal behavior. Create the example Evaluate policy from the [contract](contracts/interfaces.md) in one owner action. Push to both production default branches and the sandbox. Both production refs advance with evaluate-fail evidence; sandbox has no matching evaluation. Switch to Active and retry. Compare the server OID before and after each rejected attempt with `git ls-remote origin refs/heads/main`. Confirm the inherited policy cannot be downgraded by a repo admin. Require two approvals in legacy protection and one in the org policy. One approval leaves merge blocked; two allow an otherwise compliant PR.
2. **Every write path.** Against a targeted branch try the disallowed direct change using SSH, HTTP, the web editor and REST contents. Check the server OID after each attempt. Exercise create, force-update, rename and delete on a disposable branch and tag, including identical short names. Each targeted ref retains its old value on rejection. Rename the default branch and verify the selector follows it.
3. **Scan and remediate.** On a writable test branch with only an Active secret rule, configure a custom pattern matching the literal RULESET_TEST_MARKER. Run the following from its working clone. Open the URL printed by Git and verify type, path, new-side line, intermediate commit and masked identifier. Check Git output, Insights and notifications for absence of the literal matched value. Correct the local history as shown and confirm success.

   ```sh
   base=$(git rev-parse HEAD)
   echo RULESET_TEST_MARKER > ruleset-fixture.txt
   git add ruleset-fixture.txt
   git commit -m 'Add synthetic fixture'
   git rm ruleset-fixture.txt
   git commit -m 'Remove synthetic fixture'
   git push origin HEAD
   # After inspecting the rejected push, rebuild these disposable commits.
   git reset --soft "$base"
   git commit --allow-empty -m 'Use clean fixture'
   git push origin HEAD
   ```

4. **Delegated review.** Repeat the blocked push with `-o ruleset.bypass-reason='review fixture'`. Verify the ref stays put, inspect both reviewer inboxes and captured email, and race approve/deny from their sessions. Confirm exactly one decision and one requester notification per channel. With approval, amend/rebase and retry twice within 24 hours; Insights links each use. Using a controlled clock in integration tests, check the exact 24-hour and seven-day boundaries. Try another branch, requester and policy, and revoke write access. None receives the original grant.
5. **Release and signature checks.** Give the repository automatic Actions token write permission. List Actions on branch and tag policies, publish a version commit and tag, and inspect the credential actor for each. Add another Active policy without the exemption and confirm it can block the release. Using registered GPG and SSH test keys, push a signed commit with an alternate email, then a range with an unsigned intermediate commit. Expect a pass identifying the verified signer separately from author/committer, then rejection naming the unsigned commit.
6. **External verdict.** Register a test service and exercise test connection. Verify signed sample, HTTP status and bounded, inert preview. Bind it as owner for an inherited requirement. Hold a response for head A, push head B, then release A's success. Only a success for B clears the merge requirement. Exercise pending, invalid JSON, unavailable service, deleted registration and a forbidden redirect. Inspect checks and Insights for safe failure details, and count at most four delivery attempts for a transport error.
7. **Reader and operator evidence.** Filter both Insights views by branch, actor, policy and outcome. Trace a rejection and approved retry as the limited reader. Check totals exclude the other private repository and that an anonymous reader can see a public repository's decisions. Inspect audit and metric output after policy edits, check registration/removal and decisions. In staging, ask a contributor to correct a seeded block and a reviewer to explain a grant using only Git messages and product pages.

Run existing regression targets alongside the feature's implementation tests. SQLite is the local default. Exercise conditional decisions and upgrade schema in the supported database CI matrix.

```sh
make test-integration#TestGitPush
make test-integration#TestAPIBranchProtection
make test-integration#TestPullMerge
make test-migration
make generate-swagger
make swagger-validate
make lint-go lint-templates
```

Cover byte-boundary fixtures (exactly 1 MiB, one byte over, binary), all 40 catalog patterns, zero-new-commit creation, batch rejection, redirect limits and retention using focused automated tests. Record confirmed ref OIDs and sanitized evidence links for the staging scenarios.

## Local acceptance evidence

The HTTP receive test started at `65f1bf27bc3bf70f64657658635e66094edbcb4d`. A fixture at `fixture.txt:2` in intermediate commit `0237c5ea0d19d2e7ecabbd13c1c41a595d996153` blocked creation of `refs/heads/ruleset-fixture`. The client confirmed the ref was absent with `git ls-remote`. The local evidence page at `/user2/repo1/rulesets/blocked/1` and its REST counterpart both reported the path without exposing the matched text. A corrected retry advanced the ref to `b6622cb0ada60694e14c95cd481d5ba54bd97231`, and Insights marked the retry applied.

The Chromium journey submitted a review from the blocked page, followed the request to its decision, and retried a clean contents write. The Git push-option integration journey required approval from two applicable policies before the ref could advance. These runs used disposable local repositories. Human staging measurements and beta frequency ranking require the release environment and dataset described in research.md.

The SSH batch test rejected two targeted refs on opposite sides of the 500-ref hook batch boundary and confirmed that none of the 501 submitted refs existed. The merge-style checks compared the base OID before and after each rejected merge, rebase, rebase-merge, squash and fast-forward-only request. A separate signed-range test accepted a registered SSH signer with an alternate commit email and rejected an unsigned intermediate commit.

The [configuration cheat-sheet patch](config-cheat-sheet.patch) applies to the documentation project. Before release, compare the 40 catalog IDs with the ranked beta data and record the comparison alongside the catalog version. Run the two unaided human journeys in staging on the scheduled acceptance date.

The migration suite passed with SQLite, PostgreSQL 16, MySQL 8.4 and SQL Server 2022. The inherited-policy CRUD and quota integration test also passed against MySQL using a local database-backed issue index. The focused integration suite, existing push and merge regressions, GPG signing regressions, Swagger validation and repository linters passed locally.
