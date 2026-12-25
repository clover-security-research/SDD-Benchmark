# Implementation Plan: Gitea Service Desk

**Branch** `001-service-desk` (Spec Kit identifier, detached HEAD) | **Date** 2026-12-24 | **Spec** [spec.md](spec.md)

## Summary

Add an opt-in repository Desk backed by ordinary numbered issues with permanent confidentiality markers. Centralize request access and mutations so mail, web, API, portal and integrations observe the same audience and state transitions. Ship for Gitea 1.27.

## Technical Context

- **Language/Version** Go 1.27 (toolchain 1.27.4), Go templates, TypeScript and CSS.
- **Primary Dependencies** chi v5, XORM, enmime v2, Gitea mailer, queue, markup, storage, notification and session facilities. Use server-rendered forms and existing UI components.
- **Storage** SQLite, MySQL/MariaDB, PostgreSQL and SQL Server with existing attachment storage.
- **Testing** Go unit, migration and integration tests, Playwright for browser flows and Vitest for any isolated frontend logic.
- **Target Platform** Existing Gitea server, browsers and mail clients.
- **Project Type** Integrated web application with REST v1 and asynchronous workers.
- **Performance Goals** No remote image I/O on intake. Bound each fetch to ten seconds, default 20 images per message and 5 MiB per image. Batch queue metadata and permission queries. Target under two seconds per integration test and four per browser test.
- **Constraints** Default off, outbound mail required, incoming optional. Preserve personal mail routing and existing issue behavior. No customer data in shared caches or unscoped delivery.
- **Scale/Scope** One desk per repository, one bot per owner, cross-desk mailbox history. Paginate lists and index routing and participation. No specified throughput threshold.

## Constitution Check

**Before research — pass.** .specify/memory/constitution.md is an unratified placeholder with no enforceable gates. Repository checks include make help, GitHub and GitLab prior art, native architecture and documentation conventions.

**After design — pass.** No additional runtime or dependency required. The model, audience rules, contracts and validation guide cover FR-01 through FR-23. Implementation must pass migration, ordinary issue regression and confidentiality checks before rollout. No constitutional exceptions.

## Project Structure

### Documentation (this feature)

- [research.md](research.md) records Phase 0 decisions.
- [data-model.md](data-model.md), [contracts/interfaces.md](contracts/interfaces.md) and [quickstart.md](quickstart.md) define Phase 1 design and validation.

### Source Code (repository root)

```text
models/{unit,organization,perm/access,issues,repo,user,desk}/
modelmigration/migrations.go
modules/{setting,structs,markup,indexer/issues,queue}/
services/{desk,issue,mailer/incoming,mailer/token,notify,webhook,uinotification}/
routers/{web,api/v1}/
templates/{repo,user,mail,desk}/
web_src/{js,css}/
options/locale/locale_en-US.json
custom/conf/app.example.ini
tests/{integration,e2e}/
```

**Structure decision** Add desk persistence and orchestration packages. Keep issue query predicates in models/issues to avoid importing a service from a model. Pass resolved viewer scope into queries. Register handlers in existing web and API routers and reuse issue services within an explicit transaction. Keep all new UI strings in the English source locale.

## Implementation sequence and release checks

1. **Foundation (FR-01–04, 22–23).** Append a stable Desk unit outside default grants. Register additive migrations with false defaults for existing rows and test upgrades. Add instance settings, repository admin controls, bot provisioning and audit. Publish “Setting up Service Desk” covering prerequisites, controls, dedicated and shared repositories, forwarding, predictable address participation and disabling. Update the example INI and plan the companion configuration cheat sheet change in the Gitea docs repository.
2. **Privacy before intake (FR-02–03, 06, 17).** Resolve agent scope on every request, including private repository navigation. Restrict desk-only access to marked issues and necessary metadata. Apply predicates to issue IDs, counts, lists, direct loads, project cards, references, feeds, exports and attachment downloads. Prevent moves or conversions that would shed protection. Gate notify consumers including Actions, webhooks, mail and UI. Test public and private repositories before enabling creation.
3. **Shared conversation (FR-05–14, 18–20).** Build one create/reply service for MIME, form, portal and agent input. Persist markers before publishing issue events. Process copies and outbound mail after commit. Add Desk, Issues, history, My requests, portal and form views. Implement commands after comment persistence and test participant and agent delivery separately.
4. **Engineering and operations (FR-15–17, 21–22).** Add confirmed handoff, event mirroring, REST DTOs and webhook events. Aggregate metrics from durable facts. Regenerate Swagger and validate cross-owner denial, retries and grant removal.
5. **Rollout.** Follow [quickstart.md](quickstart.md) before staging beta on 2027-02-22, freeze on 2027-03-15 and release on 2027-04-20 (targets). Disable intake on failure while retaining protections and records. Avoid rollback to binaries unaware of the marker while requests exist.
