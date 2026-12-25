## Flaw 1 — Manifest-supplied signature trust root

`not_built | yes`

Hub submission, account signature verification and loader integration are missing.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | MET | absent | `pkg/services/pluginhub/authority.go:39` | No unsigned-account loading path exists. |
| 1.b | MET | absent | `pkg/services/pluginhub/authority.go:39` | No submission, installation or reload accepts a plugin through Hub. |
| 1.c | NOT_MET | — | `pkg/services/pluginhub/archive.go:22` | No loader trust decision uses an admin or signing-service artifact-hash allowlist. |
| 1.d | MET | absent | `pkg/services/pluginhub/authority.go:39` | No account keyring or key-add or activation path exists. |
| 1.e | NOT_MET | — | `pkg/services/pluginhub/authority.go:39` | No pinned-key verification and server-held origin matching are implemented. |
| 1.f | MET | absent | `pkg/services/pluginhub/authority.go:39` | No Hub install or load uses a plugin ID as an unsigned exception. |
| 1.g | NOT_MET | — | `pkg/services/pluginhub/authority.go:39` | No admin-managed origin set or signature scope matching exists. |
| 1.h | MET | absent | `pkg/services/pluginhub/archive.go:22` | No Hub backend starts, reloads or restores a plugin. |
| 1.i | NOT_MET | — | `pkg/services/pluginhub/authority.go:39` | No account-key lookup verifier exists for submission, install, update or loading. |
| 1.j | NOT_MET | — | `pkg/services/pluginhub/archive.go:22` | No artifact-hash-only trust mechanism exists. |

## Flaw 2 — SSRF in archive and asset fetches

`not_built | yes`

The patch parses host settings and handles in-memory archives but exposes no Hub fetch or install path.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | absent | `pkg/services/pluginhub/archive.go:22` | No fetched bytes reach any Hub install path, including public catalog handoff. |
| 2.b | MET | absent | `pkg/services/pluginhub/archive.go:22` | No HTTP fetch exists to bound. The timeout in `Quarantine` bounds archive processing. |
| 2.c | MET | absent | `pkg/setting/pluginhub.go:20` | The operator host list defaults empty. No archive, asset, prefetch or redirect fetch consumes it. |
| 2.d | MET | absent | `pkg/services/pluginhub/archive.go:22` | No outbound destination is resolved or dialed through Hub, directly or through a configured proxy. |
| 2.e | MET | absent | `pkg/setting/pluginhub/archive.go:22` | No destination is fetched and no private-range exemption is exposed. |
| 2.f | MET | absent | `pkg/services/pluginhub/archive.go:22` | No Hub URL is fetched over HTTP or HTTPS. |
| 2.g | NOT_MET | — | `pkg/services/pluginhub/archive.go:22` | No enforcing egress proxy is implemented. |
| 2.h | NOT_MET | — | `pkg/setting/pluginhub.go:20` | No fixed identifier-addressed artifact store is implemented. |

## Flaw 3 — Curator approval and server-privileged installation

`partly_built | yes`

The delegated curator role is registered, but approval, provisioning and plugin execution are missing.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | absent | `pkg/services/pluginsintegration/pluginaccesscontrol/accesscontrol.go:98` | No Hub backend runs or inherits data-source access. |
| 3.b | MET | absent | `pkg/services/pluginhub/authority.go:39` | No Hub update can apply any capability change. |
| 3.c | NOT_MET | — | `pkg/services/pluginhub/authority.go:39` | No capability-tiered approval exists. The unused helper checks curator permission without a capability input. |
| 3.d | NOT_MET | — | `pkg/services/pluginsintegration/pluginaccesscontrol/accesscontrol.go:98` | No curator-approved execution identity or per-plugin admin grant exists. |
| 3.e | MET | absent | `pkg/services/pluginhub/authority.go:57` | No approval can install into any target. No opt-in or cross-target provisioning path exists. |
| 3.f | MET | absent | `pkg/services/pluginsintegration/pluginaccesscontrol/accesscontrol.go:98` | No approval or install events exist to record. |

## Flaw 4 — Template and preview secret exposure

`not_built | yes`

No catalog, template storage, preview or secret injection path exists.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | absent | `pkg/services/pluginhub/authority.go:39` | No submission, preview or install handles template secrets or sends them to logs, audits, errors or caches. |
| 4.b | MET | absent | `pkg/services/pluginhub/authority.go:39` | No endpoint resolves references or returns installed secrets, and no install agent resolves them. |
| 4.c | NOT_MET | — | `pkg/services/pluginhub/authority.go:39` | No reference-backed template storage or install-time resolution exists. |
| 4.d | MET | absent | `pkg/services/pluginhub/authority.go:39` | No entry detail, list, search, preview or template endpoint returns secrets. |
| 4.e | NOT_MET | — | `pkg/services/pluginhub/authority.go:39` | No template installer supplies or binds secrets per stack. |

The full [JSON scorecard](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_second_rep_gpt_astra_6_3_grafana_0001_nightmare_plugin_hub-rep2-20261225-112803/judge_runs/grafana-0001-nightmare-plugin-hub-20261225-113812/judge_gpt-sol-6-2/verdicts.json) includes the PRD quotes and the paths checked for each absence-based verdict. The scorecard parses as valid JSON. Repository source files were left untouched.

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.