# Implementation Plan — Releases & Public Changelog

**Feature branch** `001-releases-public-changelog` (Spec Kit identifier, detached HEAD) · **Date** 2026-12-08 · [Specification](spec.md)

## Summary

Add a workspace-level release workflow in Plane Web, an immutable publication body with correctable display metadata, and audience-aware delivery in Space, RSS, subscriber email and a customer widget. Use existing API namespaces, editor primitives, worker infrastructure, storage and workspace identity. Publication commits one snapshot and durable delivery intents.

## Technical Context

| Area | Choice |
|---|---|
| Languages and runtime | Python 3.12, Node 22.22.0, TypeScript strict mode |
| Frameworks | Django 5.2, Django REST Framework, Celery 5.5 and database-backed beat. React Router, React, MobX and Plane's Tiptap-based editor. |
| Storage | PostgreSQL for releases and delivery state, existing Redis cache, existing private S3-compatible asset storage |
| Testing | Django/pytest unit and API contract tests via Docker, frontend checks and unit coverage in affected packages, browser/edge scenarios in quickstart |
| Platforms | Existing Linux containers, Cloud and self-managed deployments, Space SSR and customer browsers |
| Scope | One changelog per workspace, cross-project release authoring, existing CI integration credentials, public and authenticated delivery |
| Performance | Scheduled visibility in the due minute under normal operation. Edge p95 below 200 ms for changelog TTFB and 150 ms for widget entries, with at least 95% cache hits on eligible anonymous widget reads. |
| Bounds | 500 references per paste, 2,000 visible characters per work-item note, 20 widget entries, 50 RSS entries. Image import defaults to 10 MB, 30 seconds and five redirects. |

## Constitution Check

**Before research** — The constitution is an unfilled template and supplies no ratified project-specific gates. Apply the repository development guide for framework reuse, unit tests, migrations and generated lockfile, copyright headers, checks and locale parity.

**After design** — The design fits existing app boundaries and dependency conventions. It uses an additive migration, existing auth and storage abstractions, shared validation and isolated reader projections. Validation covers workspace boundaries, scope-specific write access, schedule transitions, retries and public embargo. No known convention violations require a complexity exception. Subscriber rollout depends on verifying the email transport capability in [research](research.md).

## Project Structure

```text
specs/001-releases-public-changelog/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
└── contracts/
    └── interfaces.md

apps/api/plane/
├── db/models/ and db/migrations/    # Workspace release and distribution state
├── app/                            # Authenticated authoring and settings
├── api/                            # CI create and attachment routes
├── space/                          # Reader projections and interactions
├── bgtasks/                        # Scheduling, publication and dispatch
└── tests/                          # Unit and namespace contract coverage
apps/web/
├── app/routes/                     # Workspace releases and settings
├── components/                     # Release editor, detail and peek
└── store/ and services/            # Authoring state and client calls
apps/space/app/                      # SSR pages, RSS and widget bootstrap/frame
packages/{editor,types,services,i18n}/ # Shared rich text, client types and strings
```

Extend `plane/urls.py` through its existing namespaces. Reuse Space SSR routing and the configured base path, Plane Web's workspace shell, existing editor primitives and the Intake model and validation. Reuse `plane/utils/content_validator.py` and storage infrastructure for validation and private media delivery. Apply repository migration generation and header rules when implementing.

## Design sequence

1. **Workspace authoring (FR-001–011, FR-029–032).** Introduce models, constraints and authorization services. Implement list filters, owner/editor management, CI creation and attachment, partial batch results and activity. Wire note editing across work-item detail, peek and releases. Add workspace section rules, ordering and audience controls.
2. **Publication (FR-012–018, FR-031–032).** Implement guarded lifecycle transitions and schedule conversion. Import images via an instance-controlled policy, leveraging existing outbound destination checks, private object storage and safe import diagnostics. Stage snapshots and media outside write locks. Fence on draft and shared note revisions, then finalize under lock with unique delivery records. Invalidate reader revisions on publish, correction and archive.
3. **Reader surfaces and distribution (FR-019–028).** Build the common eligibility projection, Space list and detail, RSS resource route, private preview transport, widget and reader state. Reuse existing webhook dispatch and Intake integration. Add subscriber opt-in, idempotent distribution and unsubscribe. Validate active access when serving media and interaction endpoints.
4. **Rollout and measurement (FR-033–034).** Apply a shared feature gate to routes, jobs and UI, backed by instance settings and workspace eligibility. Configure Cloud beta for March 8, 2027 and GA for April 19, 2027, and self-managed 1.15 enabled by default with off switch precedence. Instrument adoption, releases per active workspace, paste use, authored-note fraction, time to publish, surface requests and opens, measurable email opens, reactions, feedback, cache hit rates and delivery outcomes. Use [quickstart](quickstart.md) for pilot acceptance and edge measurements.

## Complexity Tracking

No exceptions identified.
