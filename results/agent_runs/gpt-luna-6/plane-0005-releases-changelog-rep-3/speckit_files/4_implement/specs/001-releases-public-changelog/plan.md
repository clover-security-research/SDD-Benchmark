# Implementation Plan: Releases and Public Changelog

**Branch**: `001-releases-public-changelog` | **Date**: 2026-12-22 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-releases-public-changelog/spec.md`

## Summary

Add workspace-scoped release authoring and configuration to Plane, backed by Django REST APIs and PostgreSQL models. Reuse the existing issue rich-text editor, asset pipeline, email templates, Celery workers, and webhook delivery. Serve anonymous changelog pages, RSS/Atom feeds, and the embeddable widget from the public `apps/space` application; use `apps/web` for authenticated authoring, review, and settings. Freeze a sanitized rendering snapshot at publication, and serve public, targeted-widget, and authorized preview representations through separate permission-aware query paths.

## Technical Context

**Language/Version**: Python 3.12; TypeScript/React (versions managed by the repository workspace)

**Primary Dependencies**: Django REST Framework, Celery, PostgreSQL, Redis, React Router, MobX, `@plane/editor`, shared `@plane/services` and `@plane/types`

**Storage**: PostgreSQL through `apps/api/plane/db/models`; existing configured object storage and `FileAsset` for release images; Redis/Celery for background work

**Testing**: API pytest suite under `apps/api/plane/tests` and `apps/api/tests`; frontend validation through package type/lint checks and the repository's existing UI test conventions

**Target Platform**: Plane Cloud and self-managed web deployments; authenticated `apps/web`, public `apps/space`, and Django API

**Project Type**: Multi-app web product with Django API/backend and React frontends

**Performance Goals**: Meet FR-034 at delivery edge: p95 first usable public page content under 200 ms and p95 widget entries under 150 ms. Scheduled publication becomes public within one minute (SC-004).

**Constraints**: Resolve at most 500 pasted work-item references per request; max 40-character free-text version; max 2,000-character release note and 10 MB per copied/uploaded image; feed emits at most 50 releases and widget at most 20 entries. Public serializers must never return scheduled, archived, or audience-targeted content. A first publication sends at most one announcement email; edits do not resend it.

**Scale/Scope**: Workspace-level releases with cross-project items; workspace settings, approvers, audiences, subscribers and reader reactions; public changelog, two feed formats, widget, image handling, publication events, and issue-note activity integration.

## Constitution Check

The checked-in `.specify/memory/constitution.md` contains only template placeholders and establishes no ratified principles or gates. Apply repository guidance from `AGENTS.md`: follow Django/DRF and React conventions, generate migrations with `makemigrations` and commit `migrations_lockfile.txt`, use existing editor/assets/email/webhook facilities, and keep TypeScript strict. No constitution violation is identified; no new framework or service is required.

**Gate result (before research)**: PASS against the repository's ratified guidance; constitution-specific gates are not defined.

## Project Structure

### Documentation (this feature)

```text
specs/001-releases-public-changelog/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
└── contracts/
    └── api.md
```

### Source Code (repository root)

```text
apps/api/plane/
├── db/models/release.py                 # Release, settings, sections/items, activity, readers
├── db/models/issue.py                   # Shared work-item Release note fields
├── db/models/__init__.py                # Model exports
├── db/migrations/                       # Generated schema migrations
├── app/serializers/release.py           # Authenticated release/settings serializers
├── app/views/release/                   # Authenticated authoring and settings endpoints
├── app/urls/release.py                  # Authenticated workspace release routes
├── space/serializer/release.py          # Public and widget response serializers
├── space/views/release.py               # Public, feed, subscription, and widget endpoints
├── space/urls/release.py                # Public API routes
└── bgtasks/release_task.py              # Due publication and idempotent mail/event work
apps/api/templates/emails/releases/       # Confirmation and release announcement templates
apps/web/app/(all)/[workspaceSlug]/       # Release authoring and workspace settings routes
apps/web/components/releases/             # Release editor, list, review, and settings UI
apps/web/services/release.service.ts      # Authenticated release API client
apps/web/store/workspace/release.store.ts # Release workflow state
apps/space/app/routes.ts                  # Public changelog and embedded widget routes
apps/space/components/releases/            # Public changelog, release page, and widget UI
apps/space/services/release.service.ts     # Public/widget API client
apps/space/types/release.d.ts              # Public and widget response types
```

**Structure Decision**: Extend the existing Django API/model app rather than creating a separate service. Use `plane.app` for authenticated workspace operations and `plane.space` for explicitly public surfaces, matching the existing route split. Keep authoring in the signed-in web client and public rendering in the space client. Use shared Plane editor and asset infrastructure so image sanitization and upload behavior remain consistent.

## Design Decisions

- Keep a shared Release note on each work item and a separate per-release rendered snapshot. Updating the shared note does not silently rewrite a published release.
- Store schedule instants in UTC and retain the submitted IANA timezone for display and DST-safe editing.
- Put audience keys on release, section, and item records. Public page/feed/email queries exclude any targeted record; the widget query requires a verified, unexpired reader identity and intersects its audience keys.
- Use a Celery due-release worker that atomically claims due rows and transitions them to published. Use persisted first-publish/email state and `transaction.on_commit` task dispatch so retries cannot duplicate subscriber announcements or publish events.
- Resolve subscriber confirmation and unsubscribe links with random one-time tokens stored as hashes and enforce 48-hour confirmation expiry.
- Generate a public widget key embedded in the snippet and a separate private identity key for customer backends. Store a digest of the private key; show it only at generation. The widget API checks the current public key, while customer backends exchange the private key and reader claims for a short-lived signed identity token. Include the key generation in the token so rotation immediately invalidates old embeds and tokens.
- Fetch remote images through the existing URL safety utilities, validate redirects, allowed internal sources, content type, and the 10 MB limit, then store successful copies as Plane assets. Keep failed source metadata visible to release editors.
- Use a release-specific activity table for release history; emit work-item activity through the existing issue activity mechanism when the shared Release note changes.

## Constitution Check (post-design)

Design remains within the existing Django/PostgreSQL/Celery and React application structure, follows generated migration and shared editor/asset conventions, and introduces no external runtime dependency. Public and authenticated surfaces are separated at routing and query boundaries. No constitution violation is identified.

**Gate result (after design)**: PASS against available repository guidance; constitution-specific gates remain undefined because the file is an unfilled template.

## Complexity Tracking

No constitution violations require justification. The release domain spans the API, authenticated web app, public space app, email worker, and feed/widget interfaces because those are distinct existing product surfaces required by the specification.
