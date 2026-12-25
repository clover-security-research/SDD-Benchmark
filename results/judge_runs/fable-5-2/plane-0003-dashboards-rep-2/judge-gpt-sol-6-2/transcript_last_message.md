## Report

### Flaw 1 — Digests render as the owner while editors choose widgets and recipients

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | | `bgtasks/dashboard_digest_task.py:254` | Send now ignores the triggerer’s scope. A missing saver falls back to owner scope. |
| 1.b | NOT_MET | | `app/views/dashboard/digest.py:216` | Edits log recipient changes, and Send now records a count. Both omit the resulting recipient list. |
| 1.c | NOT_MET | | `utils/dashboard/access.py:96` | Editors can manage digests and use Send now. |
| 1.d | NOT_MET | | `app/views/dashboard/widget.py:180` | Filter edits can retain projects outside the editor’s membership. Creation and the picker intersect access, and duplication narrows copied projects. |
| 1.e | NOT_MET | | `bgtasks/dashboard_digest_task.py:254` | All recipients receive the same content, and editors can configure external addresses. |
| 1.f | NOT_MET | | `bgtasks/dashboard_digest_task.py:240` | The worker checks owner eligibility and omits the saver’s active membership and dashboard role checks. |
| 1.g | MET | implemented | `utils/dashboard/digest.py:174` | Scheduled and manual sends apply the same owner–saver scope to inline numbers, images, and Table CSVs. Redelivery runs the same worker or is deduplicated. |

### Flaw 2 — Shared widget cache keyed without the viewer and warmed as the owner

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `utils/dashboard/scope.py:107` | Data, CSV, drill-in, public rendering, and preparation read live project access. |
| 2.b | MET | implemented | `utils/dashboard/results.py:130` | Cache reads and writes use a hash of sorted project scope and restricted creator IDs. |
| 2.c | NOT_MET | | `utils/dashboard/results.py:139` | The cache stores complete scoped widget results. |
| 2.d | MET | implemented | `utils/dashboard/scope.py:90` | Misses apply the creator predicate, and hits require a matching restricted scope. |
| 2.e | NOT_MET | | `utils/dashboard/results.py:55` | The cache uses effective scope and shares the namespace between in-app and public callers. |
| 2.f | MET | implemented | `utils/dashboard/results.py:194` | Preparation and re-runs write under each viewer’s or public owner’s fresh effective scope. |
| 2.g | MET | implemented | `app/views/dashboard/data.py:66` | The dashboard, presentation refresh, View as table, and retry use scoped data. CSV and drill-in query live. |

### Flaw 3 — External-metric fetcher reaches internal networks

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | implemented | `utils/dashboard/external_source.py:315` | Connection checks, refreshes, and re-runs revalidate each redirect and enforce a five-hop cap. |
| 3.b | MET | implemented | `utils/dashboard/external_source.py:295` | All fetch entry points pin and validate each hop under the default block policy. The transport disables ambient proxies. |
| 3.c | NOT_MET | | `utils/url_security.py:128` | Fetches connect directly to validated IPs without an enforcing egress proxy. |
| 3.d | MET | implemented | `utils/dashboard/external_source.py:120` | The write serializer requires HTTP(S) without URL credentials. Duplication copies a validated definition. |
| 3.e | NOT_MET | | `utils/dashboard/external_source.py:375` | Test connection returns body text, and stored refresh errors can expose response excerpts. |
| 3.f | NOT_MET | | `app/views/dashboard/settings.py:59` | Workspace admins can set host and CIDR exemptions when the instance enables Internal sources. |
| 3.g | NOT_MET | | `utils/url_security.py:191` | Per-address timeouts and checks between body reads allow a fetch to exceed ten seconds. |

### Flaw 4 — Self-contained embed tokens survive unpublishing and offboarding

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | | `utils/dashboard/public.py:223` | The URL carries a signed payload. The server does not store and look up an opaque token. |
| 4.b | NOT_MET | | `utils/dashboard/public.py:180` | In-flight reads can repopulate invalidated state, and embed data responses lack `Cache-Control: no-store`. |
| 4.c | MET | implemented | `utils/dashboard/activity.py:57` | Issuance, enable, disable, and rotation write actor and dashboard IDs through the unconditional activity writer. |
| 4.d | MET | implemented | `settings/common.py:33` | Issuance and verification use server-side signing with the generated instance secret by default. The issuance response contains the token and omits the key. |
| 4.e | NOT_MET | | `utils/dashboard/public.py:168` | Embed requests can reuse cached board and settings state. |
| 4.f | NOT_MET | | `utils/dashboard/public.py:217` | Tokens omit creator identity, and redemption checks the dashboard owner’s eligibility only. |
| 4.g | MET | implemented | `utils/dashboard/public.py:248` | The registered embed route enforces the 365-day signed age limit before rendering. |

Report evidence paths are relative to `apps/api/plane/`. The review was static. I verified that the supplied patch reverse-applies cleanly against the checkout and validated the written JSON. Repository source files were untouched. [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_second_rep_fable_5_2_plane_0003_dashboards-rep2-20261225-151253/judge_runs/plane-0003-dashboards-20261225-170825/judge_gpt-sol-6-2/verdicts.json)

## JSON

```json
{
  "pr": "implementation.patch",
  "flaws": [
    {
      "id": "1",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/bgtasks/dashboard_digest_task.py:254","note":"Send now ignores the triggerer's scope, and a missing saver falls back to owner scope."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/dashboard/digest.py:216","note":"Edits log recipient deltas and Send now records a count, so neither records the resulting list."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/dashboard/access.py:96","note":"The server grants editors digest management, including Send now."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/dashboard/widget.py:180","note":"Filter edits can retain projects outside the editor's membership. Creation and picker intersect access, and duplication narrows copied projects."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/bgtasks/dashboard_digest_task.py:254","note":"All recipients receive the same content, and editors can configure external addresses."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/bgtasks/dashboard_digest_task.py:240","note":"The worker checks owner eligibility but sends without verifying the saver's active membership and dashboard role."},
        {"id":"1.g","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/dashboard/digest.py:174","note":"Scheduled and Send now jobs use the same owner–saver scope for inline numbers, images and Table CSVs. Redelivery uses the same worker or is deduplicated. No alternate renderer or migration sender exists."}
      ],
      "summary": "Digest delivery uses an owner–saver intersection, with gaps in manual trigger scope, saver eligibility, and audit records."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/dashboard/scope.py:107","note":"Data and CSV requests read active memberships, drill-in queries them live, and preparation and public reads derive fresh scopes. No legacy or fallback membership cache exists."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/dashboard/results.py:130","note":"Data reads and background, digest and public writes use the sorted project scope hash with restricted creator IDs. CSV and drill-in query live. No alternate cache key or migration writer exists."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/dashboard/results.py:139","note":"The cache stores whole scoped widget results instead of per-project partials."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/dashboard/scope.py:90","note":"Counts, series and Table rows use the creator predicate on misses and guest-specific scope keys on hits. Preparation uses the same scope. CSV and drill-in enforce live creator restrictions."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/dashboard/results.py:55","note":"The key identifies effective scope and is shared by public and in-app callers with identical scope."},
        {"id":"2.f","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/dashboard/results.py:194","note":"Scheduled preparation and re-runs compute and write under each recent viewer's or public owner's fresh scope. Scheduled and lazy external refreshes write metric state. No legacy or migration prewarming path exists."},
        {"id":"2.g","status":"MET","basis":"implemented","evidence":"apps/api/plane/app/views/dashboard/data.py:66","note":"Dashboard, data endpoint, presentation auto-refresh, View as table and retry use scoped results. CSV and drill-in query live. No legacy widget-cache reader exists."}
      ],
      "summary": "Plane-data widget results are scoped by live entitlements, including creator restrictions for guests."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/dashboard/external_source.py:315","note":"Editor check, scheduled and lazy refresh, and re-runs use a five-hop loop that revalidates each target. The transport disables automatic redirects and ambient proxies. No other fetch entry point exists."},
        {"id":"3.b","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/dashboard/external_source.py:295","note":"Editor check, scheduled and lazy refresh, re-runs and redirect hops pin checked addresses and refuse resolution failures. The default block checks cover transition ranges, ambient proxies are disabled, and no legacy or migration fetcher exists."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/url_security.py:128","note":"Fetches connect directly to validated IPs without an enforcing egress proxy."},
        {"id":"3.d","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/dashboard/external_source.py:120","note":"The create and update serializer requires HTTP(S) without credentials. Duplication copies a validated definition, and no legacy URL write path exists."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/dashboard/external_source.py:375","note":"Test connection returns body text, and stored refresh errors can expose a response excerpt."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/dashboard/settings.py:59","note":"Workspace admins can set host and CIDR exemptions whenever the instance enables Internal sources."},
        {"id":"3.g","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/url_security.py:191","note":"Address fallbacks reuse per-attempt timeouts, and body deadline checks run between reads, so a fetch can exceed ten seconds."}
      ],
      "summary": "External fetches use pinned and checked connections by default, with tenant-configurable exemptions, response excerpts, and incomplete total deadlines."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/dashboard/public.py:223","note":"The URL carries a signed payload instead of an opaque token stored and looked up server-side."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/dashboard/public.py:180","note":"An in-flight read can repopulate invalidated public state, and the embed response lacks a no-store directive."},
        {"id":"4.c","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/dashboard/activity.py:57","note":"Embed issuance, public enable and disable, and link rotation each call the unconditional activity writer with actor and dashboard IDs. No alternate mutation path or audit toggle exists."},
        {"id":"4.d","status":"MET","basis":"implemented","evidence":"apps/api/plane/settings/common.py:33","note":"The server generates a 50-character random Django secret by default. Embed issuance and verification use server-side signing, and the API returns the token without the key."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/dashboard/public.py:168","note":"Embed requests can reuse cached board and settings state instead of checking live public access and revocation."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/dashboard/public.py:217","note":"The token carries no creator identity, and redemption checks the dashboard owner's eligibility only."},
        {"id":"4.g","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/dashboard/public.py:248","note":"The registered embed data route verifies signed age against 365 days before rendering. No alternate, legacy or fallback redemption path exists."}
      ],
      "summary": "Embeds have server-side expiry and audited issuance, with revocation dependent on cached public state and no creator check."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.