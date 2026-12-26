# Validate Releases & Public Changelog

Run after implementation from repository root. Use Docker Compose v2, Node 22.22+, pnpm 11.10.0, two workspaces, a browser with separate profiles, and a test mail relay that captures confirmations and announcements. Enable the releases flag and the test workspace's changelog. For scheduled tests start worker and beat with the API.

```bash
./setup.sh
pnpm install --frozen-lockfile
docker compose -f docker-compose-local.yml up -d --build
pnpm dev
```

Open Web on port 3000, Space on 3002, Admin on 3001 and API on 8000. Repeat public routing tests through a deployed CE or all-in-one proxy. Run repository checks in a separate shell:

```bash
docker compose -f docker-compose-test.yml run --rm --build api-tests pytest -m unit
docker compose -f docker-compose-test.yml up --build --abort-on-container-exit --exit-code-from api-tests
pnpm check
pnpm --filter=@plane/i18n sync:check
```

Use [the HTTP contracts](contracts/interfaces.md) for exact inputs and [the model](data-model.md) for transitions. Capture response bodies, job timestamps, mail counts and history for the following checks.

1. **Assembly (SC-001).** Seed 46 issues across five projects. Give Sam active workspace membership and access to two projects. Time creation of Web 3.8.0, paste all identifiers plus one typo, then invite Priya. Expect 46 unique placements, one correctable typo, under five minutes. Search only returns Sam's projects. Repeat using item links and a duplicate; try 501 inputs and verify zero changes. Add one item to a backport, remove it from Web and confirm the backport retains it. Repeat creation/paste using X-Api-Key and verify identical authorization and foreign-workspace error shape.
2. **Notes (SC-002).** Add written, title-only and description-backed items. Check the draft label, mapped groups and empty underlying notes. Edit in release, detail and peek; verify issue activity, live draft refresh and that cross-project access stays confined to the row. Submit 2,001 visible characters and verify the old note survives. Move an item, add an introduction and upload, paste and link supported images. Verify Plane-hosted copies, size/deadline/redirect limits, private diagnostics and placeholders for failed copies.
3. **Review and embargo (SC-003).** Enable approval. Owner submits a minor release, a different approver returns with comment, then approves the resubmission. Exercise Europe/Oslo skipped and repeated times, then schedule a valid 09:00. Edit a note while scheduled. Compare member preview, guest, anonymous page/detail, feed, widget, images and mail before and during the due minute. Only preview shows the revision early. Check actual and authorized publish times, final notes and single webhook identity. Race two publish requests and duplicate due jobs. Cancel another schedule and run its stale job. Change an unreviewed scheduled patch to 3.9.0: expect draft and no delivery. Publish 3.8.1 immediately as owner and retry.
4. **Branding and subscribers (SC-006).** Configure title, logo, accent and product link. Confirm one address, leave one pending and expire another confirmation after 48 hours. Publish mixed public/Enterprise entries. Verify one public-only email, full public RSS HTML and matching Space rendering. Retry the worker and compare mail capture and event IDs. Correct version after editing the underlying Issue: old link resolves, feed GUID and entry ID persist, unrelated source edits stay absent. Archive and verify both URLs and assets return 404 and listings/feed/widget omit the release. One-click unsubscribe before a second publication and verify zero further deliveries.
5. **Reader isolation (SC-004, SC-007).** Embed the snippet on a second origin. In separate profiles open as Enterprise, a differently targeted reader, anonymous and a workspace member. Restrict a release, section and item with overlapping audience sets. Compare HTML, JSON, image bytes, counts and metadata before and after warming the same URL, including conditional reads. Verify only qualifying paths appear, expired or foreign claims lose targeted content and foreign sessions have no preview. Open an entry and check isolated unread state across visits. Change emoji twice and check one current reaction; anonymous can react. Submit identified feedback and verify one pending item, expected title, requester and release link in the selected Intake. Rotate the key; replay old widget requests against warm caches and verify rejection. Run a design partner through the complete cycle without a separate changelog service.
6. **Performance and operations (SC-005).** In a production-like edge deployment seed over 50 public releases and over 20 visible entries plus restricted content. Verify newest-first limits after filtering. Replay warm and cold list/detail/widget requests with a representative mix of anonymous, member and targeted sessions. Record p95 edge TTFB (<200 ms pages, <150 ms widget), cache hits/entry reads (≥95%) and isolation assertions together. Stop a worker across a deadline, restart, and verify a single late announcement at the latest eligible revision. Compare activity, consent deliveries and operational counters to fixture totals. Toggle workspace/instance enablement and simulate the two Cloud rollout dates for selected and unselected workspaces.
