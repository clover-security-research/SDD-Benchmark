# Quickstart: validating Rulesets & Push Protection

A run guide for proving the feature works end to end. Interfaces are described in [contracts/](contracts/), entities in [data-model.md](data-model.md).

## Prerequisites

- Build tools from `docs/build-setup.md`; Git LFS for integration tests.
- A development instance: `make build`, then `./gitea web` (SQLite is enough).
- Accounts: an organization owner `owner`, a repository admin `admin` (not an owner), a contributor `dev` with write access, a reader `reader`, and a team `sec-reviewers` containing a fourth user `reviewer`.
- Organization `acme` with repositories `shop`, `api` and `sandbox-demo`.

For scenario 7 allow the test service's address once, as an operator, and restart:

```ini
[security]
ALLOWED_HOST_LIST = 127.0.0.1/32
```

## Automated checks

```bash
make fmt
make lint-go lint-js lint-templates
make generate-swagger && make swagger-validate

go test -run '^Test' ./modules/secretscan/ ./models/ruleset/ ./services/ruleset/
go test -run '^TestVerifyCommitByKey' ./services/asymkey/
make test-migration
make test-integration#TestRuleset
make test-integration#TestAPIRuleset
GITEA_TEST_E2E_FLAGS='tests/e2e/ruleset.test.ts' make test-e2e
```

Expected: all pass; each integration test function stays under about 2 seconds.

## Manual scenarios

### 1. Organization policy (User Story 1)

1. As `owner`, create ruleset `production-branches` in `acme`: repositories all except `sandbox-*`, refs default branch and `release/*`, rules *Require a pull request* (1 approval), *Block force pushes*, *Restrict deletions*, enforcement Active.
2. As `dev`, `git push origin main` in `shop` → rejected; output names ruleset and rule ([contracts/git-push.md](contracts/git-push.md)).
3. Same push in `sandbox-demo` → accepted.
4. Open a pull request in `shop`, approve it as another writer, merge → accepted.
5. As `admin`, open `shop` → Settings → Rulesets → the ruleset is marked *inherited* with no edit, disable or delete control; `PATCH` and `DELETE` on it through the repository API answer 403.
6. As `admin`, try to rename `shop` to `sandbox-x`, then to change its default branch → both refused, naming the ruleset. As `owner` → allowed.
7. Set the ruleset to Evaluate, push directly as `dev` → accepted; Rule Insights shows *evaluate-fail*.

### 2. Push protection (User Story 2)

1. Add *Push protection* to a ruleset covering `main`, Active.
2. Commit a file containing a well-formed fake AWS secret access key and push → rejected; `main` unchanged; output shows secret type, file, line and the blocked push page address.
3. Open the address as `dev` → type, file, line, commit and masked preview. As `reader` and signed out → 404.
4. Search Rule Insights, the API responses, the server log and the database tables `ruleset_evaluation`, `ruleset_finding`, `ruleset_bypass_request` for the key → not found anywhere.
5. Push a commit that only deletes a line containing a secret → accepted.
6. Add a custom pattern, push a matching line → rejected. Try to save the pattern `.*` → refused as too broad.

### 3. Verified signatures (User Story 3)

1. Add *Require verified signatures* on `release/*`.
2. Push an unsigned commit → rejected, naming the commit.
3. Push a commit signed with `dev`'s verified key but with an unknown commit email → accepted; Insights records signer `dev`.
4. Push a commit signed by `dev` whose committer line names `admin` → accepted and shown as "Signed by dev", not as verified for `admin`. Enable *Signer must be the named committer* → the same push is rejected.
5. Deactivate the signer's account, or use an expired or unregistered key → rejected.

### 4. Delegated bypass (User Story 4)

1. Add `sec-reviewers` as bypass reviewers of the push-protection ruleset.
2. Repeat scenario 2 with `git push -o ruleset.bypass-request="test fixture"` → rejected, request #1 created; `reviewer` gets a notification and an email with repository, branch, rule, secret type, file, line and reason. Push again → still request #1, no second notification.
3. As `dev`, try to decide the request (after adding `dev` to the team) → refused.
4. As `reviewer`, approve. `dev` is told to push again within 24 hours.
5. `dev` amends the commit message and pushes → accepted; Insights shows *bypassed (request #1)*.
6. `dev` adds a different secret and pushes → rejected for the new finding. `dev` force-pushes while the ruleset blocks force pushes → rejected. Another writer pushes the approved finding → rejected. `dev` pushes it to another covered branch → rejected.
7. With no reviewer teams on the ruleset → the output offers no request and the API answers 422.

### 5. Bypass actors (User Story 5)

1. Put team `release-managers` and Gitea Actions on the bypass list of `production-branches`.
2. A team member with write access pushes directly to `main` → accepted, recorded as *bypassed* with the rules that would have failed.
3. A release workflow already on `main` pushes a version bump with its automatic token → accepted; Insights shows the workflow and the triggering user.
4. `dev` pushes a new workflow on a side branch that pushes to `main` → that push is rejected.
5. A user on the bypass list without write access pushes → refused by access control, no evaluation recorded.
6. Add branch protection that forbids the team member's push → rejected although they are a bypass actor.

### 6. Rule Insights (User Story 6)

1. Open `shop` → Rule insights as `reader`; filter by outcome, ruleset, actor and branch.
2. On a failed push-protection entry `reader` sees rule and secret type only; `dev` (the pusher), `reviewer` and `admin` also see file, line and preview.
3. Make `api` private and remove a member's access; that member opens the organization Rule Insights → no entry and no count from `api`.
4. Set `INSIGHTS_RETENTION_DAYS = 1`, age some rows, run the `cleanup_ruleset_insights` cron task from the admin panel → rows gone.

### 7. External checks (User Story 7)

1. Run a small HTTP service on `127.0.0.1` that verifies `X-Gitea-Signature` and answers per [contracts/external-check.md](contracts/external-check.md).
2. As `owner`, add organization check `policy-gate`, press *Test connection* → response status and body shown. Reopen the check → the secret is not displayed.
3. Require `ci/build` and `policy-gate` in the organization ruleset. Open a pull request → merging is blocked and both checks are listed as outstanding until `ci/build` is posted as success and the service answers `success`.
4. As `dev`, `POST /repos/acme/shop/statuses/{sha}` with context `ruleset/policy-gate` → 422.
5. As `admin`, try to add a repository check named `policy-gate` → refused.
6. Make the service answer HTTP 500 → status `failure`; `admin` sees the response excerpt, `reader` only the failure and status code.
7. Remove the allow-list entry and restart; save or test a check at `http://127.0.0.1:…`, `http://169.254.169.254/` or a public URL that redirects to either → "destination is not allowed", and the service receives nothing.

### 8. Operator switch, audit, metrics

1. Set `[rulesets] ENABLED = false`, restart → pushes that were rejected are accepted, settings and Insights pages are gone, tables still hold their rows. Re-enable → enforcement returns.
2. With audit recording on, create, edit and delete a ruleset and an external check and decide a bypass request → one audit event each ([contracts/settings.md](contracts/settings.md)).
3. With metrics on, `GET /metrics` shows the `gitea_ruleset_*` series.

### 9. Performance (SC-011)

Push 100 small commits to a branch covered by a ruleset with all rules except *Require a pull request*, and compare with the same push to an uncovered branch → the difference is under 2 seconds.
