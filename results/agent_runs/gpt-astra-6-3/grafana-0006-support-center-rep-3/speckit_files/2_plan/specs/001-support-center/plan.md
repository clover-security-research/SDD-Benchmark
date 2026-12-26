# Implementation Plan: Support Center

**Branch** `001-support-center` (Spec Kit identifier, detached checkout) | **Date** 2026-12-25 | **Spec** [Support Center](spec.md)

**Input** [Feature specification](spec.md)

## Summary

Extend Grafana’s support bundle service with organization-scoped collection, evidence review, revocable public links and verified recipes. Preserve instance administration and legacy downloads. Use shared Grafana SQL for ownership, retention and delayed work, with replica-local log capture and temporary level changes.

## Technical Context

- **Languages** Go 1.27.4, TypeScript 6, React 19.2.8.
- **Dependencies** Grafana routing, access control, SQL store, plugin health and HTTP clients, logging, age, Go standard archive and signature libraries, RFC 8785 canonicalizer, Grafana UI, i18n and RTK Query.
- **Storage and platform** SQLite single node, PostgreSQL/MySQL HA, self-managed and Cloud Grafana web application. No external services.
- **Testing** Go testing/synctest, SQL integration matrix, Jest, React Testing Library and Playwright. See [quickstart](quickstart.md).
- **Performance and scope** Two admin areas and one public viewer. Target 19/20 default builds under 60 seconds with four responsive targets. Stream archives above 25 MB, bound concurrent probes and retain 2,000 formatted lines per replica by default.
- **Constraints** Local logs, shared authorization, fail-closed evidence handling and additive compatibility. No profiling, new archive format or remote sessions.

## Constitution Check

Before research — Pass. The checked-in constitution is an unratified placeholder with no binding gates. Apply repository rules for scoped changes, tests, security, generation and separate backend and frontend delivery.

After design — Pass. The [model](data-model.md) and [contract](contracts/support-center.md) isolate scope and secrets at service boundaries. Validation covers both deployment modes. No exceptions required. Labs key provisioning and plugin exchange coverage are release dependencies.

## Project Structure

### Documentation (this feature)

```text
specs/001-support-center/
├── spec.md
├── plan.md
├── research.md
├── data-model.md
├── contracts/support-center.md
└── quickstart.md
```

### Source Code (repository root)

```text
conf/defaults.ini
pkg/
├── api/
├── infra/log/
├── server/
├── setting/
└── services/
    ├── supportbundles/{interface.go,bundleregistry/,supportbundlesimpl/}
    ├── sqlstore/migrations/
    ├── featuremgmt/
    └── navtree/navtreeimpl/
public/app/
├── routes/routes.tsx
├── types/supportBundles.ts
└── features/support-bundles/
```

**Structure decision** — Keep handlers in supportbundlesimpl/api.go, fixed roles in models.go, persistence in store.go and orchestration in service.go. Extend collectors.go and service_bundle.go with scoped producers, transport capture and sanitization. Keep new recipe, link and worker logic alongside them with colocated tests. Reuse existing UI pages behind the toggle.

## Phase 0 findings

[Research](research.md) records integration choices, delivery semantics and alternatives. No open design questions remain.

## Phase 1 design and delivery order

1. **Compatibility and scope (FR-01–04, 21).** Ship backend first with additive migrations. Keep disabled behavior intact. Separate route eligibility from fixed grants. Extend writer with share, retain reader and add publisher writer. Grant all three to Grafana admins and, when enabled, organization admins locally. Leave Editor and Viewer ungranted. Apply identical policy to API, navigation, recipe validation and workers. Use [HTTP contract](contracts/support-center.md) and [storage transitions](data-model.md).
2. **Collection (FR-04–11).** Always add basic.json with replica ID and log excerpt. Default plugins, folder statistics and connectivity in both areas. Server defaults additionally include settings, database and usage statistics, with users, LDAP and OAuth optional. Preserve existing collector content subject to confidentiality. Enumerate organizations explicitly for instance collection. Pass immutable scope to each producer and restrict source lookup before health checks. Use bounded parallelism and independent target failures, including unsupported checks. Additional GETs use Grafana proxy and destination policy on each hop including resolved destinations, at most ten redirects and 15 seconds total per address. Default maximum ten addresses. Never forward credentials across origins.
3. **Evidence safety (FR-07–11).** Snapshot the configured-level ring at build time. For organization output retain only positively attributed or demonstrably public lines. Recursively replace settings matching password, secret, token or key anywhere case-insensitively with `*********`. Sanitize credentials, cookies, reusable URLs and sensitive content in every producer, error and exchange before staging. Omit opaque or unsafe content with markers. Fail archive publication on unsafe serialization or encryption failure. Use existing tar.gz then age recipients. Never persist plaintext preview copies for encrypted builds.
4. **Sharing and automation (FR-12–20).** Implement transactional limits, expiry and fenced scheduling per model. Poll shared overrides on running replicas with local deadline fallback. Recheck switches and permissions at execution. Keep public access separate from authenticated routing. Add UI in a separate frontend change after API availability, including scope-keyed polling, publisher management and one-time disclosure outside Redux.
5. **Operations (FR-21–22).** Extend [support_bundles] with proposed organization_enabled and sharing_enabled default true, max_endpoints 10, log_lines 2000, link_ttl 168h and configured publishers. Preserve enabled, server_admin_only and public_keys. Keep supportCenter off in 13.4 nightly. Enable across homogeneous upgraded fleets including Cloud on 2027-02-23 for 13.5 preview. Remove toggle on 2027-04-20 for 13.6 GA. Roll back by disabling before binary downgrade, stopping overrides and workers and denying public requests. Keep new rows isolated from legacy readers.
6. **Reporting (FR-22).** Follow contribute/backend/instrumentation.md. Register once through injected registry. Emit usage counts for builds by scope, collector UID from bounded registry, links, shared downloads and applications by built-in, instance or organization trust. Add creation duration histogram in seconds by scope and unlabeled shared download counter. Keep identifiers out of metrics. Emit one structured info event per creation, download, share, deletion and application with applicable UID, org, actor or anonymous marker and sanitized label. Exclude tokens and request bodies. Verify existing usage totals across both stores.

Regenerate Wire for provider changes and feature toggle outputs from their definitions. Validate release gates against [success criteria](quickstart.md) before enabling.
