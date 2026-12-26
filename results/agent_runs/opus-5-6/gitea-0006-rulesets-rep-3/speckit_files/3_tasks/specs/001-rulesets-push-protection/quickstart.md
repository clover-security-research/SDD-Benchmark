# Quickstart: Validating Rulesets & Push Protection

Interfaces are defined in [contracts/](./contracts), entities in [data-model.md](./data-model.md).

## Setup

```bash
make build
./gitea web    # http://localhost:3000, SQLite
```

For external checks on the same machine, set `[security] ALLOWED_HOST_LIST = loopback`. For metrics, set `[metrics] ENABLED = true`.

Create organization `acme` with owner `olivia`, repository admin `adam`, contributors `sam` and `rita`, and team `reviewers` (`rita`, `sam`) with read access. Create repositories `shop` and `sandbox-demo` with a `main` branch. Set `OWNER_TOKEN`, `ADAM_TOKEN` and `API=http://localhost:3000/api/v1`.

```bash
curl -X POST "$API/orgs/acme/rulesets" -H "Authorization: token $OWNER_TOKEN" -H 'Content-Type: application/json' -d '{
  "name": "Baseline", "target": "branch",
  "conditions": {"repository_name": {"include": ["*"], "exclude": ["sandbox-*"]}, "ref_name": {"include": ["~DEFAULT_BRANCH"], "exclude": []}},
  "rules": [{"type": "deletion"}, {"type": "non_fast_forward"}, {"type": "push_protection", "parameters": {}}],
  "bypass_reviewer_team_ids": [<reviewers team id>]
}'
```

**Expected**: 201 with `"enforcement": "evaluate"`.

## Scenarios

Use the example AWS key ID `AKIAIOSFODNN7EXAMPLE` as the test secret.

| # | Do | Expect |
|---|---|---|
| 1 | As `sam`, push the secret to `shop` `main` while in Evaluate | Accepted. Insights shows `evaluate-fail` |
| 2 | Set the ruleset to Active and push another commit with a new secret | Rejected in the [documented format](./contracts/git-push.md). `main` is unchanged |
| 3 | Push the same to `sandbox-demo` | Accepted, nothing recorded |
| 4 | Add a secret in one commit, remove it in the next, push both | Rejected |
| 5 | Commit `*.env -diff` to `.gitattributes`, then push a secret in `a.env` | Rejected |
| 6 | Push a secret to an uncovered branch, then squash-merge its pull request | Merge rejected with the same finding and a blocked push link |
| 7 | Open the blocked push page as `sam`, `rita`, another reader, and signed out | Shown, shown, 404, 404 |
| 8 | Push with `-o ruleset.bypass-reason="test fixture"`, twice | One pending request. `rita` is notified and gets an email |
| 9 | As `sam`, who is also a reviewer, approve the request | 403 |
| 10 | As `rita`, approve. `sam` amends the commit and moves the secret to another file, then pushes | Accepted. Insights shows *bypassed (request #N)* |
| 11 | `sam` pushes a different secret | Rejected |
| 12 | As `adam`, edit the ruleset, rename `shop` to `sandbox-shop`, and change the default branch in the web UI and with `PATCH /repos/acme/shop` | All refused |
| 13 | Delete and rename a covered branch in the web UI and API | Rejected and recorded |
| 14 | Use "Update branch" on a pull request whose head branch is covered by *Require a pull request* | Rejected |

**Signatures**: with *Require verified signatures*, push commits signed with a registered and proven SSH key and an unknown committer email (accepted), an unproven key (rejected), and the committer email of another account (rejected as signer mismatch).

**Actions**: add `gitea_actions` to the bypass list. A tag on `main` that runs `release.yml` can push to `main`. The same workflow edited on an unmerged branch cannot.

**External checks**: register a check that points to a local test server. Return each response from the [contract](./contracts/external-check.md) and compare the status, the merge box and the excerpt as reader and admin. Redirect to an address outside the allow list and confirm that no request arrives there.

**No leaked values**: after the scenarios, this must print nothing:

```bash
sqlite3 data/gitea.db .dump | grep AKIAIOSFODNN7EXAMPLE
grep -r AKIAIOSFODNN7EXAMPLE log/
```

Scenario 1 stores the secret in git itself, which is expected.

## Automated checks

```bash
go test ./modules/secretscan/ ./models/ruleset/ ./services/ruleset/ ./services/externalcheck/ ./services/asymkey/
make test-integration#TestRuleset
GITEA_TEST_E2E_FLAGS='tests/e2e/ruleset.test.ts' make test-e2e
make test-migration
make lint-go lint-js lint-templates swagger-check
```

**Performance (SC-007)**: push 50 commits with 1,000 changed lines to a branch covered by five rulesets with all rules, 20 times, and compare with the feature turned off. 95% may take at most 1 second longer.
