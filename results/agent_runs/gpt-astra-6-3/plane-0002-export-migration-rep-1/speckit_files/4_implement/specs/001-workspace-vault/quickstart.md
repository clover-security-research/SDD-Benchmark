# Vault validation after implementation

Use Docker Compose, repository Node and pnpm versions and an isolated checkout. Run from repository root. The Vault suites and fixtures below are planned implementation outputs.

```bash
./setup.sh
pnpm install --frozen-lockfile
docker compose -f docker-compose-test.yml run --rm --build api-tests pytest plane/tests/unit/vault plane/tests/contract/vault plane/tests/smoke/vault
pnpm --dir apps/web exec vitest run vault
pnpm --filter=@plane/i18n sync:check
pnpm check
docker compose -f docker-compose-test.yml down -v
```

Use disposable test volumes only. Require nonempty passing suites. For browser trials run `docker compose -f docker-compose-local.yml up --build` and `pnpm dev` in separate terminals. Open localhost:3000. Provision enabled source and target, disabled control, admin, limited member and outsider. Configure test custody, Grants, quota, audit receiver, private storage, worker and Beat. Use a second trusted instance for transfer. Use synthetic data and controlled HTTPS destinations.

1. In workspace settings → Exports, submit twice concurrently. Close and reopen. Expect one manual job. Interrupt a worker and fail a required file read separately. Verify [job transitions](data-model.md), no partial downloads and one completion event per success. Confirm legacy export still works on disabled control.
2. Compare two member sessions at issuance, nine minutes and ten minutes against [API rules](contracts/api.md). Check status alone never renews. Remove membership and try foreign job IDs. Inspect audit records and logs for all outcomes and absence of usable secrets. Recover through each custody route independently and deny self-approval.
3. Schedule 0 2 * * * UTC during a manual run. Advance fixture clock across duplicate ticks, pause, resume and day 30. Verify independent copies, usage and exact expiry even while paused. Repeat delivery for each destination type after simulated outage. Compare encrypted bytes. Simulate mixed DNS, changed answers and redirects with fake transport and assert no prohibited connection.
4. Clone twice, then migrate by upload and URL to separate clean targets using both [bundle versions](contracts/bundle.md). Compare every row, relation, transformed value, role, invitation and file digest with golden inventory including deleted-parent exclusions. Check fresh versus preserved IDs and unchanged unrelated data. Replay completion and verify unchanged counts.
5. Exercise every bundle rejection rule, slug and deleted-ID conflicts, ambiguous identity, revoked admin before commit and forced final transaction failure. Expect zero visible changes or sent invitations. Confirm unauthorized starts perform no retrieval. Test simultaneous fetches and sixth rolling-hour start across operators and targets, then retry at indicated time.
6. Record submission-to-ready time, attachment volume, queue depth, capacity and peak memory on the fixed 100,000-issue partner fixture. Require under 20 minutes, zero fidelity or access failures and all deadlines met. Observe six partner admins unaided through export, schedule and restore with outcome identification. Require five successes. At day 90 divide distinct enabled enterprise workspaces activating schedules by enabled enterprise cohort size and require at least 60%.

## Operations and rollback

1. Apply the generated migration and deploy matching API, worker and Beat revisions. Keep `VAULT_COHORTS` empty initially. Use a dotted zero-argument `VAULT_ADAPTER_FACTORY` returning `plane.utils.vault.adapters.Integrations.configure(...)`. Configure separate private versioned archive and asset buckets, dedicated workspace and recovery KMS keys, an asymmetric signing key, enrolled signing keys and recipient encryption keys. Disable public object ACLs. The asset service must authorize committed file references. Provide sufficient encrypted scratch space and set proxy upload limits for the agreed input profile.
2. Provide application access, entitlement, audit, transactional quota and Grants integrations. Require an affirmative readiness check for each. Bind source receipts to verified actors, source manifest digest, archive and recipient. Grants must snapshot verified identities and definitions, validate assignment authority, defer pending access and enqueue invitations transactionally. Reserve and extend quota before part writes. Convert reservations within the publication transaction. Use newest-first Fernet secret versions and retain older versions for existing sealed rows. Do not put credentials in endpoint URLs.
3. Provision each workspace's config and use `custody.provision` with distinct primary and recovery KMS keys before enabling its cohort. Keep historical custody rows and keys through the last recovery obligation. Verify restore, download cutoff, revocation, audit receivers and a failed upload in staging. Start with enterprise design partners, qualify self-managed 1.11 next and Cloud last. Block expansion on any missing readiness, fidelity, access or timing evidence.
4. For rollback disable creation in the access adapter, clear rollout cohorts and pause job consumption. Wait for any open publication transactions to drain. Preserve the ledger, trust records, historical keys and object versions. Continue Beat maintenance, audit delivery, expiry and staging reconciliation. Restore publication only after validating the affected cohort.
5. For the local performance baseline run `VAULT_SCALE=1 uv run pytest plane/tests/smoke/vault/test_scale.py` from apps/api against isolated PostgreSQL. It creates 100,000 issues and measures encrypted assembly with test adapters. Qualify against signed partner bundles, real attachments, broker, KMS and private storage separately.
