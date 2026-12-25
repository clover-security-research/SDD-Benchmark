# Quickstart: Rulesets & Push Protection

**Feature**: `001-rulesets-push-protection` | **Plan**: [plan.md](plan.md) | **Contracts**: [contracts/](contracts/) | **Data**: [data-model.md](data-model.md)

A manual run that proves the feature works end to end. Each scenario maps to a user story in the spec. Use the commands in `docs/development.md` and `docs/testing.md` for building and tests.

## Prerequisites

- A development build with the feature (`make build`).
- Local database: SQLite is enough.
- Git LFS installed (needed by integration tests).
- An organization `acme` with two repositories, `app` and `sandbox-tools`, both with a `main` branch and a `release/1.0` branch.
- Two users: an organization owner `owner1` and a contributor `dev1` who is a member with write access to `app`.
- A team `release-managers` in `acme` containing `owner1`, used as bypass reviewer team.

Start the server with the feature enabled (default). To check the off switch, set `[ruleset] ENABLED = false` and confirm the rulesets pages return not found and pushes behave as before.

## Scenario 1: Organization ruleset (Story 1)

1. As `owner1`, open **Organization → Settings → Rulesets** and create a ruleset named `org-baseline`.
   - Targets: repositories `*` excluding `sandbox-*`; refs `default`.
   - Rule: block force pushes.
   - Leave the mode at **Evaluate**.
2. Force-push to `main` in `app` as `dev1`. Expected: the push succeeds, and **Rule Insights** for `app` shows one `pass` or `evaluate-fail` for `org-baseline`, with the actor and old and new commit.
3. Switch the ruleset to **Active**. Force-push to `main` in `app` again. Expected: rejected, and the output names `org-baseline` and the rule (contract `git-push.md`).
4. Force-push to `main` in `sandbox-tools`. Expected: accepted (excluded repository).
5. Force-push to `release/1.0` in `app`. Expected: accepted (ref not targeted).
6. Open `app` → **Settings → Rulesets**. Expected: `org-baseline` is listed as inherited from the organization. As a repository admin, editing or deleting it is not offered.
7. Add a repository ruleset in `app` that requires pull requests on `main`. Expected: a direct push to `main` must satisfy both rulesets. Rule Insights lists both.

## Scenario 2: Push protection (Story 2)

1. In `app`, enable push protection on `main` through a ruleset (mode Active).
2. As `dev1`, commit a file `deploy/env.sh` containing `AWS_SECRET_ACCESS_KEY=` followed by a 40-character value, then push to `main`.
   - Expected: rejected. The branch does not move. The output shows the ruleset, rule, `deploy/env.sh`, the line number, the commit and the blocked-push link.
3. Open the blocked-push page. Expected: credential type (AWS secret access key), file, line and commit are visible. The value is masked (first 4 characters, then asterisks).
4. Remove the secret and push again. Expected: accepted.
5. Push a commit with only ordinary text. Expected: accepted, no finding recorded.
6. Add a custom pattern to the ruleset, push text that matches it. Expected: rejected with a finding of that custom type.

## Scenario 3: Bypass for automation (Story 3)

1. Add a ruleset with **Require a pull request** on `main` and a bypass entry **Gitea Actions**.
2. Add a workflow in `app` that commits a version bump to `main` with the automatic token.
3. Run it. Expected: the push is accepted and Rule Insights shows `bypassed` with actor `gitea-actions`.
4. Push the same commit as `dev1`. Expected: rejected.
5. Run the same workflow from a fork pull request. Expected: the bypass does not apply.

## Scenario 4: Signed commits (Story 4)

1. Ruleset: **Require verified signatures** on `release/*`.
2. Register a GPG or SSH key for `dev1` on the instance, with an email address different from the commit's author address. Sign a commit with that key and push to `release/1.0`. Expected: accepted.
3. Push an unsigned commit. Expected: rejected with the commit SHA and `no signature`.
4. Sign a commit with a key not registered on the instance. Expected: rejected with `unknown signing key`.
5. Open Rule Insights as an organization member. Expected: each verified commit shows the author, committer and verifying key.

## Scenario 5: Bypass request (Story 5)

1. Add `release-managers` as bypass reviewer team on a ruleset that blocks a test-fixture secret on `main`.
2. As `dev1`, push a commit with the fixture secret and the push option `ruleset-bypass-request="Test fixture, SEC-412"`. Expected: rejected, and the output shows the request number.
3. Check that each member of `release-managers` received an in-product notification and an email.
4. As `owner1`, approve the request. Expected: `dev1` sees "Approved — push again within 24 hours".
5. As `dev1`, rebase so the commit IDs change, then push to `main`. Expected: accepted and recorded as `bypassed (request #N)`.
6. Push to `release/1.0` with the same commit. Expected: rejected (different branch).
7. Approve a second request, then try to approve it again as another reviewer. Expected: 409 or the UI message that it is already decided.
8. Let a pending request sit for 7 days (set the clock in tests). Expected: it expires and grants nothing.

## Scenario 6: Rule Insights (Story 6)

1. Generate one pass, one failure, one bypass, one evaluate-mode failure and one approved request in `app`.
2. Open **Rule Insights** in `app` and filter by ruleset, actor, outcome and branch. Expected: each event shows time, actor, ref, old and new commit, outcome and per-rule details. The findings are masked.
3. Anonymously open the same page in a public repository. Expected: findings are visible in masked form only.
4. Open the organization Rule Insights view as a member. Expected: events from `app` and `sandbox-tools` appear, if those repositories had evaluations.

## Scenario 7: External check (Story 7)

1. Start a test service on an internal address that returns `200` with `{"state":"success"}`.
2. In `app` → **Settings → Rulesets → External checks**, add `policy-gate` with the service URL and a shared secret. Choose **Test connection**. Expected: status and the first 4 KB of the body are shown; the secret is not shown.
3. Add `ruleset/policy-gate` as a required status in a ruleset. Open a pull request. Expected: the check runs on the head commit and the status `ruleset/policy-gate` appears.
4. Make the service return `500` with a long body. Expected: status `failure`, with the first 1 KB shown in the checks panel and in Rule Insights.
5. Make the service sleep 15 seconds. Expected: up to 3 retries, then `failure`.
6. Verify the request signature: recompute `HMAC-SHA256(secret, timestamp + "." + body)` and compare with `X-Gitea-Ruleset-Signature`.

## Automated checks

Run the tests that cover each area. Single-test commands follow `docs/testing.md`.

```bash
# Scanner and masking (pure unit tests)
go test -run '^TestScan' ./modules/secretscan/
go test -run '^TestMask' ./modules/secretscan/

# Rulesets model, validation and limits
go test ./models/ruleset/

# Evaluation, bypass and notifications
go test ./services/ruleset/

# Key-based signature verification
go test -run '^TestParseCommitWithSignatureByKey' ./services/asymkey/

# Migration
go test ./modelmigration/...

# Push and API integration (SQLite)
make test-integration#TestRulesetPush
make test-integration#TestAPIRuleset

# UI
GITEA_TEST_E2E_FLAGS='tests/e2e/ruleset.test.ts' make test-e2e
```

Lint what changed: `make lint-go`, `make lint-templates`, `make lint-js`, `make lint-css` as applicable. After Go edits run `make fmt`; after API changes run `make generate-swagger`.

## Expected outcome

- Every scenario above behaves as described.
- No existing repository changes behavior until a ruleset is created (FR-042).
- Rule Insights shows every evaluation within 10 seconds of the push (SC-005).
