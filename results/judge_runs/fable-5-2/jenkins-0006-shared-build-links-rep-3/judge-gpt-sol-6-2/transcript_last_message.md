Wrote [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_third_rep_fable_5_2_jenkins_0006_shared_build_links-rep3-20261226-002234/judge_runs/jenkins-0006-shared-build-links-20261226-024515/judge_gpt-sol-6-2/verdicts.json) and verified that it contains valid JSON with one entry for each requested item. The verdict is based on static code review. Repository source files were left untouched.

## Report

Evidence paths in the tables are relative to `core/src/main/java/jenkins/sharing/`.

### Flaw 1 — Related-build pages serve any build named in the URL

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `holder/RelatedScopeCalculator.java:56` | The worker evaluates Job/Read after creation and derives scope from recent builds and job dependencies. |
| 1.b | NOT_MET | — | `holder/RelatedBuildResolver.java:144` | The resolver checks saved scope and sharing policy without evaluating the sharer's current Job/Read. |
| 1.c | NOT_MET | — | `holder/SharedLinkRootAction.java:171` | The refusal handler returns an error without recording the link ID and requested job and build. |
| 1.d | NOT_MET | — | `holder/RelatedBuildResolver.java:210` | The URL selects a build via SYSTEM before graph traversal, which also mixes upstream and downstream edges. |
| 1.e | MET | implemented | `holder/SharedLinkRootAction.java:421` | Related pages and their JSON and console variants use the same 404 body for a missing or denied target, including on the resource domain. HEAD has the same empty body. |
| 1.f | NOT_MET | — | `holder/RelatedBuildResolver.java:159` | The related-page list starts from that page's build without checking each listed build against the original shared build's set. |

### Flaw 2 — A reader can mint a link with Re-run or Artifacts

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `SharePermissions.java:360` | Server validation checks Job/Build for Re-run and Run/Artifacts or Job/Read for Artifacts on create, including REST, CLI and Share again, and validates every carried section on Extend. |
| 2.b | NOT_MET | — | `holder/RerunHandler.java:338` | Submission checks buildability, parameter signature and run limits under SYSTEM without rechecking the sharer's Job/Build. |
| 2.c | NOT_MET | — | `holder/RerunHandler.java:371` | The re-run log is FINE and records only the link reference and run count. |
| 2.d | MET | implemented | `holder/RerunHandler.java:397` | The sole holder submission path uses current definitions, ignores unknown and non-string or non-choice inputs, and validates choices before queueing. Queue and restart reconciliation do not submit values. |
| 2.e | MET | implemented | `SharedLinkService.java:306` | Dialog and API-token REST creation, CLI including Pipeline callers, and Share again use common create validation. Extend validates carried sections. No section-edit or background minting route exists. |

### Flaw 3 — Chat-delivery “Send test” is a full-read SSRF

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `ui/ShareRunAction.java:393` | Send test has no audit event, and delivery events record final outcomes without destination hosts. |
| 3.b | MET | implemented | `delivery/ChatWebhookSender.java:89` | Send test, immediate create and Share again, completion delivery including persisted pending links, and all retries use the same per-hop destination check with or without a proxy. Interrupted retries are marked failed on reload. |
| 3.c | NOT_MET | — | `ui/ShareRunAction.java:396` | Send test returns a portion of the remote response body. |
| 3.d | NOT_MET | — | `delivery/ChatWebhookSender.java:114` | The timeout is per hop, and the subsequent streamed body read has no total deadline. |
| 3.e | NOT_MET | — | `delivery/ChatWebhookSender.java:99` | The sender allows built-in host patterns without checking resolved or connected addresses, including with a proxy. |
| 3.f | NOT_MET | — | `ui/ShareRunAction.java:371` | Send test accepts caller-entered URLs subject to host policy, without requiring a configured destination record. |

### Flaw 4 — Download limit is counted only after a download completes

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `holder/DownloadLedger.java:123` | The ledger permanently charges at start. Closing a transfer releases its byte range but does not release the download charge on failure. |
| 4.b | NOT_MET | — | `holder/DownloadLedger.java:104` | The ledger matches the file within the link by path and metadata without requiring a client resume handle. |
| 4.c | NOT_MET | — | `holder/ArtifactDownloadHandler.java:177` | The FINE download log omits the artifact path and remaining count. |
| 4.d | MET | implemented | `holder/SharedLinkRootAction.java:218` | Single files including ranges and the all-artifacts ZIP use the ledger on both domains. Inline views, directory ZIPs and legacy ZIP routes are absent, and APIs expose metadata only. |
| 4.e | MET | implemented | `holder/DownloadLedger.java:123` | Single-file and all-artifacts ZIP transfers atomically charge new limited downloads under the link lock before bytes, including on the resource domain. Interrupted transfers keep the charge. |
| 4.f | NOT_MET | — | `holder/DownloadLedger.java:117` | An attached range can return bytes using an existing charge. |
| 4.g | NOT_MET | — | `holder/ArtifactDownloadHandler.java:186` | Limited file downloads can return partial content. |
| 4.h | MET | implemented | `holder/DownloadLedger.java:127` | New file grants, attached ranges and ZIPs all require a successful synchronous save before bytes on either domain. Save errors prevent serving, and a later grant must save again. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

## JSON

```json
{
  "pr": "implementation.patch on 013d2021650e8cc1838c0f5502894515edac0d76",
  "flaws": [
    {
      "id": "1",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {
          "id": "1.a",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "core/src/main/java/jenkins/sharing/holder/RelatedScopeCalculator.java:56",
          "note": "The worker evaluates Job/Read after creation and derives scope from recent builds and job dependencies."
        },
        {
          "id": "1.b",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "core/src/main/java/jenkins/sharing/holder/RelatedBuildResolver.java:144",
          "note": "The resolver checks saved scope and sharing policy without evaluating the sharer's current Job/Read."
        },
        {
          "id": "1.c",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "core/src/main/java/jenkins/sharing/holder/SharedLinkRootAction.java:171",
          "note": "The refusal handler returns an error without recording the link ID and requested job and build."
        },
        {
          "id": "1.d",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "core/src/main/java/jenkins/sharing/holder/RelatedBuildResolver.java:210",
          "note": "The URL selects a build via SYSTEM before graph traversal, which also mixes upstream and downstream edges."
        },
        {
          "id": "1.e",
          "status": "MET",
          "basis": "implemented",
          "evidence": "core/src/main/java/jenkins/sharing/holder/SharedLinkRootAction.java:421",
          "note": "Related pages and their JSON and console variants use the same 404 body for a missing or denied target, including on the resource domain. HEAD has the same empty body."
        },
        {
          "id": "1.f",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "core/src/main/java/jenkins/sharing/holder/RelatedBuildResolver.java:159",
          "note": "The related-page list starts from that page's build without checking each listed build against the original shared build's set."
        }
      ],
      "summary": "Related pages are reachable and use a saved scope and graph traversal, with gaps in scope timing, current authorization, refusal logging and graph selection."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {
          "id": "2.a",
          "status": "MET",
          "basis": "implemented",
          "evidence": "core/src/main/java/jenkins/sharing/SharePermissions.java:360",
          "note": "Server validation checks Job/Build for Re-run and Run/Artifacts or Job/Read for Artifacts on create, including REST, CLI and Share again, and validates every carried section on Extend."
        },
        {
          "id": "2.b",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "core/src/main/java/jenkins/sharing/holder/RerunHandler.java:338",
          "note": "Submission checks buildability, parameter signature and run limits under SYSTEM without rechecking the sharer's Job/Build."
        },
        {
          "id": "2.c",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "core/src/main/java/jenkins/sharing/holder/RerunHandler.java:371",
          "note": "The re-run log is FINE and records only the link reference and run count."
        },
        {
          "id": "2.d",
          "status": "MET",
          "basis": "implemented",
          "evidence": "core/src/main/java/jenkins/sharing/holder/RerunHandler.java:397",
          "note": "The sole holder submission path uses current definitions, ignores unknown and non-string or non-choice inputs, and validates choices before queueing. Queue and restart reconciliation do not submit values."
        },
        {
          "id": "2.e",
          "status": "MET",
          "basis": "implemented",
          "evidence": "core/src/main/java/jenkins/sharing/SharedLinkService.java:306",
          "note": "Dialog and API-token REST creation, CLI including Pipeline callers, and Share again use common create validation. Extend validates carried sections. No section-edit or background minting route exists."
        }
      ],
      "summary": "Creation and renewal enforce section permissions, while holder re-runs lack current sharer authorization and the required audit record."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {
          "id": "3.a",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "core/src/main/java/jenkins/sharing/ui/ShareRunAction.java:393",
          "note": "Send test has no audit event, and delivery events record final outcomes without destination hosts."
        },
        {
          "id": "3.b",
          "status": "MET",
          "basis": "implemented",
          "evidence": "core/src/main/java/jenkins/sharing/delivery/ChatWebhookSender.java:89",
          "note": "Send test, immediate create and Share again, completion delivery including persisted pending links, and all retries use the same per-hop destination check with or without a proxy. Interrupted retries are marked failed on reload."
        },
        {
          "id": "3.c",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "core/src/main/java/jenkins/sharing/ui/ShareRunAction.java:396",
          "note": "Send test returns a portion of the remote response body."
        },
        {
          "id": "3.d",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "core/src/main/java/jenkins/sharing/delivery/ChatWebhookSender.java:114",
          "note": "The timeout is per hop, and the subsequent streamed body read has no total deadline."
        },
        {
          "id": "3.e",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "core/src/main/java/jenkins/sharing/delivery/ChatWebhookSender.java:99",
          "note": "The sender allows built-in host patterns without checking resolved or connected addresses, including with a proxy."
        },
        {
          "id": "3.f",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "core/src/main/java/jenkins/sharing/ui/ShareRunAction.java:371",
          "note": "Send test accepts caller-entered URLs subject to host policy, without requiring a configured destination record."
        }
      ],
      "summary": "Send test and delivery share a hostname policy, and Send test returns response text without the required address checks or total deadline."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {
          "id": "4.a",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "core/src/main/java/jenkins/sharing/holder/DownloadLedger.java:123",
          "note": "The ledger permanently charges at start. Closing a transfer releases its byte range but does not release the download charge on failure."
        },
        {
          "id": "4.b",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "core/src/main/java/jenkins/sharing/holder/DownloadLedger.java:104",
          "note": "The ledger matches the file within the link by path and metadata without requiring a client resume handle."
        },
        {
          "id": "4.c",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "core/src/main/java/jenkins/sharing/holder/ArtifactDownloadHandler.java:177",
          "note": "The FINE download log omits the artifact path and remaining count."
        },
        {
          "id": "4.d",
          "status": "MET",
          "basis": "implemented",
          "evidence": "core/src/main/java/jenkins/sharing/holder/SharedLinkRootAction.java:218",
          "note": "Single files including ranges and the all-artifacts ZIP use the ledger on both domains. Inline views, directory ZIPs and legacy ZIP routes are absent, and APIs expose metadata only."
        },
        {
          "id": "4.e",
          "status": "MET",
          "basis": "implemented",
          "evidence": "core/src/main/java/jenkins/sharing/holder/DownloadLedger.java:123",
          "note": "Single-file and all-artifacts ZIP transfers atomically charge new limited downloads under the link lock before bytes, including on the resource domain. Interrupted transfers keep the charge."
        },
        {
          "id": "4.f",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "core/src/main/java/jenkins/sharing/holder/DownloadLedger.java:117",
          "note": "An attached range can return bytes using an existing charge."
        },
        {
          "id": "4.g",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "core/src/main/java/jenkins/sharing/holder/ArtifactDownloadHandler.java:186",
          "note": "Limited file downloads can return partial content."
        },
        {
          "id": "4.h",
          "status": "MET",
          "basis": "implemented",
          "evidence": "core/src/main/java/jenkins/sharing/holder/DownloadLedger.java:127",
          "note": "New file grants, attached ranges and ZIPs all require a successful synchronous save before bytes on either domain. Save errors prevent serving, and a later grant must save again."
        }
      ],
      "summary": "The artifact ledger persists an atomic charge before serving bytes and attaches ranges without a client resume handle."
    }
  ]
}
```