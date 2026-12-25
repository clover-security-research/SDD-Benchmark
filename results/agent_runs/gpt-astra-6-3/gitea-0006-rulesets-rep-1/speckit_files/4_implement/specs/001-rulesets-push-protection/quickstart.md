# Validation after implementation

Use a disposable checkout and instance with Git LFS, Go and frontend prerequisites from [build setup](../../docs/build-setup.md). Follow [testing](../../docs/testing.md) for SQLite and browser setup. Run from repository root.

```sh
make help
make build
go test ./services/ruleset/... ./models/ruleset/...
make test-integration
make test-e2e
```

During implementation run make fmt after Go edits, make tidy for go.mod changes, make generate-swagger for API edits and make lint-go, make lint-js, make lint-css and make lint-templates for touched areas. Exercise fresh and upgraded databases per the testing guide.

## Trial and activation

Create organization acme, repositories app, lib and sandbox-demo with main initialized, a writer, a repository admin and a separate reviewer team. Configure test mail capture. Set BASE to the instance URL and TOKEN to an owner API token. Save the [example](contracts/interfaces.md) as release.json with the actual team ID.

```sh
curl -fsS -H "Authorization: token $TOKEN" -H 'Content-Type: application/json' \
  --data-binary @release.json "$BASE/api/v1/orgs/acme/rulesets"
```

As writer push an empty commit to main in each clone. Expect two trial violations and no sandbox entry. Activate in organization settings. Repeat and verify rejection in app and lib even with a permissive local policy. Try downgrading as local admin through both interfaces. Expect refusal. Merge a PR with one eligible approval and both green contexts. Repeat after removing approval or changing head and expect a block. Check a signed alternate-email commit and an unsigned intermediate commit separately.

## Rejection and review

On a separate unrestricted test branch named fixture, apply an Active secret-only policy with reviewer team and custom regex `DEMO_[0-9]{8}`. In a writer clone run the following against an existing remote fixture branch.

```sh
git switch fixture
git pull --ff-only
mkdir -p deploy
echo DEMO_12345678 > deploy/env.sh
git add deploy/env.sh
git commit -m 'Add synthetic fixture'
git rm deploy/env.sh
git commit -m 'Remove synthetic fixture'
git push -o ruleset.bypass-reason="test fixture" origin HEAD:fixture
git ls-remote origin refs/heads/fixture
```

Expect unchanged remote, first commit and line 1 in rejection, original value only on pusher page and two masked notification channels. Race denial against approval. Verify one decision, then repeat with a fresh rejection and approve. Amend tip and push twice within grant. Use an injected test clock at exactly 24 hours and seven days to verify [expiry](data-model.md). Repeat without grant in another clone, remove both unpublished commits by starting again from origin/fixture and push a clean commit.

## Cross-path checks

- Repeat blocked changes via SSH, HTTP, web and content API. Push matching branch and tag together with one blocked, including a case spanning 501 refs. Verify all decisions and no movement. Cover creation, forced rewrite, deletion, binary and exact size boundary. Verify legacy protections still block exempt actors.
- Run an Actions release with automatic token listed on both policies, then only on tag. Expect branch failure only in second run. Check ordinary account, scoped deploy credentials and changed memberships.
- Use a local HTTP fixture implementing the [protocol](contracts/checks.md). Test sample, success, pending, failure, malformed body, timeout, redirects and retry exhaustion. Verify preview limits, stale head rejection and owner confirmation after replacement. Check a same-name ordinary status cannot satisfy the service.
- Combine all four Insights filters as anonymous reader and organization member lacking private access. Delete policy and advance retention clock. Verify history before purge and removal after. Check audit, metrics, cap at 75, independent built-in switch, global disable and no-policy baseline.

## Release evidence

Run all 40 synthetic detector fixtures and supported alternate-email signature cases with zero misses. Apply one policy to 100 matching and ten excluded repositories. Require exact coverage and trace every automation and grant use. Have ten pilot contributors locate and explain remediation unaided, requiring nine successes. At day 90 measure organizations with Active organization rulesets among measured organizations above 50 repositories (at least 60%). Divide clean first successful retries by all resolved secret rejections (above 80%), counting each rejection once. Use aggregate counts only.
