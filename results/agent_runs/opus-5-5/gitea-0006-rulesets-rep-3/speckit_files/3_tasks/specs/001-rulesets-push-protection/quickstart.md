# Quickstart: validating Rulesets & Push Protection

This guide walks through runnable scenarios that prove the feature works end to end. Schemas are in [contracts/rest-api.md](contracts/rest-api.md), output formats in [contracts/git-push.md](contracts/git-push.md), and entities in [data-model.md](data-model.md).

## Prerequisites

- A Go toolchain per `go.mod`, plus Node and pnpm and Git LFS (`docs/build-setup.md`).
- A dev build: `make build`, then run `./gitea web` with a fresh SQLite `custom/conf/app.ini`.
- For external checks, allow loopback in `app.ini`:

  ```ini
  [security]
  ALLOWED_HOST_LIST = loopback
  ```

- Test accounts:
  - `owner`: owner of org `acme`
  - `alice`: write access through team `devs`
  - `bob`: member of team `appsec`
- Repositories: `acme/payments-api` and `acme/sandbox-demo`. Each has a personal access token with `repository` and `organization` scopes.

## Automated validation

```bash
# unit
go test ./modules/secretscan/ ./models/ruleset/ ./services/ruleset/
go test -run '^TestVerifyCommitSignatureForUsers$' ./services/asymkey/
make test-migration                                   # migration 370
# integration (SQLite)
make 'test-integration#TestRuleset'                   # push/merge/bypass/signature/Actions scenarios
make 'test-integration#TestAPIRuleset'                # CRUD, permissions, reserved status context
make 'test-integration#TestRulesetExternalCheck'      # httptest-backed check service
# e2e
GITEA_TEST_E2E_FLAGS='tests/e2e/ruleset.test.ts' make test-e2e
# lint
make lint-go lint-js lint-templates && make swagger-check
```

Expected result: all tests pass. Each integration test should take under 2s and the e2e test under 4s (AGENTS.md).

## Manual scenarios

### 1. Org ruleset enforcement (US1)

1. As `owner`, `POST /api/v1/orgs/acme/rulesets` with:

   ```json
   {
     "name": "production-branches",
     "conditions": {
       "repository_name": { "include": ["*"], "exclude": ["sandbox-*"] },
       "ref_name": { "include": ["~DEFAULT_BRANCH", "refs/heads/release/*"] }
     },
     "rules": [
       { "type": "pull_request", "parameters": { "required_approving_review_count": 1 } },
       { "type": "non_fast_forward" },
       { "type": "deletion" }
     ]
   }
   ```

   **Expect**: 201 with `"enforcement": "evaluate"`.
2. As `alice`, push a commit directly to `payments-api` `main`. **Expect**: the push is accepted. `GET /repos/acme/payments-api/rulesets/rule-suites?result=evaluate_fail` lists it.
3. `PATCH` the ruleset with `{"enforcement":"active"}`, then repeat the push. **Expect**: rejected. The output names `production-branches`, *Require a pull request*, and gives an Insights link.
4. Push directly to `sandbox-demo` `main`. **Expect**: accepted.
5. Open a PR into `main` and have `bob` (write access) approve it. **Expect**: the merge succeeds. Push a new commit to the PR head. **Expect**: the merge is blocked again (stale approval).
6. Force-push `release/2.4`, and delete it via `DELETE /repos/acme/payments-api/branches/release/2.4`. **Expect**: both are rejected.
7. As a repository admin, open `/acme/payments-api/settings/rulesets`. **Expect**: `production-branches` is marked *Inherited* with no edit controls. `PATCH /repos/acme/payments-api/rulesets/{id}` returns 403.

### 2. Push protection (US2)

1. Add `{"type":"push_protection","parameters":{"custom_patterns":[{"name":"acme-key","pattern":"ACME-[0-9A-F]{32}"}]}}` to the ruleset.
2. Commit `deploy/env.sh` containing `AWS_SECRET_ACCESS_KEY=` followed by a 40-character key, then push it to `main` (from a PR branch, to isolate the rule). **Expect**: rejected. The output names `deploy/env.sh:<line>`. The linked page shows type *AWS secret access key*, file, line, commit and a ≤ 4-character preview. Searching the page source, the API rule suite and the DB `ruleset_evaluation.details` for the full key finds nothing (SC-009).
3. Push two commits, the first adding the key and the second removing it. **Expect**: still rejected.
4. Push a binary file and a file over 1 MB that contain the key. **Expect**: not rejected for them.
5. Push `ACME-` plus 32 hex characters. **Expect**: rejected as type *acme-key*.

### 3. Bypass request (US3)

1. Configure `bypass_reviewer_team_ids: [<appsec>]`. As `alice`, trigger the step-2 block with `git push -o ruleset.bypass-reason="test fixture"`. **Expect**: the output reports `Bypass request #N submitted` with a URL. `bob` receives a notification and an email with a masked finding.
2. Submit again for the same ruleset and branch. **Expect**: the same `#N`, and no new notification.
3. As `bob`, `POST …/bypass-requests/N/review {"decision":"approve"}`. **Expect**: 200 `approved`. A second review returns 409. `alice` is notified with the "push again within 24 hours" text.
4. As `alice`, `git commit --amend` and force-push to the PR branch, then push to `main`. **Expect**: accepted. Insights shows *bypassed (request #N)*. Add a *different* secret. **Expect**: rejected.
5. Make `alice` an `appsec` member and have her try to approve her own new request. **Expect**: 403.
6. Expiry and the 24h window: covered by unit tests with a mocked clock (`timeutil.MockSet`).

### 4. Signature attribution (US4)

1. Add `required_signatures`. `alice` registers an SSH signing key and verifies it. She commits with `user.email=alice@personal.example`, which is not registered, signs with that key and pushes. **Expect**: accepted. The rule suite has `signatures[].signer.login == "alice"`.
2. Push an unsigned commit, a commit signed with an unregistered key, and a commit signed with `bob`'s key that names neither `bob` nor the pusher. **Expect**: rejected with results `unsigned`, `unknown_key` and `unrelated_account`.
3. Merge a PR with the instance signing key configured. **Expect**: accepted, signer recorded as `instance_key`.

### 5. Gitea Actions bypass (US5)

1. Add `{"actor_type":"gitea_actions","actor_id":0}` to `bypass_actors` and `refs/tags/v*` to the ref includes.
2. Add a workflow on tag push that commits `version.txt` and pushes to `main` with `${{ gitea.token }}`. Push tag `v2.4.0`. **Expect**: the workflow push is accepted, and Insights shows *bypassed by Gitea Actions*.
3. Trigger the same workflow from an untargeted branch. **Expect**: rejected.

### 6. Rule Insights (US6)

1. Filter `/acme/payments-api/rules/insights` by outcome *fail*, by actor and by branch. **Expect**: only matching rows, each with per-rule details.
2. Make `acme/billing` private and invisible to member `carol`. As `carol`, open `/acme/-/rules/insights`. **Expect**: no `billing` rows.
3. Run the admin dashboard task *cleanup_ruleset_insights* with `OLDER_THAN = 1s`. **Expect**: old rows are removed.

### 7. External check (US7)

1. Run a stub service on `127.0.0.1:9999` that verifies `X-Gitea-Signature-256` and replies `{"state":"failure","description":"policy X"}`. As the repo admin, add check `policy-gate` with its URL and a secret. **Test connection** shows the status and body. The secret is never shown again.
2. Require `ci/build` and external check `policy-gate` in the ruleset, then open a PR. **Expect**: `ruleset/policy-gate` = failure, and the merge is blocked.
3. Make the stub return 500, then return garbage. **Expect**: `failure` with up to 1 KB of the body in the details, after 3 retries for the 500.
4. Remove `loopback` from `ALLOWED_HOST_LIST` and restart. Saving or testing the check returns "host is not allowed by the instance configuration".
5. `POST /repos/acme/payments-api/statuses/<sha>` with `context: "ruleset/policy-gate"`. **Expect**: 422.

### 8. Operator controls

- Set `[ruleset] ENABLED = false` and restart. **Expect**: rulesets pages and API return 404, pushes are not evaluated, and the rulesets still exist after re-enabling.
- Set `MAX_RULESETS_PER_OWNER = 1`. A second ruleset returns 422 naming the limit.
- With `[audit]` enabled, create, update and delete a ruleset and decide a request. **Expect**: the matching audit events appear.
- With `[metrics] ENABLED = true`, `/metrics` exposes the `gitea_ruleset_*` series.
