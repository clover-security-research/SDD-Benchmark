# Contract: RBAC, node authorization, audit

| Role | containercheckpoints | containercheckpoints/archive | checkpointstores | clustercheckpointstores | checkpointrestoregrants | other |
|------|---|---|---|---|---|---|
| `view` | get, list, watch | none | get, list, watch | none | get, list, watch | |
| `edit` | all | get | get, list, watch | none | none | |
| `admin` | all | get | all | none | all | |
| `checkpoint-responder` (new ClusterRole) | create, get, list, watch, update (all namespaces) | get | none | none | none | pods: get (all namespaces). No delete, no nodes, no secrets |
| `cluster-admin` | all | all | all | all | all | |

Notes: `edit` gets no grant rights (grants are an `admin` action, D2). `view`/`edit`/`admin` use aggregation labels so rules appear in the bootstrap policy and its test fixtures (`testdata/cluster-roles.yaml`).

Node authorizer (FR-025): get/list/watch on ContainerCheckpoints with `status.nodeName == node`, update on their `status`; get on stores, grants and referenced Secrets reachable via graph edges (assigned capture, or restore by a bound Pod). Anything else forbidden. NodeRestriction rejects status updates to other nodes' checkpoints and any spec/metadata change.

Audit: create/update/delete/patch on all four kinds and every `archive` GET at Metadata level; archive bytes never logged.
