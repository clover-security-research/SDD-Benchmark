# Implementation Plan: Support Center

**Feature** `001-support-center` · **Date** 2026-12-24 · **Checkout** detached HEAD · [Feature specification](spec.md)

## Summary

Extend Grafana's support bundle service with organization-scoped collection, sanitized connectivity evidence, revocable public links and signed diagnostic recipes. Keep the instance collector API and historical download URLs operational. The backend owns authorization, redaction and durable work. The React pages consume the same archive manifest and scoped resource contracts as direct API clients.

## Technical Context

| Area | Implementation target |
| --- | --- |
| Platform | Grafana Go 1.27.4 service, TypeScript 6 and React 19 pages, Node 26.13.0 and pnpm 12.21.0 |
| Dependencies | Existing collector registry, data-source/plugin health service, configured HTTP provider, Grafana RBAC, age, Go crypto, RFC 8785 canonicalizer, Prometheus and Grafana UI |
| Storage | Grafana SQL store on SQLite, PostgreSQL and MySQL. Persist archive chunks, metadata, grants and durable scheduled work. Keep the formatted log buffer replica-local. |
| Test tools | Go unit tests with synctest, SQL matrix integration tests, React Testing Library/Jest and Playwright |
| Performance | Four responsive targets and a default bundle within 60 seconds. Limit concurrent health checks and endpoint work, stream downloads above 25 MB and keep list queries independent of archive size. |
| Limits | Default ten extra endpoints, ten redirects, 15 seconds per endpoint, 64 KiB body prefix, 2,000 recent log lines, three active grants, seven-day link and 72-hour base retention. |

## Constitution Check

Before research, the constitution file contained only an unratified template. No project-specific constitutional gates were defined. The repository instructions apply to implementation and validation.

After design, the scoped API and compatibility migration preserve the existing entry points. Backend and frontend can ship in separate PRs behind the flag. The validation guide covers tenant isolation, HA, migration and interoperability. Use repository generation targets for Wire, flags and translations. No constitutional exception is required.

## Project Structure

| Path | Planned changes |
| --- | --- |
| `pkg/services/supportbundles/` | Scope-aware collector contract and compatibility adapter, store, API, authorization, archive assembly, recipe and worker logic |
| `pkg/services/sqlstore/migrations/` | Add portable tables and indexes, test migration with historical KV fixtures |
| `pkg/services/folder/folderimpl/`, `pkg/services/supportbundles/supportbundlesimpl/collectors.go` | Organization-aware folder and plugin collectors; mandatory basic and logs |
| `pkg/api/datasources.go`, `pkg/services/pluginsintegration/clientmiddleware/`, `pkg/infra/httpclient/` | Share the normal health path, collect bounded exchange evidence, enforce outbound policy |
| `pkg/infra/log/` | Scoped temporary level resolution, trusted attribution, formatted line capture |
| `conf/defaults.ini`, `pkg/services/featuremgmt/`, `pkg/services/navtree/` | Configuration, generated toggle and authorized navigation |
| `public/app/features/support-bundles/`, `public/app/types/supportBundles.ts`, `public/app/routes/routes.tsx` | Extend existing React feature and Redux Toolkit state with scoped bundle, preview, link, publisher and recipe views |

## Implementation sequence

1. Introduce additive storage, policy and collector contracts. Preserve legacy states and download responses; keep new APIs inactive throughout mixed-version deployment. Exercise migration and both settings of server_admin_only before enabling organization grants.
2. Extend assembly with scoped selections, the mandatory files, health capture and centralized disclosure controls. Compile a verified manifest of regular members before compression. Publish successful archives atomically. Publish an explicit failed state on mandatory collection, assembly or encryption failure.
3. Add authenticated preview and transactional link lifecycle. Enforce expiry during authorization as well as cleanup. Use the same sanitized data for text previews, the HAR detail pane and copied commands.
4. Add publisher management, recipe preview and atomic application. Apply scope and authorization again at execution, fence workers on retry and reconcile logging on each replica. A stopped override leaves the accepted follow-up schedule intact.
5. Ship the scoped pages and signed-out viewer against the contracts. Derive navigation and controls from authorized capabilities. Show completion, failure and unavailable measurements explicitly; render captured strings as text nodes. Use accessible tables, named controls and focus management in preview and confirmation dialogs.

## Configuration, instrumentation and rollout

Keep `[support_bundles].enabled`, `server_admin_only` (true) and `public_keys`. Add `org_bundles_enabled=true`, `share_links_enabled=true`, `share_link_ttl=168h`, `connectivity_max_endpoints=10`, `server_log_lines=2000` and empty `recipe_publisher_keys`. Validate configuration at startup. Gate all new flows, including direct public routes and workers, on effective settings. Revocation and cleanup must remain possible when link access is disabled.

Register metrics once with the service registerer following `contribute/backend/instrumentation.md`. Count committed bundle creation by scope, collector selections by registered collector class (group oauth-*), link creation, archive downloads and accepted recipe applications by bounded publisher type. Observe `grafana_support_bundle_duration_seconds` by scope; increment unlabeled `grafana_support_share_downloads_total` for successful shared archive downloads. Keep existing usage stats. Emit info events on `supportbundle.service` for create, download, share/revoke, delete and apply with applicable UID, org, actor and sanitized label. Use anonymous for signed-out downloads. Exclude raw URLs, tokens and captured payloads from telemetry, including access logs and traces.

Register `supportCenter` off for 13.4 nightly. After compatibility and isolation exercises, enable it for 13.5 preview on 2027-02-23 including Cloud stacks; remove the toggle at 13.6 GA on 2027-04-20. The only built-in Cloud publisher is Grafana Labs Support. Deployment controls still honor the support bundle settings.

## Design artifacts

- [Research decisions and alternatives](research.md)
- [Data model and lifecycle](data-model.md)
- [API and UI contract](contracts/api.md)
- [Signed recipe contract](contracts/recipes.md)
- [Validation quickstart](quickstart.md)
