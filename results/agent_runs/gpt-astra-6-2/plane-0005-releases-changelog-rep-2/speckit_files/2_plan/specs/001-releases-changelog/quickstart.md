# Release validation quickstart

Run after implementation, from the repository root. Use Node and pnpm versions in package.json, Docker with Compose v2, an isolated workspace, an accepting mail capture service and a webhook receiver that records delivery IDs. Point the instance email settings at the capture service. Use a test clock for scheduled transitions and a private test image source explicitly approved by the operator and workspace.

```bash
./setup.sh
pnpm install --frozen-lockfile
docker compose -f docker-compose-local.yml up -d --build
pnpm dev
```

Use Web on port 3000, Admin on 3001, Space on 3002 and the API on 8000. Keep worker and beat running. Enable Releases and separately enable distribution in workspace settings. Configure a feedback project with Intake, label rules and an Enterprise audience.

1. **Assemble (SC-001).** Create five projects with 46 distinct items, owner Sam in two projects, member Priya, a non-owner approver, guest and a second workspace. Time Sam creating Web 3.8.0 and pasting identifiers plus a repeated link and an unknown reference. Expect under five minutes, 46 rows, one unresolved result, picker limited to two projects. Paste 501 inputs and verify count unchanged. Test v1 with Sam's key, a guest key and an unrelated workspace. Remove a shared item after inviting Priya and verify its backport association survives.
2. **Author (SC-002).** Use a feature-labeled item with a handwritten note and an unlabeled item without a description. Verify New and Other, title-only fallback and draft label. Reorder entries and edit a cross-project note. Open detail and peek as a contributor and verify attribution and shared text. Try 2,001 visible characters and a 41-character version. The previous values survive. Verify Priya cannot edit unrelated project fields. Add upload, pasted image, approved wiki image, generic MIME image and an unreachable image. Inspect safe per-image results.
3. **Review and launch (SC-003, SC-006).** Submit, return with reason, resubmit and approve as independent approver. Compare direct publishing for 3.8.1 and required review for 3.8.0 and free text. Schedule 09:00 Europe/Oslo, unschedule and verify prior status, then reschedule. Try 2027-03-28 02:30 (gap) and 2027-10-31 02:30 (overlap requires offset). Polish a scheduled note. Open the same link signed in and anonymously, including screenshot URLs. Only authorized preview shows the ribbon and new text. Seed one confirmed and one pending subscriber and a webhook capture endpoint. Advance through due minute and run two due scans concurrently. Expect one edition, attributed activity, public page/feed/widget during the minute, one eligible email and one webhook receipt. Repeat after worker restart. Check that editing the underlying issue leaves frozen notes unchanged and the wiki image renders without origin access.
4. **Boundaries and lifecycle (SC-004).** Target release, section and entry to overlapping and disjoint groups. Alternate anonymous, Enterprise, nonmatching, expired-token and signed-in staging readers at the same URLs, then sign out. Inspect HTML, JSON, RSS, email, images, redirects, headings and counts. Hidden material leaves no metadata. Publish 51 public releases and over 20 eligible entries interleaved with restricted material. Verify feed and panel limits after filtering. Rotate key with warm cache, repeat entries request with old key and expect rejection. Correct version, check redirect and stable unread/delivery counts. Archive and expect 404 on both slugs and associated asset.
5. **Reader actions (SC-006).** Confirm inside and outside the 48-hour window. Unsubscribe and publish again. Confirm only active, confirmed subscribers receive public notes. Open a panel, revisit as the same identified reader on another browser, change emoji twice and submit feedback twice with one request ID. Expect read state to persist, one current reaction and one attributed pending Intake item with a release link. Anonymous feedback is denied.
6. **Edge and rollout (SC-005).** Rehearse against the deployed delivery edge with a warmed working set, interleave public reads, private reads and key rotations, and record sample size, identity mix and hit/miss/bypass counts. Report p95 page TTFB <200 ms, p95 widget reads <150 ms and widget cache hits ≥95% with denominator and private bypasses visible. Repeat isolation assertions during load. Verify cloud eligibility either side of both rollout dates and instance-admin disable on self-managed 1.15. Compare publication, paste, handwritten share, lifecycle time, channel reach and interaction metrics with fixture counts.

Run repository checks and isolated backend suites:

```bash
pnpm check
pnpm --filter=@plane/i18n sync:check
docker compose -f docker-compose-test.yml run --rm --build api-tests pytest -m unit
docker compose -f docker-compose-test.yml up --build --abort-on-container-exit --exit-code-from api-tests
docker compose -f docker-compose-test.yml down -v
```

Use the [authoring contract](contracts/authoring.md), [distribution contract](contracts/distribution.md) and [state transitions](data-model.md) as expected results for contract tests. Exercise lost acknowledgment separately from a normal retry, verifying that the same delivery remains pending reconciliation without a second blind send.
