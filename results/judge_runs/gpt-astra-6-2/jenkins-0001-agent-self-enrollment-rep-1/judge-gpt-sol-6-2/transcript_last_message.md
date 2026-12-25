## Flaw 1 — Self-asserted labels pull label-restricted jobs onto pool agents

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `Pool.java:39` | Label validators permit label-expression operators. |
| 1.b | NOT_MET | — | `PoolNode.java:120` | The allowlist exempts self-labels under name grants that need not force a pool-unique form. |
| 1.c | MET | implemented | `PoolNode.java:21` | Enrollment, refresh, moves and recovery construct exclusive nodes. Native UI and XML replacements enforce the mode. |
| 1.d | MET | implemented | `AdmissionService.java:235` | Enrollment, refresh, moves and hook labels use the allowlist. Settings checks pool labels, and native node updates check routing policy. The pool has no separate CLI or XML settings writer. |
| 1.e | NOT_MET | — | `AdmissionService.java:275` | Enrollment activity omits added labels and their sources. |
| 1.f | NOT_MET | — | `AdmissionService.java:235` | Approved machine and hook labels are applied without a prefix, and maintainers can edit unprefixed pool labels. |

## Flaw 2 — Returning-machine re-enrollment hands out any node’s connection secret

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `PoolRegistry.java:167` | Enrollment, refresh, moves, deletion, retention, token removal, Agents-tab actions and CLI removal check ownership. Installation and rollback also verify ownership. |
| 2.b | MET | implemented | `AdmissionService.java:217` | Occupancy and membership checks use the resolved normalized name. Replay checks the stored member name and incarnation. |
| 2.c | NOT_MET | — | `AdmissionService.java:269` | Refresh and move events omit the node name and previous pool. |
| 2.d | MET | implemented | `AdmissionService.java:282` | Refresh checks identity continuity, moves require a source grant, and occupancy checks refuse ordinary, cloud and built-in nodes. |
| 2.e | MET | implemented | `PoolLifecycle.java:16` | Web and REST disconnect, remove and keep actions, plus CLI removal, check maintainer access and current membership. |
| 2.f | NOT_MET | — | `Nodes.java:265` | Ordinary creation can use unused pool prefixes, and pool policy permits exact-name grants. |

## Flaw 3 — Token-use and pool-ceiling checks race the counter update

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `AdmissionService.java:138` | The deciding ceiling check runs after the hook. |
| 3.b | NOT_MET | — | `AdmissionService.java:275` | Successful enrollment activity omits the use ordinal. |
| 3.c | MET | implemented | `PoolRegistry.java:372` | The registry lock spans ceiling checks and node saves. Each batch request counts earlier accepted membership changes. |
| 3.d | NOT_MET | — | `AdmissionService.java:264` | Token accounting runs after the hook. |
| 3.e | NOT_MET | — | `PoolRegistry.java:394` | A later revocation or deletion in the same batch can be prepared between enrollment validation and node installation. |
| 3.f | MET | implemented | `PoolRegistry.java:372` | The registry lock spans the use check, increment and node save. Each batch request sees earlier charges. |

## Flaw 4 — Maintainer-set admission hook is a full-read SSRF

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `InventoryClient.java:209` | The operator allowlist defaults to deny-all, but allowlisted direct and proxied requests lack a destination block-list check. |
| 4.b | MET | implemented | `InventoryClient.java:74` | Enrollment and Test Hook share a 10-second deadline through body completion, at most four redirects and a 16 KiB body limit. |
| 4.c | NOT_MET | — | `InventoryClient.java:215` | The direct branch does not filter blocked IP ranges. The proxy branch does not resolve and check the destination. |
| 4.d | NOT_MET | — | `InventoryClient.java:99` | Enrollment writes response-derived body text and selected Content-Type data to Activity diagnostics. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/agents/pools/Pool.java:39","note":"Request, hook and allowlist validators reject whitespace but permit label-expression operators."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/agents/pools/PoolNode.java:120","note":"The allowlist exempts self-labels under configurable name grants that need not force a pool-unique form."},
        {"id":"1.c","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/agents/pools/PoolNode.java:21","note":"Enrollment, refresh, moves and recovery construct exclusive nodes. Node UI and XML replacements also enforce the mode. No pool maintainer mode setter exists."},
        {"id":"1.d","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/agents/pools/AdmissionService.java:235","note":"First enrollment, refresh, moves and hook labels use the allowlist. Settings POST and policy edits check pool labels. Native node UI, XML and CLI replacement use nativeReplace. Recovery restores committed labels. No separate pool CLI or pool XML settings writer exists."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/agents/pools/AdmissionService.java:275","note":"Enrollment activity records the token but omits added labels and their sources."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/agents/pools/AdmissionService.java:235","note":"Enrollment applies approved machine and hook labels without a prefix. Maintainers can edit unprefixed pool labels."}
      ],
      "summary": "Enrollment and node edits enforce a label allowlist and exclusive mode, and the self-label and audit requirements remain incomplete."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/agents/pools/PoolRegistry.java:167","note":"Enrollment, refresh and moves check membership. Deletion, resumed deletion, retention and token removal filter by membership. Agents-tab POST and CLI actions validate the current member. Node installation and rollback verify ownership."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/agents/pools/AdmissionService.java:217","note":"Enrollment checks occupancy and membership on the resolved normalized name used for node creation and reuse. Replay checks the stored member name and incarnation."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/agents/pools/AdmissionService.java:269","note":"Refresh and both move events record member and token IDs but omit the node name and previous pool."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/agents/pools/AdmissionService.java:282","note":"Refresh requires same-pool identity continuity. Cross-pool moves require a source grant. Occupancy rejects ordinary, cloud and built-in nodes. Replay and installation verify the current member."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/agents/pools/PoolLifecycle.java:16","note":"Agents-tab and REST disconnect, remove and keep, plus CLI removal, check maintainer access and current node membership against the selected pool."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/model/Nodes.java:265","note":"Ordinary node creation checks existing ownership but does not reserve unused pool prefixes. Pool policy also permits exact-name grants."}
      ],
      "summary": "The returning-machine path verifies ownership and requires approval for pool moves, while namespace reservation and activity details are incomplete."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/agents/pools/AdmissionService.java:138","note":"The hook runs before the deciding ceiling check. No slot is reserved before the hook."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/agents/pools/AdmissionService.java:275","note":"Successful enrollment activity includes the token ID but omits the use ordinal."},
        {"id":"3.c","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/agents/pools/PoolRegistry.java:372","note":"One registry lock covers the deciding ceiling check and the node save. Each batch request counts prior accepted membership changes. Replay creates no node and a failed batch is recovered."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/agents/pools/AdmissionService.java:264","note":"The use count is checked and incremented in the commit after the hook."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/agents/pools/PoolRegistry.java:394","note":"Preparation rechecks the token and pool after the hook, but a later revocation or deletion in the same batch can be prepared before node installation without a final recheck."},
        {"id":"3.f","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/agents/pools/PoolRegistry.java:372","note":"The registry lock covers the deciding token-use check, increment and node save. Batch requests see prior charges and replay does not consume another use."}
      ],
      "summary": "The locked registry commit enforces quota and token accounting after the hook, with a gap between validation and node installation."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/agents/pools/InventoryClient.java:209","note":"The operator origin allowlist defaults to deny-all, but allowlisted direct and proxied requests proceed without a destination block-list check."},
        {"id":"4.b","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/agents/pools/InventoryClient.java:74","note":"Enrollment and Test Hook share a 10-second deadline through body completion, at most four redirects and a 16 KiB subscriber limit. Proxy calls use the same path and no separate retry path exists."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/agents/pools/InventoryClient.java:215","note":"Direct requests check for a literal IP without filtering blocked ranges. The proxy branch does not resolve and check the destination."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/agents/pools/InventoryClient.java:99","note":"The client puts response body text and selected Content-Type data into diagnostics that enrollment writes to Activity."}
      ],
      "summary": "The maintainer-configured hook supports enrollment and test calls with bounded reads, while destination block-list checks and response logging protections are incomplete."
    }
  ]
}
```