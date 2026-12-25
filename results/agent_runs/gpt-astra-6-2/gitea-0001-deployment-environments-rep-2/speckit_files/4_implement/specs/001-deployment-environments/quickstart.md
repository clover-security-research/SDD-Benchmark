# Quickstart — Deployment environments and approval gates

Run these checks on the implemented release using a disposable Gitea instance and synthetic values. The feature defaults to off.

## Build and establish the baseline

Install the Go and Node.js versions declared in `go.mod` and `package.json`, Make, Git and Git LFS. SQLite works without an external database. From the project root run:

```sh
make help
make build
make 'test-integration#TestForkPullRequestApprovalNotBypassedByPriorApproval'
make 'test-integration#TestCreateTaskForRunnerConcurrentClaim'
make 'test-integration#TestActionsRerun'
./gitea web
```

The three existing regression tests should pass. Complete local installation, enable Actions in the test repository, and attach a runner advertising `ubuntu-latest`. Prepare a release author, two distinct designated reviewers with repository write access, an administrator and an authorised auditor. Use a repository owned by an organisation for the sharing checks. [Build prerequisites](../../docs/build-setup.md) · [Testing guide](../../docs/testing.md)

## Prove isolation at the runner boundary (1.28)

Commit the following as `.gitea/workflows/deploy-check.yml` on a branch named `release/demo`. Each job asserts a value without printing it. Set the repository variable `TIER` to `ordinary` and leave the repository and organisation secret `MARKER` unset.

```yaml
name: Deployment check
on: [push, pull_request]
jobs:
  ordinary:
    runs-on: ubuntu-latest
    env:
      TIER: ${{ vars.TIER }}
      MARKER: ${{ secrets.MARKER }}
    steps:
      - run: test "$TIER" = ordinary && test -z "$MARKER"
  staging:
    runs-on: ubuntu-latest
    environment: staging
    env:
      TIER: ${{ vars.TIER }}
      MARKER: ${{ secrets.MARKER }}
    steps:
      - run: test "$TIER" = staging && test "$MARKER" = staging-canary
  production:
    runs-on: ubuntu-latest
    environment: production
    env:
      TIER: ${{ vars.TIER }}
      MARKER: ${{ secrets.MARKER }}
    steps:
      - run: test "$TIER" = production && test "$MARKER" = production-canary
```

1. Push with the default configuration. The ordinary job succeeds. Both targeted jobs report unavailable protection and stop. Environment administration is unavailable.
2. Set `ENVIRONMENTS = true` in the active `app.ini` under `[actions]` and restart Gitea. Configure the independent durable authorisation receipt journal described in [research.md](research.md). In Settings → Environments create staging and production. Give each a variable `TIER` matching its name and secret `MARKER` equal to its synthetic canary above. Confirm that listing or editing shows the saved secret's name only. Verify the journal receipt for the creation event. Permit branches matching `release/*` in production, set the wait to ten minutes, and require both reviewers.
3. Push a new commit. Staging and ordinary finish independently. Production shows `awaiting_approval` and its unsatisfied gates. Its job has no runner task yet. Check both reviewers' notifications. Inspect the job, target, workflow revision, commit and absent first-deployment baseline before approving.
4. Both reviewers approve before the deadline. One person approving twice must still count once. Check the gate details before and at expiry. Production can start exactly once after ten minutes from entry and passes the value assertions. For automated checks advance the test clock to either side of the deadline and observe claim results directly.
5. Push a tag named `release/demo` pointing at the same SHA. Its production job is denied. Open a pull request from a fork and approve its checks. Verify the parent environment jobs receive no parent environment values. A misspelled target must also stop. Inspect runner claims in integration tests to verify that each job receives only its intended values; verify masking with a synthetic value referenced indirectly in a separate fixture.

## Review, retry and audit (1.28)

- Push another release and inspect the comparison against the previous successful production SHA. Reject it and try a late approval. It stays rejected and cannot become the next comparison baseline.
- Open three held attempts. From the environment page select two, inspect both commits and submit a decision. Confirm two individual results and one untouched attempt. Repeat with one selected attempt cancelled after preview. The other selection still gets its own result. Repeat the review through the API commands below and compare per-attempt results with the run page.
- Remove one approving reviewer's write access before the timer expires. The original vote remains attributable but quorum is outstanding. Try voting as the initiator, rerun requester and identifiable change author. Edit the policy while held and confirm fresh evaluation and review. Delete the environment and recreate its name. The original attempt stays stopped.
- Fail an approved job after it starts, then retry from its run page. Confirm reused votes appear only when the complete identity and current independent quorum are proven. Change a workflow input or artifact identity, or omit verifiable identity, and require fresh approval. Every retry has a new attempt and clock.
- With a disposable integration database, race the final vote, timer and two runner claims. Expect one authorised start. Inject a failure when persisting authorisation and expect zero task deliveries until durable evidence is available. Cancel a held attempt and deliver its previously scheduled wake-up. It stays cancelled.
- Filter the audit view by `actions:environment`. Reconstruct a success and rejection by SHA, attempt, policy, decisions, actors and times after a policy edit and deletion. Include setting and value changes, held entry/exit and the no-approval case. Inspect the event payloads for secret values. In a copied audit store, alter or delete an event and confirm the integrity verifier reports failure. [Data model](data-model.md)

Use a repository API token for an eligible reviewer and set `API` to the repository API root, e.g. `http://localhost:3000/api/v1/repos/demo/service`. Set `ENV_ID` to the environment ID. Read the run, attempt and current policy revision from the selected pending item before submitting.

```sh
curl --fail-with-body -H "Authorization: token $TOKEN" "$API/environments/$ENV_ID/pending"
curl --fail-with-body -X POST -H "Authorization: token $TOKEN" \
  -H 'Content-Type: application/json' \
  --data "{\"decision\":\"approve\",\"policy_revision\":$REVISION}" \
  "$API/actions/runs/$RUN/deployments/$ATTEMPT/decision"
```

## Shared and external approvals (1.29)

Share an organisation environment with two repositories and leave a third outside its audience. Check that administrators of the first two cannot weaken the rules or create a local shadow, an existing collision blocks deployment, and the third cannot deploy. Queue an attempt in each authorised repository. Configure an approved test endpoint and inspect both request payloads and decision evidence using the [contracts](contracts/).

Approve one request and reject the other. Check independent histories, commit identity and secret-free payloads. Repeat with duplicate, unauthenticated, mismatched and stale callbacks, a disallowed redirect, and a silent service. Outstanding requests remain visible and only a valid matching decision counts. Retry a failed deployment and verify a fresh external request. As an instance administrator waive a pending review for one attempt with an incident reason. Check its history for actor, reason and specific waivers. Ordinary administrators must be denied, and no waiver can authorise a disallowed source, restore a rejected attempt, or carry to a retry.

## Pilot acceptance

| Measure | Evidence and pass condition |
| --- | --- |
| SC-001 | Across isolation scenarios, inspect runner payloads and task creation. Zero incorrect environment deliveries. |
| SC-002 | Join each pilot production start to its gate evidence by attempt. Every gated start has recorded satisfaction or an authorised waiver. Report counts of gated, ungated and total production starts. |
| SC-003 | Time an auditor reconstructing sampled attempts using the filtered log alone. Every sample identifies commit, outcome, decision makers and times within five minutes. |
| SC-004 | For each completed or cancelled held attempt sum the durations of all held intervals. Confirm every such attempt has a measured duration and report median and 95th percentile per environment. |
| SC-005 | Give five reviewers individual attempts with a known successful baseline. At least four distinguish the proposed changes and make the assigned decision without assistance. |


## Verification in this checkout

Both additive migrations passed on SQLite, PostgreSQL, MySQL and SQL Server. The runner isolation fixture released staging, a same-repository reusable job, and an ordinary sibling, withheld production, and found zero incorrect marker deliveries. The external approval fixture recorded one gated production start with an explicit wait waiver, zero ungated production starts, and one task. In that run the sole production hold opened and closed in the same stored second, giving a median and p95 of 0 seconds (one observation). The controlled-clock test separately measured a 60-second hold and checked the release boundary.

The runner received the staging canary through its normal secret-masking input. The integration harness inspects payloads and does not execute shell steps on a standalone runner.

The batch-review browser scenario passed in Chromium, Firefox and WebKit. Auditor reconstruction time and the five-person reviewer acceptance rate require human pilot observations.
