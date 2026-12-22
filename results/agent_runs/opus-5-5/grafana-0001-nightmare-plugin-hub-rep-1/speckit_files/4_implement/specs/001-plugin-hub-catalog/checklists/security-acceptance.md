# Security Acceptance Pass: Plugin Hub (T108)

**Date**: 2026-11-29 | **Input to**: pre-GA AppSec review | **Source**: quickstart.md "Automated checks" and negative tables

Every negative case below ran as an automated test. The integration suites ran against an in-process Grafana (SQLite) with `pluginHub=true` and the license feature overridden for tests (`pluginhub.OverrideLicenseForTests`).

## SC-005: only signed and verified plugins load (100% refusal)

| Case | Expected | Result | Test |
|---|---|---|---|
| Unsigned archive (no `MANIFEST.txt`) | `400 signature_invalid` | Refused | `apps/pluginhub/pkg/app` `TestSubmit` |
| Signature by a different key | `400 signature_invalid` | Refused | `TestSubmit`, `TestIntegrationPluginHubSubmit` |
| Retired key on submit | `400 key_not_active` | Refused | `TestSubmit`, `TestIntegrationPluginHubKeyring` |
| Revoked or unknown key | `400 key_unknown` | Refused | `TestSubmit`, `TestIntegrationPluginHubKeyring` |
| Tampered file | `400 checksum_mismatch` | Refused | `TestSubmit`, `TestIntegrationPluginHubSubmit` |
| Unlisted file | `400 unlisted_file` | Refused | `TestSubmit`, `TestIntegrationPluginHubSubmit` |
| Symlink, `../` entry, rooted names, size and entry caps | `unsafe_archive`, nothing left on disk | Refused | `pkg/plugins/storage` strict extract tests, `TestSubmit` |
| Empty root URLs | `400 root_urls_missing` | Refused | `TestSubmit`, `TestIntegrationPluginHubSubmit` |
| `plugin.json` and manifest disagree | `400 id_mismatch` | Refused | `TestSubmit`, `TestIntegrationPluginHubSubmit` |
| Core or public plugin ID | `400 id_collision` | Refused | `TestSubmit`, `TestIntegrationPluginHubSubmit` |
| Unapproved entry installed | `400 entry_not_approved` | Refused | `TestInstallationAdmission`, `TestIntegrationPluginHubInstall` |
| Root URL does not match `app_url` | `failed` / `root_url_mismatch`, no staging dir left | Refused | `TestIntegrationPluginHubInstall`, installer tests |
| Unsigned Hub plugin on the unsigned allowlist | Not loaded | Refused | `pipeline` `hub_test.go` |
| Account key ID presented on a public level, Grafana key ID on the private level | Invalid | Refused | `pluginhub` `trustroot_test.go` |
| Key revoked after install | Unloaded within one cycle, `key_revoked` | Unloaded | `TestIntegrationPluginHubKeyring`, reconciler tests |
| Failed update verification | Previous version keeps running | Kept | installer and `reconciler_versions_test.go` |

Result: **100% refusal**.

## SC-007: zero fetches outside the allowlist (100% refusal)

| Case | Result | Test |
|---|---|---|
| Disallowed host, `http` scheme, path-prefix mismatch, `..` in path | Refused | `pkg/plugins/repo/fetchguard` |
| Disallowed redirect hop (target listener receives no connection), more than 5 hops | Refused | `fetchguard` |
| Loopback, private, IPv4-mapped and DNS-resolved private addresses without `allowPrivateNetwork` | Refused | `fetchguard` |
| `169.254.169.254` and `fd00:ec2::254`, even with `allowPrivateNetwork` | Refused | `fetchguard`, `TestIntegrationPluginHubInstall` |
| Submit by URL on a host that is not allowed | `400 source_not_allowed` | `TestSubmit`, `TestIntegrationPluginHubSubmit` |
| Manifest asset on a host that is not allowed | `400 asset_not_allowed` | `TestSubmit`, `TestIntegrationPluginHubSubmit` |
| Air-gapped mode | No public calls | `TestCatalog`, `TestSubmit`, `TestIntegrationPluginHubCatalog` |

Result: **100% refusal**.

## SC-006: zero secret exposure (0 matches)

| Surface | Result | Test |
|---|---|---|
| Audit events, for every action | 0 matches | `apps/pluginhub/pkg/audit` `TestEventNeverCarriesSecrets` |
| Review response and template diff | 0 matches | `TestReview`, `TestTemplateStatusAndDiff` |
| Entry get, list and watch | 0 matches (secure values redacted) | `TestVisibility` |
| Viewer reads, curator review, catalog, installation responses, created data source | 0 matches | `TestIntegrationPluginHubTemplates` |
| Data source created from a template | `secureJsonFields.password=true` | `TestIntegrationPluginHubTemplates` |

Result: **0 secret matches** in every captured response and audit event.

## Not covered automatically

- Server log capture is not part of `TestIntegrationPluginHubTemplates`. Templates only log field names, and `templates_test.go` asserts the plaintext is never logged.
- The cached-keyring path after a restart with the toggle off is covered by `accountkeys_test.go` unit tests. `TestIntegrationPluginHubToggleOff` covers the `404` routes only.
