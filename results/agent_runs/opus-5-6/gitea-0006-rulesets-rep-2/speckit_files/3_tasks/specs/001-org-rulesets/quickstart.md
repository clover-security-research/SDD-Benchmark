# Quickstart: validating rulesets

Use this to confirm that the feature works end to end. Request and response formats are in [contracts/](contracts/).

## Prerequisites

- Go, Node.js and pnpm as described in `docs/build-setup.md`, Git 2.34 or later, and Git LFS
- For a manual run: a runner registered for Gitea Actions (scenario 5) and any HTTP service that can return fixed JSON (scenario 6)

## Automated checks

```bash
make build
go test ./modules/secretscan/ ./models/ruleset/ ./services/ruleset/ ./services/asymkey/
make test-integration#TestRuleset
GITEA_TEST_E2E_FLAGS='tests/e2e/ruleset.test.ts' make test-e2e
make test-migration
make generate-swagger && make swagger-validate
make fmt lint-go lint-js lint-css lint-templates
```

Expected: all pass, and the generated swagger file is committed. Run the integration tests on PostgreSQL, MySQL and MSSQL as described in `docs/testing.md`.

## Manual set-up

1. Start the server with `./gitea web` and create users `owner`, `admin`, `dev` and `reviewer`.
2. Create the organization `acme` owned by `owner`, with repositories `payments` and `sandbox-demo`, each with a first commit.
3. Make `admin` a repository admin of both. Give `dev` write access. Put `reviewer` in a team `security` that can read both.

## Scenarios

### 1. Organization policy (US1)

1. As `owner`, create a ruleset for `*` excluding `sandbox-*`, on `~DEFAULT_BRANCH`, with *Require a pull request*, *Block force pushes* and *Restrict deletions*. Leave enforcement unset.
2. As `dev`, push to `main` of `payments`. **Expected**: accepted, and Insights shows `evaluate-fail`.
3. Set the ruleset to Active and push again. **Expected**: rejected, `main` unchanged, ruleset and rule named.
4. Push to `sandbox-demo`. **Expected**: accepted.
5. As `admin`, try to edit the ruleset by web and `PATCH`, rename `payments` to `sandbox-payments`, and change its default branch. **Expected**: all refused.
6. As `owner`, add an exception for `payments`. **Expected**: pushes work again and the card reads *Evaluate (set by organization)*. Remove the exception.
7. Target `release/*` for deletion, then try to delete and rename `release/1.0` by Git, web and API. **Expected**: all refused.
8. Repeat for a tag ruleset, using the release page and the tag API. **Expected**: all refused.

### 2. Push protection (US2)

1. Add *Push protection* to the ruleset, with *Require a pull request* removed.
2. As `dev`, commit a sample AWS secret key and push. **Expected**: rejected with type, file, line, commit and masked preview.
3. Open the link as `dev`, then signed out. **Expected**: details, then 404.
4. Remove the key in a second commit and push both. **Expected**: still rejected.
5. Push the commits to an untargeted branch, then from there to `main`. **Expected**: the second push is rejected.
6. Add `*.sh -diff binary` to `.gitattributes` and repeat step 2. **Expected**: rejected.
7. Search the database, `log/` and captured mail for the full key. **Expected**: no result.

### 3. One-off exception (US3)

1. Add `security` as reviewer team. As `dev`, push with `-o ruleset.bypass-reason="test fixture"`. **Expected**: a pending request, and `reviewer` is notified in Gitea and by email.
2. As `dev`, try to approve it. **Expected**: refused. As `reviewer`, approve it.
3. Amend the commit so that its ID and the line number change, then push. **Expected**: accepted, shown as bypassed with the request number.
4. Push a different key in the same file. **Expected**: rejected.
5. Repeat for *Require a pull request*. **Expected**: one direct push works and the next is rejected.

### 4. Signatures (US4)

Require verified signatures, then push commits as below.

| Commit | Expected |
|---|---|
| Signed with `dev`'s verified key, unknown committer email | Accepted; signer verified, email shown as claimed |
| Signed with `dev`'s key, committer email of `admin` | Rejected with the mismatch explained |
| Unsigned, or signed with an unregistered key | Rejected, commit named |
| Signed with `dev`'s key, unknown author email, strict option on | Rejected |

With no instance signing key, open a pull request. **Expected**: merge methods that create a commit are disabled with the reason.

### 5. Release automation (US5)

1. Require a pull request on `main` and list **Gitea Actions**.
2. Push a tag on a commit in `main` that starts a workflow pushing to `main`. **Expected**: accepted, with workflow, run and triggering user in Insights.
3. Change that workflow on an unmerged branch and run it from there, from a tag on that branch, and from a pull request. **Expected**: every push to `main` is rejected.

### 6. External checks (US6)

1. As `owner`, add the check `policy-gate` pointing at a loopback service. **Expected**: refused, naming the setting to change.
2. Add `loopback` to `[security] ALLOWED_HOST_LIST`, restart, and add it again. Require it on `main`.
3. Open a pull request with the service returning `failure`, then `success` after a re-run. **Expected**: merging is blocked, then allowed.
4. Post a status named `ruleset/policy-gate` through the API. **Expected**: 422.
5. As `admin`, add a repository check named `policy-gate`. **Expected**: refused.
6. Make the service return an error page. **Expected**: readers see the status code only; managers see the first 1 KB.

### 7. Insights (US7)

1. Filter `payments` Insights by outcome, actor, ruleset and branch. **Expected**: only matching rows.
2. View a public repository's Insights signed out. **Expected**: outcomes, but no file, line, preview or check address.
3. Make `payments` private and open organization Insights as a member without access. **Expected**: no trace of it in rows, totals or filters.

### 8. Operations

1. Set `[ruleset] ENABLED = false` and restart. **Expected**: pushes are not evaluated, and pages and APIs return 404. Turn it back on; rulesets and history are still there.
2. Push 100 commits with all rules enabled, and again with the ruleset disabled. **Expected**: less than 2 seconds difference.
