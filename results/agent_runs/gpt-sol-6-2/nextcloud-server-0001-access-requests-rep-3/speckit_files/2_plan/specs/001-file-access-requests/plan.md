<!--
  SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors
  SPDX-License-Identifier: AGPL-3.0-or-later
-->

# Implementation Plan — File access requests

**Feature** `001-file-access-requests` · **Checkout** detached HEAD · **Date** 2026-12-08 · [Specification](spec.md)

## Summary

Add access requests to existing numeric file links and individual shares. Files, notifications and email use a common decision service that checks live sharing authority and grants ordinary shares. Add verified View rules, requester status and withdrawal, expiry, and administrative controls.

## Technical context

- PHP 8.3+, Vue 3 and TypeScript, Node 24 and npm 11 per repository manifests. Deploy as part of Nextcloud Server 36 with responsive mobile email pages.
- Use AppFramework, the Files and Share APIs, typed app config, DBAL migrations, notifications, mail, background jobs, Activity, audit and OpenMetrics.
- Use portable database constraints and indexes. Page lists and batch expiry, delivery and recipient expansion. Measure the specification's 30-second submission target, mobile first-attempt target, and under-2% link dead-end goal. Enforce 20 public attempts per IP per rolling hour.
- Test with PHPUnit, SQLite and PostgreSQL, Vitest and Playwright. Use a live Nextcloud fixture with captured SMTP and a permitted federation peer.

## Constitution Check

**Before research.** The constitution is an unfilled template. Apply repository contribution requirements for reuse, access control, focused changes and tests.

**After design.** Provider reuse, pre-operation access checks and live validation are covered. No exception is needed. Discuss the cross-subsystem design in a maintainer ticket before implementation. Follow the [AI Contribution Policy](https://github.com/nextcloud/.github/blob/master/AI_POLICY.md) and [Contribution Guidelines](https://github.com/nextcloud/.github/blob/master/CONTRIBUTING.md) for review and submission.

## Project structure

| Location | Responsibility |
|---|---|
| `apps/files_sharing/{appinfo,lib,src,tests}` | Request routes, persistence, workflow, sidebar, notifications and tests |
| `apps/files/lib/Controller/ViewController.php` | Existing numeric link resolution and fallback |
| `core/Controller/LoginController.php`, `core/src/views/Login.vue` | External request link on sign-in |
| `apps/settings/lib/Settings/Admin/Sharing.php`, `apps/settings/src/sections/sharing` | Admin sharing settings |
| `lib/private/Share20`, `apps/sharebymail`, `apps/federatedfilesharing` | Ordinary share policy and provider integration |
| `apps/admin_audit`, `tests/playwright/e2e/files_sharing` | Audit subscriber and live browser coverage |

## Phase 0 — Research

[Research decisions](research.md) cover source placement, grant authority, failure recovery, capabilities, public throttling and measurement.

## Phase 1 — Design

1. Add persisted requests, scoped receipts, replacement, expiry and withdrawal. Wire the generic numeric-link fallback and login CTA. Keep ordinary readable-link and entitled trash behavior.
2. Integrate live authority and recipient snapshots. Wire Files, notification and mobile email decisions to the same approval service. Preserve existing share identity on upgrade.
3. Add email and federated requesters, mailbox verification, and inherited View rules. Recheck creator eligibility, exact level support and sharing policy before grants.
4. Add typed settings, expiry and delivery jobs, Activity, audit and opt-in metrics. Review authenticated, public and embedded consumers of shared UI changes. Validate privacy, concurrency and interrupted grants.

[Data model](data-model.md) · [Interface contracts](contracts/access-requests.md) · [Validation guide](quickstart.md)
