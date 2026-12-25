# Validation after implementation

Use a disposable checkout with the go.mod toolchain, Git, Node and pnpm per [development guide](../../docs/development.md). Use local SQLite, a test mail sink, registered test signing keys, Actions runner and a permitted partner fixture implementing the [protocol](contracts/external-checks.md). Use synthetic matches only.

```sh
make help
make build
make test-migration
make test-integration
./gitea web
```

Complete local installation. Create org lab, owner, repository admin, contributor, two designated reviewers and a member without private access. Initialize public app, private api and sandbox-demo with main. Grant contributor write access. Set BASE to the instance URL and TOKEN to an authorized owner token. Save the [example body](contracts/interfaces.md) as production.json.

```sh
curl -fsS -H "Authorization: token $TOKEN" -H 'Content-Type: application/json' \
  --data-binary @production.json "$BASE/api/v1/orgs/lab/rulesets"
curl -fsS "$BASE/api/v1/repos/lab/app/rulesets"
```

1. **Fleet.** Confirm inherited read-only policy in app and api and absence in sandbox-demo. Push directly in Evaluate and see evaluate-fail only in Insights. Activate via owner settings. Repeat over SSH, HTTP, web and REST and verify unchanged tip. Try local inherited edit as admin and expect refusal. Require two approvals locally. A signed PR with ci success needs both approvals and legacy protections. Rename, transfer and change default branch to confirm live targeting.
2. **History.** Before creating topic, configure an Active local policy targeting topic with only custom expression DEMO_RULESET_[0-9]{8} and reviewer teams. From a clean contributor clone run the following.

```sh
git switch -c topic
git push -u origin topic
git rev-parse HEAD
printf '%s\n' DEMO_RULESET_12345678 > fixture.txt
git add fixture.txt
git commit -m 'test: add synthetic fixture'
git rm fixture.txt
git commit -m 'test: remove synthetic fixture'
git push
git ls-remote origin refs/heads/topic
```

Expect rejection, unchanged printed tip, first commit and line 1 on the linked page. Inspect logs, stored evidence, API, mail and UI for absence of the literal. On this disposable branch replace the two unpublished commits with clean history.

```sh
git reset --soft HEAD~2
git commit --allow-empty -m 'test: clean retry'
git push
```

Expect pass with separate failed and accepted attempts. Repeat with binary and oversized files and verify unscanned evidence. Exercise roots, merge commits, force updates, known-history creations, deletions and same-name branch/tag batches.

3. **Review.** Add another matching fixture and run `git push -o ruleset.bypass-reason="test fixture"`. Expect rejection and two reviewer notifications. Race approve and deny via the decision endpoint and expect one 200 and one 409. With approval amend and push twice on topic, checking the request number each time. Test denial, another actor and another targeted branch separately. Advance injected test time to exactly seven days pending and 24 hours approved and assert no authority.
4. **Automation.** Publish branch and tag via repository workflow token with Actions listed on both. Verify attribution, ordinary actor rejection and denial when a second Active policy lacks the exemption. Compare valid alternate-email signatures with invalid familiar-email signatures for each supported key family.
5. **Partner.** Register and test the fixture. Verify signed sample and 4096-byte preview without status. Bind through owner settings. Succeed on one PR head then change it and return malformed JSON. Expect blocked merge, inert preview at most 1024 bytes and no relief from stale or same-name ordinary success. Verify four transient attempts, redirect limits, pending refresh and recovery on current success. Remove and recreate the service and confirm owner rebinding is required.
6. **Visibility and upgrade.** Compare anonymous public filters with member results across public and hidden private repositories, including counts and options. Exercise each filter and their intersection. Confirm audit events and metrics, default upgrade behavior, disabled switches, rejection of policy 76 and cleanup after 180 days using test clocks.

## Release evidence

Repeat fleet selection across 340 repositories with a known inclusion manifest. Compare exact sets after one owner save and require zero successful downgrades. Require all catalog positives blocked, alternate-email valid signatures accepted and all authorized releases traceable and successful where other gates pass. Within 90 days of GA measure organizations with an Active ruleset among those with more than 50 repositories (target at least 60%). Divide clean non-bypassed next accepted pushes by resolved block groups as defined in the [model](data-model.md) (target above 80%).

## Local implementation run (2026-12-25)

SSH and smart HTTP use receive hooks. Browser, REST, Actions and merge pushes using managed Git share those hooks. Branch rename and deletion and release tag writes have separate checks at the mutation site.

One cold SQLite run of TestGitPush/VisibilityOption passed on each tree. HEAD took 3.75 s for the subtest and 15.50 s for the process with 150200 KiB peak RSS. The unconfigured feature took 6.32 s and 65.73 s respectively with 147368 KiB peak RSS. Migration and build jobs overlapped these runs. Repeat under isolated load before drawing latency conclusions.

Focused API and review tests passed on SQLite, PostgreSQL, MySQL and SQL Server. MySQL used local indexing and SQL Server used local storage. SQLite, MySQL and SQL Server migration tests passed. The disposable MySQL server used relaxed disk flushing during the second fixture. PostgreSQL 14 and the newer PostgreSQL server completed the upgrade but failed the subsequent all-table recreation at access_token_pkey. A real smart HTTP receive verified rejected Active and published Evaluate attempts.

Before beta, obtain the ranked detector list and versioned positive and negative cases. The synthetic selector exercise does not establish rollout performance across 340 repositories. At GA record the eligible organization cohort and start tracking resolved blocks. Review SC-001 and SC-002 weekly and report both at GA plus 90 days.
