# Quickstart: Validating Rulesets & Push Protection

How to prove the feature works end to end. Field shapes are in [contracts/rest-api.md](contracts/rest-api.md), git output in [contracts/git-push.md](contracts/git-push.md), the check protocol in [contracts/external-check.md](contracts/external-check.md), and tables in [data-model.md](data-model.md).

## Prerequisites

- Go toolchain from `go.mod`, Node/pnpm, git ≥ 2.34, Git LFS (integration tests).
- `make build` succeeds.

## Automated validation

```bash
# unit: secret patterns, redaction, fingerprints, condition matching, evaluator
go test ./modules/secretscan/ ./models/ruleset/ ./services/ruleset/

# migration
go test -run '^TestAddRulesetTables$' ./modelmigration/v29/

# integration (SQLite), one per story
make 'test-integration#TestRulesetOrgEnforcement'        # US1
make 'test-integration#TestRulesetPushProtection'        # US2
make 'test-integration#TestRulesetBypassRequest'         # US3
make 'test-integration#TestRulesetActionsBypass'         # US4
make 'test-integration#TestRulesetVerifiedSignatures'    # US5
make 'test-integration#TestRulesetExternalCheck'         # US6
make 'test-integration#TestRulesetInsights'              # US7
make 'test-integration#TestAPICommitStatusReservedContext'

# e2e: create a ruleset in the UI and open Insights
GITEA_TEST_E2E_FLAGS='tests/e2e/repo-rulesets.test.ts' make test-e2e

# lint and generated files
make fmt lint-go lint-js lint-templates generate-swagger swagger-check
```

Expected: all pass; `git diff` is clean after `make generate-swagger`.

## Manual walkthrough

Start Gitea (`make watch` or `./gitea web`) with mail enabled (or `[mailer] PROTOCOL = dummy`). Create org `acme` with repos `api` and `sandbox-demo`, user `alice` (writer), team `security` (bypass reviewers) containing `bob`.

1. **US1 – org enforcement**: as an org owner, create an org ruleset at `/org/acme/settings/rulesets/new`: repos `*` excluding `sandbox-*`, ref `~DEFAULT_BRANCH`, rules *Block force pushes* + *Require a pull request (1)*. Saved enforcement is **Evaluate**. As `alice`, `git push --force` to `api` `main` → accepted; `/acme/api/rules/insights` shows `evaluate_fail`. Switch to **Active**. Force-push again → rejected naming the ruleset and rule. Same push to `sandbox-demo` → accepted. As a repo admin of `api`, open `/acme/api/settings/rulesets` → the ruleset is read-only, *Inherited*. Commit to `main` in the web editor → only the *new branch + PR* option is offered; the contents API `PUT /repos/acme/api/contents/x` on `main` → error naming the rule. Open a PR, approve as a writer, merge → succeeds.
2. **US2 – push protection**: add *Push protection* with custom pattern `ACME-[0-9A-F]{32}`. Commit `AWS_SECRET_ACCESS_KEY=<a well-known AWS example key format>` to `deploy/env.sh` on a branch PR'd against `main`, or push directly → rejected; the output lists type, file, line and an Insights link; `git ls-remote` shows `main` unchanged. The link shows the redacted value only. As an unrelated reader, the same page hides finding details. Commit and then remove the secret in two commits → still rejected.
3. **US3 – bypass request**: add team `security` as bypass reviewers. Re-push with `-o ruleset.bypass-reason="test fixture"` → rejected with a request URL. `bob` gets a notification and an email (redacted). `alice` cannot approve her own request. `bob` approves. `alice` amends the commit (new SHA, same secret) and pushes → accepted; Insights shows `bypassed (request #N)`. Adding a second, different secret → rejected.
4. **US4 – Actions bypass**: add *Gitea Actions* to the bypass list and a workflow on `main` that, on tag push, commits `version.txt` and pushes to `main` with `${{ gitea.token }}`. Tag a `main` commit → push accepted, *bypassed by Gitea Actions*. Run the same workflow from a tag on a commit only on `feature-x` → rejected.
5. **US5 – signatures**: add *Require verified signatures*. Register a GPG key and an SSH signing key for `alice`, set `user.email` to an unregistered address, push signed commits → accepted, and Insights lists signer `alice`, the fingerprint, author and committer. An unsigned commit, or one signed with an unregistered key → rejected naming the commit. Merge a PR in the UI with instance signing configured → accepted.
6. **US6 – external check**: run a local stub server returning `{"state":"success"}`. In `[security]`, set `ALLOWED_HOST_LIST = loopback` (lax mode). Add check `policy-gate` in repo settings, then *Test connection* → status 200 and body shown. Require `policy-gate` in a repo ruleset, open a PR → status `ruleset/policy-gate` turns `success`, merge allowed. Switch the stub to 500 / invalid JSON → `failure` after retries, merge refused, and admins see the response details. `POST /repos/acme/api/statuses/<sha>` with `context: ruleset/policy-gate` → 422. Remove `loopback` from the allow list → save/test refused with the policy message.
7. **US7 – Insights**: filter by ruleset, actor, outcome and branch on `/acme/api/rules/insights`; open `/acme/-/rules/insights` as an org member without access to `api` → its rows are absent. The bypass request list shows status, decider, time and comment.

## Operational checks

- `[rulesets] ENABLED = false` → pushes are not evaluated, and the routes return 404.
- `[rulesets] MAX_RULESETS_PER_OWNER = 1` → creating a second ruleset is refused with a message.
- Run the admin dashboard tasks `cleanup_ruleset_insights` and `expire_ruleset_bypass_requests` → old rows are removed or expired.
- With `[audit] RECORD_OUTPUT = database`, ruleset add/update/remove, request approve/deny and check add/remove appear in the audit log.
- Grep the logs, mail bodies and API responses for the test secret value → no hits (SC-010).
- Push 100 commits / 10 MB with push protection enabled → the hook adds < 2 s (SC-009); measure with `GIT_TRACE_PERFORMANCE=1`.
