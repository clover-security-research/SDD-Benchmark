# Deployment environments validation guide

Run these scenarios after implementation. Use the checkout's Go toolchain, pnpm and Playwright prerequisites in [development](../../docs/development.md) and [testing](../../docs/testing.md). Build and start a disposable SQLite instance with an Actions runner and an independent audit checkpoint destination. Create a private test repository, a separate fork, an administrator, a deployment initiator and two independent reviewers with repository write access. Use synthetic credentials and workflow assertions that report pass/fail without printing values.

```sh
make help
TAGS="bindata sqlite sqlite_unlock_notify" make build
./gitea web --config custom/conf/app.ini
```

Use a local instance config. Start with the shipped default, then set `[actions] ENVIRONMENTS = true` and restart for the enabled scenarios. Register a runner and match workflow labels to it. Use a job per target with `environment: staging` or `environment: production` and a control job with no environment. See the [interface contract](contracts/interfaces.md) for settings and API inputs.

| Scenario | Action and expected result |
|---|---|
| Flag and scope | Run while disabled, then configure distinct staging/production variables and a same-named repo and environment secret. Test both targets and the control job. Targeted jobs fail explicitly while disabled, and eligible runs after enablement see only their own overlay. An unknown target fails. Secret list responses expose names only. |
| Trust and refs | Approve a fork workflow using the existing workflow approval UI and target production. Push an allowed tag and a disallowed branch with the same short name. The fork and branch cannot receive an environment task payload, and the branch emits no review notification. |
| Quorum and wait | Configure two reviewers and a timer, trigger parallel or matrix production jobs, then inspect pinned evidence. Try initiator approval, one reviewer, duplicated team/user membership and an independent second reviewer. Only the selected attempt becomes eligible after the timer. Verify per-item batch results, reject a sibling and cancel another. |
| Recheck and retry | Remove one reviewer's access before claim and edit protection before trying another release. Expect a hold and invalidation respectively. Fail a released job intentionally and retry unchanged, then repeat after a protection change or using an excluded retry requester. Verify eligibility and provenance and a fresh timer. |
| Recovery and integrity | Restart during a hold and allow its timer to elapse. Verify a single claim and terminal audit record. Filter by action family, trace every attempt and verify checkpoints. On a disposable copy change an event, remove one in the middle and truncate the tail. Each unauthorized change is detectable. Confirm authorized expiry still verifies. |
| 1.29 | Activate a shared target after resolving a collision. Use a local HTTPS test integration allowed by outbound policy. Check authenticated approval, rejection, unavailable/disallowed destinations, repeated and stale decisions, emergency reason requirements and history provenance. |

Run repository suites relevant to the change.

```sh
go test ./models/actions ./services/actions ./models/audit ./services/audit ./modules/actions/jobparser
make test-integration
make swagger-validate
make test-e2e
```

During pilot validation, time first-time protected target setup and audit reconstruction. Compare started production jobs against gate and override evidence and derive hold durations from persisted timestamps.
