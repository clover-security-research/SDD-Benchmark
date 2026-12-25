<!--
  - SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors
  - SPDX-License-Identifier: AGPL-3.0-or-later
-->

# Implementation Plan: Offboarding and Handover

**Branch** `001-offboarding-handover` (Spec Kit identifier, detached HEAD) | **Date** 2026-12-24 | **Spec** [Feature requirements](spec.md)

## Summary

Ship an Offboarding app for Nextcloud 36. Manual and HR submissions share a plan service. A live filtered Files mount supports preparation. At cutoff a durable worker closes access, secures the account and executes eight ordered, resumable steps.

## Technical Context

- PHP 8.3 Composer baseline, AppFramework DI, OCS controllers, Symfony Console, Vue 3, TypeScript, @nextcloud/vue, Vite and translated strings.
- Nextcloud database migrations, QBMapper and query builder across supported databases. Use platform storage, locks, job list, time factory, HTTP client, sensitive config, notifications, Activity, mail and DAV.
- Server web app serving authenticated browsers, DAV clients and external HR systems. PHPUnit, Vitest, integration tests and live client trials.
- One open plan per leaver, instance-wide account search, 500 detailed deliveries per connector. Page inventories and stream ZIPs. Bound worker batches by time and item count. Give disablement a separate priority queue and monitor oldest due age against five minutes.

## Constitution Check

**Before research — pass.** The constitution is an unfilled template with no ratified gates. Apply AGENTS.md for scope, licensing, authority, testing and human review. This phase changes only planning documents.

**After design — pass for planning.** Contracts require checks before operations, privacy across clients and tests for every logic change. No constitutional exceptions. Before implementation discuss the four sensitive PRD choices in [research](research.md) with maintainers in a design ticket. Split review by the boundaries below. Require SPDX, autoloader checks for new PHP, dependency verification, human live validation and AI disclosure before submission.

## Project Structure

### Documentation

`specs/001-offboarding-handover/` contains [spec.md](spec.md), plan.md, [research.md](research.md), [data-model.md](data-model.md), [contracts/interfaces.md](contracts/interfaces.md) and [quickstart.md](quickstart.md).

### Source code at repository root

```text
core/shipped.json                            shippedApps and defaultEnabled
vite.config.ts                               settings and Files entry points
apps/offboarding/
  appinfo/info.xml                           bootstrap metadata and jobs
  lib/{AppInfo,Controller,Settings,Command}   registration and interfaces
  lib/{Db,Migration,Service,BackgroundJobs}   state, policy, execution and delivery
  lib/{Mount,Listener,Notification,Event}     Files and app integrations
  src/ templates/ tests/                      Vue surfaces and app tests
apps/settings/ apps/provisioning_api/        Accounts action and disable policy
apps/files/ apps/files_sharing/              transfer and share provider integration
apps/files_trashbin/ apps/files_versions/    historical access and purge
apps/dav/ lib/private/ lib/public/           absence, device and server contracts
tests/integration/                           cross-app acceptance
```

**Structure decision** Keep provider changes with their owners. Register services through IBootstrap and inject capability interfaces. Keep controllers thin and all policy in server services.

## Delivery sequence and verification

1. **Scheduling (FR-01–07).** Migrate the plan, audit and outbox records first. Add Accounts, delegated administration and personal settings. Serialize submissions, recheck authority and commit recipient events with changes. Test races, authority loss, reminders and time boundaries.
2. **Preparation (FR-08–11).** Build ancestry tracking and purge support before exposing the mount. Bind share recipients to the same visibility service. Invalidate caches, shares and client change tags on privacy or successor changes. Test all read paths and stream archives under leaver authority.
3. **Cutoff (FR-12–20).** Implement the [step ledger](data-model.md) with provider-specific reconciliation. Prove manual transfer compatibility, history purge, role exclusions, device cessation and report reconciliation under injected failures.
4. **HR (FR-21–26).** Add connector settings, mapped ingestion, replay ledger, polling and independent callback jobs. Exercise state changes and delivery retention under concurrency.
5. **Operations (FR-27–28).** Wire audit and app events into each preceding transition. Add operator commands and opt-in aggregate metrics. Run [acceptance trials](quickstart.md) before enabling by default. Drain workers before upgrades. If rollout is suspended, block new submissions, revoke previews and retain durable progress for controlled resume. Never reverse completed deletion.

Exclude account deletion, groupware migration, rehiring, approvals and checklist templates.
