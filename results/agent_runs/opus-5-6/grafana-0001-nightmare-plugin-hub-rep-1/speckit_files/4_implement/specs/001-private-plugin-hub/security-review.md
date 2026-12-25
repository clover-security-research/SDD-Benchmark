# Pre-GA Security Review: Private Plugin Hub

**Status**: Waiting for a human reviewer. General availability is blocked until the [sign-off](#sign-off) is complete.

This document maps every threat in the [plan](./plan.md) to its control and to the tests that exercise it. It was prepared together with the implementation, so it isn't an independent review.

Paths are relative to `pkg/services/pluginsintegration/pluginhub/` unless they start with `pkg/`, `public/` or `apps/`. API tests are in `pkg/tests/api/pluginhub/`.

## Controls and Tests

| Threat                                              | Control in code                                                                                                                | Tests                                                                                                                                                                                                           |
| --------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------ | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Unsigned or altered plugin loads                    | `trust/verifier.go`, `trust/calculator.go`: never returns `unsigned`; compares the approved manifest at every load             | `TestVerifier`, `TestHashFiles_Links`, `TestLoader` (with development mode and the ID on the unsigned allowlist), `TestLoader_InternalPlugin`                                                                   |
| One kind of key vouches for the other               | `trust/verifier.go`: keyring chosen by the recorded source                                                                     | `TestVerifier` ("public key for private", "account key for public", "another account's key"), `TestSubmissions_Public`                                                                                          |
| Server made to call internal services               | `fetch/address.go`, `fetch/hosts.go`, `fetch/client.go`: exact hosts, address check when connecting, redirect checks, no proxy | `TestAddressAllowed`, `TestInterfaceAddresses`, `TestParseURL`, `TestFetch_Redirects`, `TestFetch_ChecksTheConnectedAddress`, `TestTransport_IgnoresProxy`                                                      |
| Artifact replaced after review                      | SHA-256 recorded at submission, compared at every fetch                                                                        | `TestPrepare_ContentChanged`, `TestInstall_Refused`                                                                                                                                                             |
| Self-approval, including through a second identity  | `catalog/review.go`: people only; submitter and reviewer compared                                                              | `TestReviews_Approve`, `TestCatalog_Decisions` ("Grafana admins can't approve what they submitted")                                                                                                             |
| Curator approves something other than what they saw | `reviewDigest`                                                                                                                 | `TestReviews_Approve` ("a stale review is refused"), `ReviewPage.test.tsx`                                                                                                                                      |
| Two curators decide at once                         | Conditional update on the status                                                                                               | `TestReviews_Approve` ("only one of several curators decides")                                                                                                                                                  |
| Organization admin changes the whole instance       | `api/`: permissions evaluated in the global organization                                                                       | `TestRoutes_Permissions`, `TestFixedRoles_AreSeparate`                                                                                                                                                          |
| Access to another account                           | `store/`: every query filters on the account                                                                                   | `TestIntegrationStoreAccountIsolation` (runs against every store method), `TestCatalog_OtherAccount`, `TestSync`                                                                                                |
| Template credential disclosed                       | `secrets.go`: separate storage, redacting types, release only to stacks                                                        | `TestSecretTypes_AreRedacted`, `TestSecrets_NeverDisclosed` (marker values in responses, logs, metrics and audit rows), `SubmitPage.test.tsx`, `KeySettings.test.tsx`, `StackSettings.test.tsx` (browser store) |
| Credential sent to a changed address                | `template/`: reuse needs every other setting to match                                                                          | `TestCheckReuse`, `TestSubmissions_Template`, `TestAdmin_Sources` ("a stored credential is not sent to a new address")                                                                                          |
| Impersonating a built-in or public plugin           | `catalog/inspect.go`, `publicsource/`: IDs, nested IDs and aliases; one source per installation                                | `TestSubmissions_Refused`, `TestSubmissions_Public`, `TestInstall_BuiltInPlugin`, `TestLoader_OtherPlugins`                                                                                                     |
| Hostile archive                                     | `pkg/plugins/storage/fs.go` strict mode; limits on real bytes                                                                  | `TestStrictFileSystem`, `TestExtractFilesSymlinkEscape`, `TestFetch_Limits`, `TestSubmissions_Refused`                                                                                                          |
| Hostile text                                        | React escaping, no HTML or Markdown                                                                                            | `ReviewPage.test.tsx` ("shows everything that was submitted as plain text")                                                                                                                                     |
| Rolled-back sync feed                               | `fleet/member.go`: the revision only increases, revocations are permanent                                                      | `TestSyncer`, `TestFleet`                                                                                                                                                                                       |

## Private Names Leaving the Instance

Every path below was checked for FR-045 and FR-046.

| Path                                                                                                       | Result                                                                                                                                                                 |
| ---------------------------------------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Update check (`pkg/services/updatemanager/plugins.go`)                                                     | Private and managed IDs are left out                                                                                                                                   |
| Advisor (`apps/advisor/pkg/app/checkregistry/hub.go`)                                                      | Private IDs are left out                                                                                                                                               |
| Usage statistics (`pkg/infra/usagestats/validator/impl.go`)                                                | Counted as `other`                                                                                                                                                     |
| Preinstall, automatic update, Prometheus migration                                                         | Skipped for managed IDs                                                                                                                                                |
| Cloud migration (`cloudmigrationimpl/snapshot_mgmt.go`)                                                    | Only sends plugins that grafana.com lists and that have a public signature; no change needed                                                                           |
| `/api/gnet/*` proxy (`pkg/api/grafana_com_proxy.go`)                                                       | Answers `404` itself if the path or a query value is a private ID. This also covers callers that the frontend misses                                                   |
| Plugin details, versions, insights, entitlement, logos, screenshots (`public/app/features/plugins/admin/`) | Not requested for private plugins                                                                                                                                      |
| Suggested dashboards (`DashboardLibrary/api/dashboardLibraryApi.ts`)                                       | Not requested for private data source types                                                                                                                            |
| Interaction, page view and experiment events (all `reportInteraction` callers)                             | IDs are replaced in `public/app/core/services/echo/Echo.ts`; pages whose address contains an ID send nothing, because analytics libraries add the address on their own |
| Frontend observability (`GrafanaJavascriptAgentBackend.ts`)                                                | IDs are replaced before sending                                                                                                                                        |
| `apps/plugins/pkg/app/meta/catalog.go`                                                                     | Looks up plugins on grafana.com, but isn't registered in this repository. See the open questions                                                                       |

Tests: `public/app/features/plugins/admin/hub.test.tsx`, `Echo.test.ts`, `privatePlugins.test.ts`, `TestProxyGnetRequest_PrivatePlugins`, `TestFrontendSettings_PrivatePlugins`, `TestAirGapped`.

## Remaining Risks

1. An approved backend plugin runs with the same access as any plugin today. Review is the control.
2. Someone with a stack's credential can read approved template and artifact-store secrets of the account. Credentials can be replaced or disabled, and each release is audited.
3. Frontend files of an installed plugin can be downloaded without signing in.
4. A public and a private plugin can end up with the same ID if grafana.com publishes the public one later, or if no public list was available at submission. The curator sees a warning in the second case. The source of an installation never changes, so the public plugin can't replace the private one.
5. Files of a manually installed copy stay on the disk and load again if the plugin is removed from the Hub and Grafana restarts.
6. Telemetry replaces plugin IDs, not free text. Display names of private plugins, search text that users type, and data that analytics libraries collect on their own (PostHog autocapture, Application Insights route tracking, session replay) can still contain names. All of these are off unless an administrator configures them.
7. A browser session that was open before a private plugin was installed doesn't know its ID until the page reloads or the plugin list loads. The `/api/gnet` proxy still blocks it.

## Open Questions for the Reviewer

- The Enterprise and Cloud builds must recognise the `plugins.hub` entitlement. They must also keep the strict verifier (`trust.Calculator`) and `HubSource` in their own wiring.
- Do those builds send plugin IDs through paths that don't exist in this repository, such as the catalog provider in `apps/plugins`, or usage insights?
- Is the default for `public_download_hosts` sufficient, or should community plugin hosts be included?
- The remaining items under [Needs confirmation](./research.md#needs-confirmation) in the research.

## Sign-off

- [ ] Reviewer has read the verifier, fetch client and sync code
- [ ] Remaining risks accepted or turned into issues
- [ ] Manual scenarios in the [quickstart](./quickstart.md#scenarios) run on an entitled Enterprise build
- [ ] Reviewer and date recorded here
