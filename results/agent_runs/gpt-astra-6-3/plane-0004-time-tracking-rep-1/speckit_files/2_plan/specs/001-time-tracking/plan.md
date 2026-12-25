# Implementation Plan: Time tracking

**Branch** `001-time-tracking` (Spec Kit feature in detached HEAD) | **Date** 2026-12-24 | **Spec** [Time tracking](spec.md)

**Input** `specs/001-time-tracking/spec.md`

## Summary

Make a weekly sheet the common transaction boundary for item worklogs, global timers, grid edits, desktop requests and calendar conversions. Reviewers approve a specific revision. Finance exports immutable approved lines while shared reports compute only what each viewer may see.

## Technical Context

| Area | Choice |
|---|---|
| Language/Version | Python 3.12, strict TypeScript 5.8.3 |
| Primary Dependencies | Django 5.2.17, DRF 3.18.3, Celery 5.5.3 and beat, React 19.2.8, React Router, MobX 6.12, Propel and Plane blocks |
| Storage | PostgreSQL authoritative data, Redis report cache, private Django storage for files |
| Testing | Docker pytest/Django with real transactional concurrency, Vitest in shared packages, browser acceptance and reconciliation fixtures |
| Target Platform | Plane Cloud and self-managed 1.14, desktop integration via public API |
| Project Type | Existing monorepo web application, API and workers |
| Performance Goals | 95% of report opens under 1.5 seconds at two million entries, 60 Monday viewers in five minutes, reuse above 80% for equivalent scope |
| Constraints | No unauthorized hours or financial data, no partial weekly locks, tenant-isolated network access, currency precision |
| Scale/Scope | Six stories, FR-01–26. Internal January 25, partner beta February 22, Cloud GA April 12, 2027 |

## Constitution Check

**Before research — pass.** The constitution is an unratified placeholder with no operative gates. Apply AGENTS.md conventions. Reuse Plane services, membership and UI architecture. No separate application required.

**After design — pass.** The design retains one Django migration graph and shared write policy. Include copyright headers, unit tests, localizations and CI checks. Pin backend dependencies with the repository-required uv and commit pyproject.toml and uv.lock together. Generate migrations from apps/api with `uv run python manage.py makemigrations db -n time_tracking` and commit the generated migrations_lockfile.txt. No exceptions required.

## Project Structure

### Documentation (this feature)

- [Research](research.md) records decisions and alternatives.
- [Data model](data-model.md) defines invariants and state transitions.
- [Contract](contracts/time.md) defines API, UI and file behavior.
- [Quickstart](quickstart.md) defines validation after implementation.

### Source Code (repository root)

```text
apps/api/plane/
  db/models/ and db/migrations/       settings, work, calendar and finance
  time_tracking/                     proposed shared commands, policies and queries
  app/ and api/                      internal and v1 views, serializers and URLs
  license/                           instance availability
  bgtasks/ and celery.py             sync, notifications, export and schedules
  tests/                             unit, API and transaction coverage
apps/admin/                          instance controls
apps/web/
  app/ and layouts/                  workspace routes and global timer
  components/                        item Time, settings and workspace Time
  store/                             MobX state registered in root.store.ts
packages/types/ and packages/services/  DTOs and typed requests
packages/i18n/src/locales/            translated strings
```

**Structure decision.** Keep domain commands independent of authentication transport. Register Time in apps/web/app/routes.ts and components/workspace/sidebar/sidebar-menu-items.tsx under apps/web. Replace the placeholder in components/issues/issue-detail-widgets/root.tsx. Reuse project feature controls and issue activity store. Clear sensitive MobX state on workspace or permission changes and revalidate on focus.

## Delivery design

1. **Capture and review (US1–3).** Deploy additive schema with projects off. Integrate settings, resolver and guarded commands before enabling any writer. Connect the item widget, header, My timesheet and Approvals to the same revisions. Test direct and indirect deletion paths before enabling approval.
2. **Finance (US4–5).** Resolve rates by work date using indexed latest-effective lookups. Calculate value from billable minutes and cost from all minutes divided by 60 times the respective rate. Round each line before summing. Aggregate labels separately from distinct entry totals. Build approved exports outside report caches.
3. **Report reuse.** Authorize before every lookup. Key Redis by workspace, normalized definition and revision, exact sorted visible project set, finance permission, policy revision and date context. Cache only scoped DTOs for at most 600 seconds. Coalesce concurrent fills per key, recheck scope before response and bypass cache on failure. Profile cold queries and join plans against the target dataset.
4. **Calendar (US6).** Use a bounded worker with verified TLS, no ambient credentials and manual redirects. Resolve and validate every address and connect to a vetted address with original host verification at each hop. Deny platform, metadata and other tenant routes even on allowlist matches. Enforce five redirects, 20 seconds total and 5 MB streamed/decompressed. Never log URLs or bodies. Gate private reads on deployment isolation.
5. **Measurement and rollout (FR-26).** Emit content-free events and weekly aggregates for enabled/eligible projects, entries per active user and origin share, median submit-to-approve by cycle, rejections per decision, reopen count, connected feeds, shown/converted occurrences, failures per attempt by status, report open median/p95 and Monday hits per eligible open. Exclude amounts, rates, feed content and personal text. Validate [release criteria](quickstart.md) in both deployments. Disable new writes and scheduled reads on rollback while retaining history, approval protections and sent files.

## Complexity Tracking

No constitutional violations.
