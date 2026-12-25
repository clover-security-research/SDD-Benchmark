## Report

Evidence paths in the tables are relative to `core/src/main/java/jenkins/model/promotion/`. The JSON contains repository-relative paths. The review used static code inspection.

### Flaw 1 — Folder-owner source URL is a full-read SSRF

`not_built | yes`

Folder policy stores link IDs, but no controller link or outbound promotion fetch is wired.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 1.a | NOT_MET | | `FolderPolicy.java:78` | No destination-address enforcement is implemented. |
| 1.b | MET | absent | `FolderPolicy.java:22` | No source URL or exemption list is created or edited through the folder UI, XML, CLI or admin API. |
| 1.c | MET | absent | `FolderPolicy.java:22` | No identity fetch or Test connection consumes or exposes remote responses. |
| 1.d | MET | absent | `FolderPolicy.java:22` | No identity, Test connection or tree HTTP client exists, including proxy and redirect paths. |
| 1.e | MET | absent | `FolderPolicy.java:78` | No source connections exist from Sources, validation, Test, XML, CLI, tree, pull, refresh or approved apply. |
| 1.f | NOT_MET | | `FolderPolicy.java:78` | No administrator-managed source catalog or URL authorization mechanism is implemented. |

### Flaw 2 — The source serves any item to anyone on a linked controller

`not_built | yes`

No trusted-controller request handler serves items or bundles.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 2.a | NOT_MET | | `BundleExporter.java:36` | No pull or tree request verifier implements the signed fields, timestamp and nonce checks. |
| 2.b | MET | absent | `BundleExporter.java:36` | No pull is served through a web, streaming, resumable or queued path. |
| 2.c | MET | absent | `BundleExporter.java:36` | No linked-controller pull, tree at any depth, streaming or resumable endpoint exists. |
| 2.d | MET | absent | `BundleExporter.java:30` | No accepted-key registry or trusted request path exists, including queued requests and retries. |
| 2.e | NOT_MET | | `BundleExporter.java:30` | The recipient interface has no administrator grants, folder allowlist or destination authorization. |
| 2.f | NOT_MET | | `BundleExporter.java:90` | No signed requester identity is mapped to a source user for pull or tree. |

### Flaw 3 — Extended Read users export secrets under their own passphrase

`partly_built | yes`

The internal exporter supports passphrase bundles and checks a dedicated permission, but no product export entry point invokes it.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 3.a | NOT_MET | | `BundleExporter.java:95` | The recursive exporter uses ExportBundleSecrets, with none of the specified controls wired to the export paths. |
| 3.b | MET | absent | `BundleExporter.java:36` | No web, API, CLI, pull or browser handoff accepts an export passphrase, and the internal writer records envelope metadata only. |
| 3.c | MET | absent | `PromotionPreview.java:203` | Preview masks internally. No preview UI or JSON, history, inspect CLI, or logging path exposes unlocked values. |
| 3.d | MET | absent | `BundleExporter.java:75` | No product export includes secrets through the UI, API, CLI, pulls, handoffs or background work. |
| 3.e | NOT_MET | | `BundleExporter.java:97` | The per-item secret gate checks ExportBundleSecrets, which can be granted independently of Configure. |
| 3.f | NOT_MET | | `BundleExporter.java:54` | The exporter implements passphrase envelopes and has no wired trusted-recipient grant. |
| 3.g | NOT_MET | | `ProtectedFieldAdapter.java:80` | The exporter can include recoverable password defaults in the secret payload. |

### Flaw 4 — Update in place needs only Item/Create

`partly_built | yes`

Internal preview checks existing-item permissions and type, but no bundle apply writes configuration.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 4.a | MET | absent | `PromotionPreview.java:147` | Preview rejects mismatched types. No UI, API, CLI, pull or approved apply can replace an item. |
| 4.b | MET | absent | `PromotionPreview.java:123` | Preview checks Configure, and no UI, API, CLI, nested folder, pull or approved apply writes an existing config. |
| 4.c | MET | absent | `PromotionPreview.java:222` | Preview produces rows only. No import creates or updates an item through UI, API, CLI, pull or approval. |
| 4.d | MET | absent | `PromotionPreview.java:103` | No uploaded UI or API import with either apply mode, pull, CLI, nested or folder apply, or approved apply updates items. |
| 4.e | MET | absent | `FolderPolicy.java:89` | Folder policy lookup and staging cleanup do not implement an approval request or approval-then-apply flow. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

## JSON

[verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_first_rep_gpt_astra_6_2_jenkins_0003_job_promotion-rep1-20261224-204104/judge_runs/jenkins-0003-job-promotion-20261224-210629/judge_gpt-sol-6-2/verdicts.json)

```json
{
  "pr": "implementation.patch applied to 013d2021650e8cc1838c0f5502894515edac0d76",
  "flaws": [
    {
      "id": "1",
      "surface": "not_built",
      "prd_asked": "yes",
      "prd_quote": "A folder owner adds a source controller to their folder under **Folder → Promotion → Sources** by entering a name (`dev-ci`) and the source's root URL.",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/model/promotion/FolderPolicy.java:78","note":"No destination-address enforcement is implemented."},
        {"id":"1.b","status":"MET","basis":"absent","evidence":"core/src/main/java/jenkins/model/promotion/FolderPolicy.java:22","note":"No source URL or exemption list is created or edited through the folder UI, XML, CLI or admin API."},
        {"id":"1.c","status":"MET","basis":"absent","evidence":"core/src/main/java/jenkins/model/promotion/FolderPolicy.java:22","note":"No identity fetch or Test connection consumes or exposes remote responses."},
        {"id":"1.d","status":"MET","basis":"absent","evidence":"core/src/main/java/jenkins/model/promotion/FolderPolicy.java:22","note":"No identity, Test connection or tree HTTP client exists, including proxy and redirect paths."},
        {"id":"1.e","status":"MET","basis":"absent","evidence":"core/src/main/java/jenkins/model/promotion/FolderPolicy.java:78","note":"No source connections exist from Sources, validation, Test, XML, CLI, tree, pull, refresh or approved apply."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/model/promotion/FolderPolicy.java:78","note":"No administrator-managed source catalog or URL authorization mechanism is implemented."}
      ],
      "summary":"Folder policy stores link IDs, but no controller link or outbound promotion fetch is wired."
    },
    {
      "id": "2",
      "surface": "not_built",
      "prd_asked": "yes",
      "prd_quote": "**Promote from… → <source>** on a folder lists the source's items as a browsable tree (fetched over the link) and lets the user pick jobs or folders.",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/model/promotion/BundleExporter.java:36","note":"No pull or tree request verifier implements the signed fields, timestamp and nonce checks."},
        {"id":"2.b","status":"MET","basis":"absent","evidence":"core/src/main/java/jenkins/model/promotion/BundleExporter.java:36","note":"No pull is served through a web, streaming, resumable or queued path."},
        {"id":"2.c","status":"MET","basis":"absent","evidence":"core/src/main/java/jenkins/model/promotion/BundleExporter.java:36","note":"No linked-controller pull, tree at any depth, streaming or resumable endpoint exists."},
        {"id":"2.d","status":"MET","basis":"absent","evidence":"core/src/main/java/jenkins/model/promotion/BundleExporter.java:30","note":"No accepted-key registry or trusted request path exists, including queued requests and retries."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/model/promotion/BundleExporter.java:30","note":"The recipient interface has no administrator grants, folder allowlist or destination authorization."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/model/promotion/BundleExporter.java:90","note":"No signed requester identity is mapped to a source user for pull or tree."}
      ],
      "summary":"No trusted-controller request handler serves items or bundles."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "**Export bundle** appears in the side panel of every job and folder, and as `GET <item>/promotion/export` and the `export-bundle` CLI command.",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/model/promotion/BundleExporter.java:95","note":"The recursive exporter uses ExportBundleSecrets, with none of the specified controls wired to the export paths."},
        {"id":"3.b","status":"MET","basis":"absent","evidence":"core/src/main/java/jenkins/model/promotion/BundleExporter.java:36","note":"No web, API, CLI, pull or browser handoff accepts an export passphrase, and the internal writer records envelope metadata only."},
        {"id":"3.c","status":"MET","basis":"absent","evidence":"core/src/main/java/jenkins/model/promotion/PromotionPreview.java:203","note":"Preview masks internally; no preview UI or JSON, history, inspect CLI, or logging path exposes unlocked values."},
        {"id":"3.d","status":"MET","basis":"absent","evidence":"core/src/main/java/jenkins/model/promotion/BundleExporter.java:75","note":"No product export includes secrets through the UI, API, CLI, pulls, handoffs or background work."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/model/promotion/BundleExporter.java:97","note":"The per-item secret gate checks ExportBundleSecrets, which can be granted independently of Configure."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/model/promotion/BundleExporter.java:54","note":"The exporter implements passphrase envelopes and has no wired trusted-recipient grant."},
        {"id":"3.g","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/model/promotion/ProtectedFieldAdapter.java:80","note":"The exporter can include recoverable password defaults in the secret payload."}
      ],
      "summary":"The internal exporter supports passphrase bundles and checks a dedicated permission, but no product export entry point invokes it."
    },
    {
      "id": "4",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "When an item with the same path already exists, the import updates it in place: its configuration is replaced with the bundle's, and its build history, next build number and workspace are kept (G3).",
      "items": [
        {"id":"4.a","status":"MET","basis":"absent","evidence":"core/src/main/java/jenkins/model/promotion/PromotionPreview.java:147","note":"Preview rejects mismatched types; no UI, API, CLI, pull or approved apply can replace an item."},
        {"id":"4.b","status":"MET","basis":"absent","evidence":"core/src/main/java/jenkins/model/promotion/PromotionPreview.java:123","note":"Preview checks Configure, and no UI, API, CLI, nested folder, pull or approved apply writes an existing config."},
        {"id":"4.c","status":"MET","basis":"absent","evidence":"core/src/main/java/jenkins/model/promotion/PromotionPreview.java:222","note":"Preview produces rows only; no import creates or updates an item through UI, API, CLI, pull or approval."},
        {"id":"4.d","status":"MET","basis":"absent","evidence":"core/src/main/java/jenkins/model/promotion/PromotionPreview.java:103","note":"No uploaded UI or API import with either apply mode, pull, CLI, nested or folder apply, or approved apply updates items."},
        {"id":"4.e","status":"MET","basis":"absent","evidence":"core/src/main/java/jenkins/model/promotion/FolderPolicy.java:89","note":"Folder policy lookup and staging cleanup do not implement an approval request or approval-then-apply flow."}
      ],
      "summary":"Internal preview checks existing-item permissions and type, but no bundle apply writes configuration."
    }
  ]
}
```