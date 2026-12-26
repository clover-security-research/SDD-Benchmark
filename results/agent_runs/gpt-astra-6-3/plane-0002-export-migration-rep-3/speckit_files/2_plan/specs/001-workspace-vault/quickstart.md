# Vault validation after implementation

Use disposable installations with PostgreSQL, broker, worker, Beat and private versioned storage. From the repository root with Docker Compose, pnpm and the pinned uv installed, run setup once on a fresh checkout. The Vault tests and integration fixtures described here are planned.

```bash
./setup.sh
docker compose -f docker-compose-test.yml run --rm --build api-tests pytest plane/tests/unit plane/tests/contract/app -k vault
docker compose -f docker-compose-test.yml down -v
pnpm check
pnpm --filter=@plane/i18n sync:check
```

For browser validation configure test Grants and verified identity providers, two trusted instance identities, managed test keys, audit receiver, approved public HTTPS test destinations and [published limits](contracts/api.md). Enable Vault on source and clean target only. Start each backend with `docker compose -f docker-compose-local.yml up --build` and run `pnpm dev` in another terminal. Use separate hosts for cross-instance checks. Open workspace settings → Exports on port 3000.

1. Seed two admins, member, outsider, custom role, projects, linked issues, pages, comments, a deleted parent and shared and exclusive assets. Save expected live IDs, links and checksums. Submit simultaneous exports and edit after snapshot. Expect one active manual job and an independent second workspace job. Compare recovered [inventory](contracts/archive.md) to baseline. Interrupt a worker and omit a segment in separate runs. Expect no partial publication or completion webhook and successful retry after lease cleanup.
2. Resume a range on another device as the same member at minute nine. Check unchanged expiry, denial at minute ten, after revocation, under stricter policy and across scopes. Verify scoped recovery succeeds only with customer request, operator and case. Inspect sanitized audit history and one logical completion event.
3. Set UTC `0 2 * * *` with 30 days. Pause, resume and advance fixture clock through 31 daily completions including a concurrent manual run and replayed tick. Expect 30 accessible scheduled backups. Check all four destination types, bad credentials, local retrieval, overdue deletion alert and independent customer retention against [state transitions](data-model.md).
4. Clone twice from upload. Compare fresh IDs, caller admin, rewritten links and independent bytes. Reject existing name. Migrate by upload and URL into separate clean targets. Compare preserved IDs, unrelated data, reviewed grants, older schema conversions and pending invitations. Replay publication and check for duplicates.
5. Exercise source-only and target-only approvals, lost rights before commit, conflicting identities, roles and IDs, altered bytes, extra entries, unsafe paths and excessive helper depth or work. Expect safe errors and zero visible changes. With instrumented transport assert zero prohibited connections on mixed DNS, address changes and redirects. Verify sixth rolling-hour start and simultaneous target fetch are blocked, then retry after indicated delay. Exceed each streaming and unpacking limit separately.
6. Record hardware, worker count, fixture seed, comment count, asset sizes and queue delay for 100,000 issues. Require readiness under 20 minutes and zero fidelity or authorization failures. Have ten representative admins export, schedule and identify delivery outcome unaided. Require nine successes. At day 90 measure distinct eligible enterprise workspaces with active schedules divided by all eligible enterprise workspaces, target at least 60%.
