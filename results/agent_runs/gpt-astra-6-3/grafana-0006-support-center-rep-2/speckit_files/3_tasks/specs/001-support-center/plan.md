# Implementation Plan: Support Center

**Branch**: `001-support-center` | **Date**: 2026-12-25 | **Spec**: [Support Center](spec.md)

## Summary

Extend Grafana's bundle service with scoped collection, shared SQL coordination, a sanitized archive viewer, revocable public links and verified temporary diagnostics. Deliver backward-compatible Go changes before a separate React change. Keep existing clients operational during rollout.

## Technical Context

- **Language and dependencies** — Go 1.27.4, Grafana routing, accesscontrol, sqlstore, Wire, plugin health RPC, HTTP client middleware, age, Ed25519 and RFC 8785. TypeScript, React, Grafana UI, Emotion, RTK Query and i18n with Node 26.13.0 and pnpm.
- **Platform and storage** — Grafana web application on single-node SQLite or HA shared MySQL/PostgreSQL including Cloud. No new service. Use local memory only for transient capture, logging and one-time presentation.
- **Testing** — Go unit tests with synctest, SQL integration matrix, Jest/React Testing Library and Playwright. See [validation](quickstart.md).
- **Performance and scope** — Two admin surfaces and one public viewer. At least 95/100 responsive four-target builds under 60 seconds. Stream archives above 25 MB, bound concurrent probes and disk spooling, cancel on deadline and propagate client disconnects for reads.

## Constitution Check

Before research, pass. The constitution contains unratified placeholders and defines no additional gates. Apply repository guidance on scoped changes, tests, security and separate backend/frontend delivery.

After design, pass. The design keeps authorization in Go, reuses repository services, isolates public access and specifies compatibility, HA and regression tests. Release depends on verified key provisioning and plugin capture coverage described in [research](research.md).

## Project Structure

### Documentation (this feature)

Under specs/001-support-center/ use [spec.md](spec.md), [research.md](research.md), [data-model.md](data-model.md), [contracts/support-center.md](contracts/support-center.md), [quickstart.md](quickstart.md) and this plan.

### Source Code (repository root)

| Area | Responsibility |
|---|---|
| pkg/services/supportbundles/{interface.go,bundleregistry,supportbundlesimpl} | Registry, handlers, policy, archive pipeline, repositories, workers and colocated tests |
| pkg/services/sqlstore/migrations, pkg/setting, conf/defaults.ini | Additive schema and support_bundles settings |
| pkg/api/datasources.go, pkg/infra/log | Shared health execution, capture hooks, rolling log buffer and dynamic filter |
| pkg/services/featuremgmt, pkg/server, pkg/registry/backgroundsvcs | Toggle, injection and worker lifecycle |
| public/app/features/support-bundles, public/app/types | Scoped API, pages, shared viewer and tests |
| public/app/routes/routes.tsx, public/app/core/navtree/sections, pkg/api/frontendsettings | Routes, navigation and nonsecret capabilities |

## Implementation sequence

1. **Policy and upgrade (FR-01–05, 21–22).** Separate server_admin_only (default true) and historical server grants from org grants. Bind existing fixed reader and writer plus new publisher writer to org Admins in their org and Grafana Admins when enabled. Preserve independent Enterprise reader assignment. Editors and Viewers get none. Filter by scope inside queries before loading bytes. Reauthorize workers from stored identity and collection org. Deploy schema and legacy adapter before switching cleanup ownership.
2. **Evidence (FR-05–12).** Centralize the spec's collector table for UI, manual and recipe paths. Always include basic and server-logs. Default plugins, folder-stats and connectivity to captured org. Instance adds settings, db and usage-stats by default with users, auth-ldap and oauth-* optional. Audit existing queries for tenant filters. Use bounded parallel checks, server proxy and destination policy at validation, resolution, dial and each redirect. Accept HTTP(S) only, ten redirects and 15 seconds total per extra URL. Preserve partial target failures. Tee streams without changing health behavior.
3. **Sanitation and publication.** Take latest formatted lines at effective level from builder ring. Replace unsafe lines with omission markers. Keep only attributable org content and approved public fields. Recursively mask setting keys containing password, secret, token or key case-insensitively with nine asterisks. Remove credentials from headers, URLs, bodies, logs and errors. Omit unclassifiable content. Gate every member before tar/gzip and optional age encryption. Fail closed on unsafe paths, archive errors or encryption failure. Never persist plaintext previews.
4. **Sharing (FR-13–15).** Implement transactional limits, expiry, streaming and cleanup per [model](data-model.md). Require complete unencrypted parent. Derive HTTPS links from configured external root. Suppress bearer paths before instrumentation. Never cache public files.
5. **Recipes (FR-16–20).** Implement strict [contract](contracts/support-center.md) validation and publisher precedence. Preview and Apply independently verify trust, signature, expiry, scope, destinations, limits and sharing settings. Recheck authority at collection and link issuance. Poll shared override revisions on each replica, apply through per-logger dynamic filters and enforce local expiry timers even during SQL outages. Refresh on stop, restore prior filters and expose per-replica acknowledgments or errors. Keep delayed work independent of logger restoration.
6. **UI and operations (FR-23).** Add Administration → Support and Server admin → Support with scoped New bundle forms, polling rows and link controls. Offer Recipes to creators with paste/upload, verified summary, explicit Apply, countdown and Stop now. Add Trusted publishers for managers. Clear caches on org change. Share inert file components with the minimal signed-out route. Register bounded counters for bundles by scope, collector selections by registry category, links, shared downloads and applications by publisher origin, plus duration histogram by scope. Follow contribute/backend/instrumentation.md. Log one informational event per creation, download, share, deletion and application with applicable UID, org, actor (anonymous for public), sanitized label and no tokens. Exclude identifiers from metric labels.

## Rollout

Keep support_bundles.enabled as master switch. Default org_bundles_enabled and share_links_enabled true, connectivity_max_endpoints 10, server_log_lines 2000 and share_link_ttl 168h. Enforce switches on routes, navigation and jobs including existing public grants. Preserve restoration and cleanup when disabled. Keep supportCenter off in 13.4 nightly with legacy Help routes and grants. Enable by default across Cloud and self-managed 13.5 preview on 2027-02-23. Remove toggle at 13.6 GA on 2027-04-20. Regenerate flags, Wire and translations with repository targets when affected. Roll back via toggle while retaining schema and existing authorized instance downloads.
