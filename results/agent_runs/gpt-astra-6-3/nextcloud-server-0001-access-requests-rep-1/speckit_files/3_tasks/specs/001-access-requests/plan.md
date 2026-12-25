<!-- SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors
SPDX-License-Identifier: AGPL-3.0-or-later -->

# Implementation Plan: Access Requests for Files and Folders

**Branch** `001-access-requests` (Spec Kit identifier, detached checkout) · **Date** 2026-12-24 · [Specification](spec.md)

## Summary

Keep request state in files_sharing. Route Files, notifications and signed-out mail through one decision service. Only ordinary provider shares confer access. Deliver manual local requests first, then external identities and folder automation behind the same policy checks.

## Technical Context

- **Language and version** PHP ^8.3, TypeScript, Vue 3.5, existing Vite build.
- **Primary dependencies** AppFramework, OCP filesystem, sharing, notifications, mail, Activity, availability, HTTP client, @nextcloud/vue. No new packages.
- **Storage** Existing server SQL connection, app migrations and configuration, provider-managed shares.
- **Testing** PHPUnit with SQLite and PostgreSQL, Vitest, live browser and mail trials.
- **Target and scope** Nextcloud 36.0.0 web server, desktop and mobile web, local, email and federated Files recipients. Partner beta 14 January 2027.
- **Performance** Target 90% unaided submission under 30 seconds per group and 90% successful one-action mobile decisions with sufficient context. Page queues, batch membership resolution and defer delivery. Bound public intake to 20 per rolling hour per IP. Expiry notices within 24 hours.
- **Constraints** Preserve existing sharing protections and successful redirects. No new inbox, badges, approval chains, unrelated resources or share expiry defaults.

## Constitution Check

Before research, pass. The constitution contains unratified placeholders only. Apply AGENTS.md scope, licensing, access checks, test coverage and live verification requirements. Recommend a maintainer discussion ticket before implementation given cross-app provider changes.

After design, pass for planning. The design checks authority before mutations, uses existing providers and includes unit, integration and live acceptance coverage. Runtime verification remains a submission gate. Split review into lifecycle and local UI, external provider delivery, then rules and reporting. Keep incomplete entry points disabled during development.

## Project Structure

### Documentation

[Research](research.md), [data model](data-model.md), [interface contracts](contracts/interfaces.md) and [validation](quickstart.md) accompany this plan under specs/001-access-requests/.

### Source code and integration order

1. **Lifecycle and policy (FR-05–08, FR-19–20).** In apps/files_sharing/lib add Db, Migration and Service classes, Controller adapters, AppInfo registration and BackgroundJob expiry, delivery and recovery workers. Wire appinfo/routes.php. Extend apps/settings/lib/Settings/Admin/Sharing.php and apps/settings/src/sections/sharing. Default master and rules on. Unset public flags inherit respective outgoing settings and explicit flags remain bounded by them. Validate whole days. Use trusted client IP from IRequest across all public submissions and serialize rolling quota checks. Master off preserves status and withdrawal but suppresses entry and grants.
2. **Cards (FR-01–04, FR-09).** Apply [link research](research.md) in apps/files and core. Share localized accessible components between apps/files_sharing/src/components, public and files_views. Reuse sidebar registration in files-sidebar.ts. Test authenticated, public and embedded consumers, hiding unsupported actions. Keep discovery separate from optional profile enrichment. Invalid or undiscoverable IDs get correctable errors. Missing details use supplied name, Cloud ID and generic avatar.
3. **Routing and decisions (FR-10–13, FR-17–18).** Resolve owner and effective Share holders at intake and decision, deduplicate by UID and exclude requester. During absence add latest modifier as advisory unless already authorized. Send each manual recipient notification and email once. Reconcile pending recipients on rights changes and queue reads. Keep notified history. Use lib/Notification and existing mail templates for confirmation, decisions and cleanup. Verify scope before revealing a request.
4. **Grants.** Map View to READ, Edit adds UPDATE and for folders CREATE and DELETE, Edit & share adds SHARE. Require a subset of requested, actor and owner capabilities. Recheck live ownership, individually editable upgrade target, outgoing channel, group restrictions, expiry, passwords and provider limits. Create owner-initiated user, email or remote shares. Update only the eligible individual share in place. Preserve owner control independent of decider. Use the [reservation protocol](data-model.md) across providers.
5. **Automation (FR-14–16).** Check creator membership on group selection and current creator sharing rights on every match. Walk live ancestors nearest first including the folder itself, order by creation then ID. Match current local group membership or proven exact email domain only for View. Recheck under grant guard, skip manual routing on success, otherwise route unmatched or disabled cases manually. Recheck proof before redirecting to protected email share.
6. **Observability (FR-21–22).** From committed events publish owner and decider Activity via lib/Activity and admin audit via CriticalActionPerformedEvent. Cover creation, both approval modes, decline, withdrawal, expiry and rule changes. Include reference, actor, rule and creator, levels and timestamp. Audit adds requester kind and identifier, file ID, path and resulting share ID. Exclude secrets. In lib/OpenMetrics gate collection and exposure on opt-in. Count creations by kind, median creation-to-approval/decline duration, email decisions over approvals and declines, automatic approvals over creations and final not-found outcomes over numeric opens. Count redirects once using a short-lived navigation correlation. Report empty ratios as unavailable.
7. **Verification.** Place behavior tests in apps/files_sharing/tests, affected Files, core, settings and provider test trees, with adjacent Vue specs. Follow [quickstart](quickstart.md) before submission.

## Complexity Tracking

No constitution exceptions. Provider persistence correlation is necessary because external delivery can outlive a failed request handler.
