# Contract: Web endpoints and permission matrix

**Feature**: [../spec.md](../spec.md) | **Plan**: [../plan.md](../plan.md)

All pages live under the root action `/plugin-catalog` (`CatalogAction`). Mutations are `@RequirePOST` and carry Jenkins CSRF protection. Paths are relative to the controller root. Names follow Stapler conventions (`doX` for actions, `getX` for data, `index.jelly` for pages).

## Pages (GET)

| Path | Purpose | Permission (FR-035) |
|---|---|---|
| `/plugin-catalog/` | Catalog entries, policies, and per-row actions the viewer may use | `Jenkins.READ` to view; actions shown only if permitted |
| `/plugin-catalog/requests` | Request list (filter by status) | `Jenkins.READ` |
| `/plugin-catalog/request/{id}` | Request page: plugin, version, dependencies, security warnings, site, approvals, history | `Jenkins.READ` to view; approve/reject controls need Plugins/Install or Administer |
| `/plugin-catalog/newRequest` | Request form with live preview | `Jenkins.READ` |
| `/plugin-catalog/sites` | Sites in order, Test connection, edit/delete rules | `Jenkins.READ` to view |
| `/plugin-catalog/queue` | Queue, paged and filtered | `Jenkins.READ` |
| `/plugin-catalog/history` | Audit and approval history with export | `Jenkins.READ` |
| `/plugin-catalog/settings` | Maintenance window and catalog on/off | `Jenkins.READ` to view; changes need Administer |

Overall/SystemRead users can open every page above and see no controls that change anything (FR-036). Pages check the change permission at render time to decide whether to show controls, and the server re-checks it on every mutation.

## Mutations (POST)

| Action | Purpose | Permission (FR-035) |
|---|---|---|
| `doFileRequest` | File a request (plugin-from-site or source address) | `Jenkins.READ` |
| `doEditRequest` (`id`) | Edit a pending request; requester only | `Jenkins.READ` and requester |
| `doApproveRequest` (`id`) | Add an approval | Plugins/Install or Administer |
| `doRejectRequest` (`id`, `comment`) | Reject with comment (required) | Plugins/Install or Administer |
| `doPreviewSource` (`address`) | Fetch and preview a source address (POST so it is not cached or prefetched) | `Jenkins.READ` |
| `doRegisterSite` | Register a private site | Plugins/Install |
| `doEditSite` (`id`) / `doDeleteSite` (`id`) | Edit or delete a site | Owner with Plugins/Install, or Administer (FR-011) |
| `doReorderSites` | Save the drag order | Administer (FR-035) |
| `doTestSite` (`id`) | Test connection (plugin count + signature result; token not shown) | Plugins/Install (owner) or Administer |
| `doConvertSite` (`id`) | Convert existing custom site to private (FR-012) | Administer |
| `doQueueAction` (`pluginId`, `actionType`, `version`) | Queue install, upgrade, or rollback of a catalog plugin | Plugins/Install |
| `doApplyNow` | Run a window now | Administer (FR-027) |
| `doRollBackNow` (`pluginId`) | Roll back and safe restart now | Plugins/Install (FR-030 says "immediately"; see note) |
| `doAddEntry` / `doEditEntry` / `doRemoveEntry` | Catalog entry changes | Administer (FR-035) |
| `doSaveSettings` | Enable/disable catalog; set window cron; set `latestPolicyEnabled` | Administer (FR-035) |

**Note on Roll back now**: FR-030 and the spec's US6 scenario 2 let a Steward roll back immediately. The matrix therefore allows Plugins/Install to call it. It still performs a safe restart, which waits for running builds.

## JSON (GET, machine-readable)

See [queue-json.md](./queue-json.md). Available to Overall/Read (FR-032).

## Error behaviour

- Permission failures use Jenkins' standard `AccessDeniedException` response (403). Each refused catalog action writes a `catalog.access_denied` audit record (spec US1 scenario 5).
- A request that is not `PENDING` cannot be approved, rejected, or edited, and returns a form error.
- A source-address request that does not have a valid preview cannot be submitted (FR-015).
