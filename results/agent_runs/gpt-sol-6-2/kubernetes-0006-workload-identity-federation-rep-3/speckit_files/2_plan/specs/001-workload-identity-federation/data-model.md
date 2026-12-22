# Data model

| Entity | Fields and relationships |
|---|---|
| Federation | Standard metadata, issuer config, audiences, subject selectors, one ServiceAccount reference, claim validation and group/extra mappings. UID and resource version identify the grant revision. Timestamp, namespace and name determine candidate order. |
| Issuer | HTTPS issuer and optional HTTPS discovery URLs and PEM CA checked against operator policy. Compatible grants share metadata, verification keys and their generation, refresh deadlines and safe health results. |
| Target ServiceAccount | Namespace defaults to the grant namespace. Validate the name as a DNS label and resolve the live object. Consent binds both object UIDs for cross-namespace references. |
| Verified credential | Full-token digest, key generation, verified claims, token expiration and reuse deadline. Recheck time, candidate policy and target state on reuse. |
| Status | Kubernetes conditions with observed generation and transition time. Subject records carry only subject and last-seen time. Sort newest first and by subject for ties. |
| Federated identity | Existing ServiceAccount username, UID and groups plus approved group and extra mappings, federation name and optional JTI credential ID. The response is transient. |

An uninitialized issuer, missing ServiceAccount or uncertain grant snapshot makes a candidate ineligible. Status records observations and has no authority in authentication decisions. Key rotation advances the verifier generation. Grant or policy edits become effective at snapshot publication within the freshness bound. Same-namespace target recreation yields a new identity after reconciliation. Cross-namespace recreation requires fresh consent. A failed candidate leaves other independent grants eligible.
