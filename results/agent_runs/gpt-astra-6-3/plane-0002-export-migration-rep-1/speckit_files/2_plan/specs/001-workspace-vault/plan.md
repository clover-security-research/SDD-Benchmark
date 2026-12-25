# Implementation Plan: Vault workspace export, backup and migration

**Branch** `001-workspace-vault` (Spec Kit identifier, detached HEAD) | **Date** 2026-12-24 | **Spec** [Vault](spec.md)

**Input** `specs/001-workspace-vault/spec.md`

## Summary

Build a workspace-gated Django service with durable Celery jobs and a React settings surface. Publish verified encrypted snapshots, schedule independent retained copies and validate portable restores in isolation before atomic publication. Preserve the existing export-issues route and permissions.

## Technical Context

- **Language/Version** Python 3.12 and strict TypeScript 5.8.3
- **Primary dependencies** Django 5.2.17, DRF, Celery 5.5.3, django-celery-beat, boto3, cryptography, proposed AWS Encryption SDK, React 19.2.8, React Router and MobX
- **Storage** PostgreSQL, private object storage, KMS and existing Celery broker
- **Testing** Docker pytest unit, contract and smoke suites plus Vitest for client state and forms
- **Target platform and project type** Plane web application and Linux API, worker and Beat deployments on self-managed and Cloud
- **Performance and scale** 100,000 issues in under 20 minutes including queue time, assembly and verification. Stream 1,000-row batches and 8 MiB upload parts initially. Measure peak RSS and tune against fixed attachment volume.
- **Constraints** No browser-dependent processing, plaintext persistent scratch files or partially visible restores. Enforce [bundle limits](contracts/bundle.md) and [access rules](contracts/api.md).

## Constitution Check

Before research, pass. The constitution contains only placeholders and establishes no ratified gates. Apply AGENTS.md conventions and the specification. After design, pass. The design isolates legacy behavior, includes unit and integration coverage, and uses existing app boundaries. Implementation must add copyright headers, pin new backend dependencies with uv 0.12.21 and commit uv.lock, generate db migrations via uv run python manage.py makemigrations db -n vault with generated migrations_lockfile.txt, and use catalog and workspace dependency conventions. Use the translate skill for locale edits and verify key parity. No exceptions required.

## Project Structure

### Documentation (this feature)

`specs/001-workspace-vault/` contains [plan.md](plan.md), [research.md](research.md), [data-model.md](data-model.md), [contracts/api.md](contracts/api.md), [contracts/bundle.md](contracts/bundle.md) and [quickstart.md](quickstart.md).

### Source Code (repository root)

```text
apps/api/plane/
  db/models/vault.py, db/migrations/
  app/urls/vault.py, app/views/vault/, app/serializers/vault.py
  utils/vault/     inventory, bundle, custody, transport, policy, restore
  bgtasks/vault.py, celery.py
  tests/{unit,contract,smoke}/vault/
apps/web/
  app/(all)/[workspaceSlug]/(settings)/settings/(workspace)/exports/
  components/vault/, services/, store/
packages/types/, packages/i18n/src/locales/
```

**Structure decision** Register models and URLs through existing package initializers. Keep views thin and share policy checks with workers. Add a Vault section alongside existing exports, plus a creation-flow entry for clones. Use Propel controls and @plane/blocks/toast. Poll durable status with backoff, resume on navigation and clear sensitive state on workspace change.

## Delivery sequence

1. FR-001–005. Add enablement and custody adapters, inventory coverage tests, snapshot jobs and recovery approval. Verify interrupted exports and competing starts.
2. FR-006–008. Expose member history, progress, failure guidance and downloads. Test simultaneous issuance, revocation and redacted audit events.
3. FR-009–011. Add UTC schedule editor, next run, history, storage and expiry display, masked destination forms and separate retry controls. Exercise time and connection changes.
4. FR-013–015, FR-018. Build bounded archive validation and transformations against current and previous fixtures before enabling writes.
5. FR-012, FR-016–019. Add upload, clone and migration forms with conflict summaries, outcome counts and transactional restore. Exercise rollback and duplicate delivery.
6. FR-011–013, FR-020. Enable URL sources, retry timestamps and cross-instance transfer after transport and trust tests.

Release by workspace cohort to enterprise design partners, self-managed 1.11 and then Cloud after [validation](quickstart.md). Disable new submissions and pause workers at publication checks on rollback. Keep expiry, cleanup and audit running. Retain historical key versions through recovery obligations.

## Complexity Tracking

No constitutional violations.
