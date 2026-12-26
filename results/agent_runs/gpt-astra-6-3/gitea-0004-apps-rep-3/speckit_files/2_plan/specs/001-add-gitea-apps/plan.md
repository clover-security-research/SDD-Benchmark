# Implementation Plan: Gitea Apps

**Branch** `001-add-gitea-apps` (Spec Kit identifier, checkout detached) | **Date** 2026-12-25 | **Spec** [Gitea Apps](spec.md)

## Summary

Deliver Gitea 1.29 Apps inside the existing server. Separate registration ownership, installation control and request identity. Share policy across transports and evaluate delivery eligibility again at dispatch.

## Technical Context

- **Language/Version** Go 1.27 (toolchain 1.27.4), Go templates, TypeScript and CSS using the pinned frontend toolchain.
- **Primary Dependencies** Existing router middleware, XORM, jwt/v5, OAuth2 provider, egress policies, webhook queues and audit services.
- **Storage** SQLite, MySQL, PostgreSQL and SQL Server through XORM, configured avatar storage for processed logos.
- **Testing** Go unit, migration and integration tests, Playwright for browser workflows.
- **Target Platform** Self-hosted Gitea web service and existing Git, LFS and registry clients.
- **Project Type** Server application with embedded web UI and Swagger REST API.
- **Performance Goals** First request after a committed stop must fail. Bound logo retrieval to ten seconds. Use indexed lookups per resource, paginated lists and batched snapshot inserts. Measure issuance for large all-repository accounts.
- **Constraints** Preserve ordinary OAuth, PAT, webhook and user behavior. No new daemon. No standalone bot login. Only operations already authorized may finish.
- **Scale/Scope** Default 100 registrations per owner, two keys per app, multiple accounts, twelve selected repositories in acceptance trials. No artificial selection cap.

## Constitution Check

Before design, .specify/memory/constitution.md contains only unratified placeholders. No constitutional gates apply. Repository checks pass for planning with existing stack, prior art and guides reviewed.

After design, all FR-001–024 have a service boundary and validation path. Existing ownership, storage and test conventions are retained. No unresolved design questions or exceptions. Implementation checks remain for the implementation phase.

## Project Structure

### Documentation (this feature)

```text
specs/001-add-gitea-apps/
  spec.md
  plan.md
  research.md
  data-model.md
  contracts/apps.md
  quickstart.md
```

### Source Code (repository root)

```text
models/apps/                 registrations, grants, scopes and queries
modelmigration/v29/          schema upgrades
modules/setting/             instance settings
modules/structs/             REST representations
services/apps/               commands and policy
services/auth/               credential adapters
routers/api/v1/              REST routes and Swagger
routers/web/                 settings, directory, consent and admin
templates/                   server-rendered screens
web_src/                     interactive forms and styles
tests/integration/           transport and persistence coverage
tests/e2e/                   owner and developer journeys
```

**Structure decision** Add apps packages alongside existing domains. Keep HTTP parsing in routers, transactional decisions in services and database queries in models. Pass a typed principal through request context to avoid router dependencies in models.

## Design sequence

1. **Registration and governance (FR-001–003, 020–024)** Register models and migration, load instance settings, then build a single creation transaction and owner service. Use services/audit with field-name allowlists. Add separate personal, organization and site admin pages and REST management. Localize only in options/locale/locale_en-US.json. Process logos through the same bounded loader for preview and edits.
2. **Installation and containment (FR-004–011)** Build directory, review, requests and selection management. Wire repository transfers and deletion into scope invalidation. Lock the installation during issuance and grant changes. Add proof-only routes and a shared resource policy before enabling any app transport. Send permission and event diffs to account owners via notifications and mail after commit.
3. **Operations (FR-010, 013, 017)** Integrate services/auth DataStore with routers/api/v1/api.go, routers/web/repo/githttp.go, services/lfs/server.go and routers/api/packages/api.go. Apply category checks alongside models/perm/access/repo_permission.go. Filter list queries before pagination. Preserve the parent credential reference in registry and LFS exchanges, proxy app downloads through authenticated handlers. Extend protected branch selectors and project check transitions into models/git commit statuses consumed by services/pull.
4. **Delegation and setup (FR-012–013, 018–019)** Extend routers/web/auth/oauth2_provider.go and services/oauth2_provider for linked clients. Bind grant identity through renewal, API writes, serializers and author templates. Add manifest preview and atomic conversion using the registration service.
5. **Events and reporting (FR-014–016, 023–024)** Fan out in services/webhook alongside PrepareWebhooks. Extend HookTask and guard Deliver on every attempt. Aggregate audit and delivery records on the admin page. Regenerate Swagger and run [validation](quickstart.md).

See [research](research.md), [state and persistence](data-model.md) and [interfaces](contracts/apps.md).

## Complexity Tracking

No gate violations. Repository snapshots add rows proportional to issued scope. Purge expired scope rows in batches while retaining secret-free audit summaries.
