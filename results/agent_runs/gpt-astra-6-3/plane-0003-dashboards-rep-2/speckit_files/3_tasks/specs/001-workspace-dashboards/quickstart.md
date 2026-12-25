# Validation guide

Run after implementation from repository root with Docker Compose, repository Node/pnpm, Python 3.12 and uv 0.12.21. Use disposable local data, a test SMTP inbox, the configured source encryption key and controlled HTTP fixtures. Configure the local API environment for these services before starting Compose.

```bash
./setup.sh
pnpm install --frozen-lockfile
(cd apps/api && uv sync --locked)
docker compose -f docker-compose-local.yml up -d --build
pnpm dev
```

Open web on port 3000, admin on 3001 and Space on 3002. Confirm API on 8000 and worker and beat-worker running. Enable the workspace rollout gate in the test fixture. Use separate browser profiles for owner, editor, admin, member and guest. Follow [interfaces](contracts/interfaces.md) and [state rules](data-model.md).

1. Check disabled navigation and direct access, then enable an empty workspace. Confirm Analytics remains usable. Create projects A and B with 12 and 8 high-priority open items respectively, all overdue in one state with distinct creation dates. Give owner both and guest only A. Build EMEA Ops with high-or-higher by state, overdue number and oldest ten. Expect 20, 20 and ten sorted rows. Move, resize, save range and reopen. Check all five Plane kinds, estimates and cycle progress against project records.
2. Verify private admin cannot read, editor can add throughput but cannot share, specific viewer cannot edit. Switch to workspace. Warm in both orders and compare guest totals of 12 and owner totals of 20 with drill-ins, table, PNG and CSV. Change personal filters, present for five minutes and observe refresh without navigation. Remove guest project access and expect empty even on warm reads. Duplicate as guest and verify independent ownership and settings. Reject widget 25 and row limit 51 atomically.
3. Test a private fixture before and after self-managed approval. Follow approved redirect, check header masking and origin isolation, select numeric path and verify trend and copied source. Exercise timeout, excessive body, missing path, text value and denied redirect before and after success. Expect unavailable then stale and recovery. Check all intervals and instance disable.
4. Schedule Monday 08:00 Europe/Warsaw to member and external inboxes. Compare separate owner reports, PNGs and displayed table CSVs. Unsubscribe one and check manual and scheduled delivery. Verify self-only preview preserves next_due. Reject sixth schedule and 21st external address. Advance test clock through both DST transitions and a missing monthly date. Replay a due job and verify single dispatch. Remove owner, verify suspension and transfer to narrower scope.
5. Publish and inspect signed-out HTML, network payloads and all files for aggregate-only content. Frame in each supported host. Rotate page link, verify existing embed survives and advance 365 days to verify expiry. Test each public switch, disable/re-enable and delete with warm files. Retired URLs must return no data. Check activity and metrics against actual actions.
6. In staging run 300 concurrent browser sessions on 12-widget boards at Monday 09:00. Measure navigation to populated widgets and embed paint p95 below 800 and 300 ms respectively and ≥90% valid peak hits. Time a sweep of 20,000 recently opened boards including public-only openings, excluding older controls. Require completion within five minutes and scheduled dispatch within two minutes under load. Confirm ten-minute expiry and immediate edit invalidation. Observe five leads independently build, share and reopen. Require four to confirm weekly usefulness.

Run checks in another terminal. Tear down only the isolated test stack with volume removal.

```bash
pnpm --filter @plane/blocks test
pnpm --filter=@plane/i18n sync:check
pnpm check
docker compose -f docker-compose-test.yml up --build --abort-on-container-exit --exit-code-from api-tests
docker compose -f docker-compose-test.yml down -v
docker compose -f docker-compose-local.yml down
```

Expect passing unit, API contract, integration, locale, formatting, lint and type checks. Include regression coverage for Analytics scope and concurrent limit enforcement.
