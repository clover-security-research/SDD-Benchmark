# Quickstart — Validate Releases & Public Changelog

Run these checks after implementation. Use an isolated workspace, test email accounts and an idempotent test announcement transport. Seed five projects, 46 work items, a release owner who belongs to two projects, an editor outside an attached item's project, a non-owner approver, an admin, a guest and two widget readers with different audiences. Enable the feature and changelog as admin. Set a workspace Intake destination and use a staging widget origin that can present a Plane session for preview.

## Start and check the stack

From the repository root, with Docker Compose, Node and the repository's pnpm version installed:

```sh
./setup.sh
docker compose -f docker-compose-local.yml up -d
pnpm install --frozen-lockfile
pnpm dev
```

Open Web on port 3000 and Space on port 3002. Use the configured Space base path, typically `/spaces` through the deployment proxy. Use a proxy-backed staging deployment for shared-cache checks. Run the repository checks separately:

```sh
docker compose -f docker-compose-test.yml run --rm --build api-tests pytest -m unit
docker compose -f docker-compose-test.yml run --rm --build api-tests pytest plane/tests/contract
pnpm check
pnpm --filter=@plane/i18n sync:check
```

## Acceptance runs

1. **Authoring.** Time a release owner pasting 46 valid references plus one unknown and one duplicate. Expect 46 distinct entries, per-input outcomes and picker results limited to the two joined projects. Repeat with a foreign reference and a 501-entry batch. Verify workspace filters, numeric sort, guest denial, ownership transfer and equivalent CI-token scope.
2. **Notes and images.** Check blank notes in attached items with and without a description and overlapping labels. Save a note from the release editor outside the project and verify detail, peek, both activity histories and ordinary project access. Reorder sections, add an intro and attach an upload, pasted image, allowed link and failing link. Expect Plane-hosted validated media and a placeholder with a safe diagnostic for the failure.
3. **Review and publication.** Try self-approval, return with comment, resubmit and approve. Polish while approved and scheduled. Schedule a future Oslo local time, check rejection of a DST gap and missing fold offset, and cancel both a scheduled approved release and a scheduled patch draft. Verify a qualifying patch can publish directly and a schedule that loses its bypass returns to draft. Retry and race publication for a due release. Expect visibility during the due minute, with one snapshot, one publication activity and one logical workspace event. Inject a preparation failure and verify recovery without partial visibility.
4. **Embargo and audience isolation.** Alternate an authenticated preview, two identified audiences and anonymous requests against the same Space and widget routes. Follow direct detail, image and feed URLs before and after launch. Verify the Preview ribbon, ancestor targeting, filtered reaction counts, empty targeted release exclusion and absence of private content in anonymous responses. Test rotation of the embed key and invalid, expired and wrong-workspace assertions.
5. **Distribution and interactions.** Verify RSS newest-first order, full public HTML and 50-entry cap. Exercise valid and expired confirmations, one-click unsubscribe and duplicate delivery attempts, including a lost acknowledgement. Expect one accepted announcement per eligible subscriber. Check latest 20 widget entries, reader-specific unread count, reaction replacement and identified Intake feedback. Correct a published name/version and confirm the original link and publication time survive without another email. Archive and verify list/feed/widget removal and 404 at the old URL.
6. **Pilot and performance.** Run representative anonymous traffic through the edge and record p95 changelog TTFB below 200 ms, p95 widget entry delivery below 150 ms and at least 95% eligible anonymous widget cache hits. Verify reporting events and scheduled visibility against service metrics. Use the 46-reference exercise with pilot release managers and record at least 90% completion in under five minutes unaided. Verify at least three of four pilot partners complete their primary launch workflow with their intended reader channel.

Use the [interface contracts](contracts/interfaces.md) for routes and the [data model](data-model.md) for state and retry invariants.
