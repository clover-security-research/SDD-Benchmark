# Implementation Plan: Gitea Apps

**Branch** `001-add-gitea-apps` (Spec Kit identifier, detached HEAD) · **Date** 2026-12-24 · [Specification](spec.md)

## Summary

Add first-class app registrations and independently revocable account installations to Gitea 1.29. Resolve the acting identity and effective grant once per request, then enforce it at resource boundaries. Keep OAuth2 applications without an app link on their existing paths.

## Technical Context

- **Language/version** — Go 1.27 (toolchain 1.27.4), Go templates, TypeScript and CSS.
- **Primary dependencies** — Existing Gitea routers, XORM, golang-jwt/jwt/v5, Go RSA and HMAC, OAuth2 provider, webhook queue, avatar storage and mailer.
- **Storage** — SQLite, PostgreSQL, MySQL and MSSQL using portable migrations. Store normalized images through configured storage.
- **Testing** — Go unit, migration and integration tests, Vitest for interactive selection logic and Playwright for consent and preview.
- **Target platform and project type** — Existing single-instance Gitea web service, REST API, Git HTTP, LFS and package clients.
- **Performance goals** — First request after suspension denied across nodes. Use indexed joins and paginated lists. Bulk insert snapshots from a selection query. Queue deliveries outside request handling. Bound logo processing to ten seconds.
- **Constraints and scale** — Default 100 registrations per owner, two keys per app, one current installation per account and app. No new service, seat model or marketplace.

## Constitution Check

Before design, .specify/memory/constitution.md contains only unratified placeholders. No binding constitutional gates apply. Repository instructions require prior art, existing conventions and focused verification. Initial check passes with [research](research.md).

## Project Structure

### Documentation (this feature)

Under specs/001-add-gitea-apps/ retain spec.md and this plan alongside [research](research.md), [data model](data-model.md), [HTTP and UI contract](contracts/apps.md) and [quickstart](quickstart.md).

### Source Code (repository root)

1. **Foundation (FR-01–05, 24–25).** Add modules/setting Apps options and document in custom/conf/app.example.ini. Add models/apps, register schema changes in modelmigration/v29 and wire services/apps transactions to users, OAuth clients, audit and storage. Reserve bot names through a dedicated creation path. Exclude linked bots from human counts, login, password recovery and standalone credential creation. Leave existing bots unchanged.
2. **Ownership (FR-04–06, 11, 13).** Share owner checks and mutations between routers/web and routers/api/v1. Add settings, directory, repository and site pages in templates/ with selection behavior in web_src/js and strings in options/locale/locale_en-US.json. Apply CSRF protection to mutations. Invalidate selected membership on transfer or deletion in the repository transaction. Emit lifecycle events after commit.
3. **Authority (FR-07–15).** Put credential parsing in services/auth, keeping resource policy in services/apps. Wire routers/api/v1/api.go, routers/web/repo/githttp.go, services/lfs/server.go and routers/api/packages/api.go. Pass grant references through protocol exchanges and Git receive hooks. Check every ref update and object request. Filter list queries before pagination. Deny unmapped routes, sudo and unrelated account operations. Compose branch checks with existing protection rules. Publish check conclusions through models/git commit statuses using stable contexts. Extend OAuth consent, refresh and revocation and persist attribution alongside writes. Generate Swagger from route comments and typed API payloads.
4. **Events (FR-16–19).** Connect services/notify to services/webhook preparation and delivery. Persist lifecycle work with state changes and enqueue committed work with recovery for missed queue submissions. Extend models/activities, services/uinotification and services/mailer with account notifications and stored differences. Recheck recipients before exposing details.
5. **Manifest and operations (FR-20–26).** Use the same registration validator for preview, confirmation and API creation. Stage normalized logos privately, commit references only on success and clean expired material. Extend models/audit event handling and admin reporting. Schedule cleanup of expired grants, claims and orphaned previews. Deploy migrations before enabling routes and workers across all nodes. Disable Apps centrally during mixed-version rollout and retain data on disablement.

## Complexity Tracking

No constitutional exceptions. Durable grant membership and temporary encrypted claims address immediate revocation and deferred private-key delivery respectively. Post-design review passes against the same gates. [Validation](quickstart.md) covers migrations, compatibility, authority and acceptance trials. Implementation and task generation remain separate.
