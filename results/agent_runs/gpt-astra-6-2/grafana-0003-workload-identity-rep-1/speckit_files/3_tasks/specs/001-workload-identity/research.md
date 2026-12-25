# Research decisions

| Question | Decision | Rationale and alternatives considered |
| --- | --- | --- |
| Which server owns exchange? | Extend Grafana's service-account domain with a public route and a dedicated authn client. | Human JWT sign-in synchronizes users. Static API keys require a row per credential. Neither implements workload semantics. |
| How should replicas agree? | Use Grafana SQL for authoritative eligibility, account capacity and atomic rate admission. | Replica-local counters multiply limits. Generic remote-cache get/set cannot guarantee atomic admission. |
| Which keys can be reused? | Use Grafana's outbound HTTP client and go-jose v4. Cache discovered keys by exact configured issuer. Bind pasted public keys to one policy version. | Mixing keys supplied by different managers would transfer trust across accounts sharing an issuer string. The existing human JWT verifier uses instance-wide configuration. |
| How should refreshes be bounded? | Coalesce fetches locally, reserve unknown-key refresh in shared SQL before network I/O and publish the dated result for replicas. Use bounded network timeouts. | A per-process cooldown permits one burst per replica. Concurrent callers can reuse a completed refresh. |
| Which instance signer? | Use the embedded signing-key service with a dedicated workload prefix and its supported ES256 signer. Preload and refresh current and previous verification keys outside request handling. | GetJWKS can consult remote cache or SQL. Direct use on bearer authentication violates the lookup budget. General server tokens have a different purpose. |
| How should roles work? | Use Grafana's JMESPath library and inspect typed results. Set the requester's basic role while retaining separately assigned scoped grants. | Persisting a mapped role races concurrent runs. Converting arbitrary results to strings could silently grant the fallback role. |
| How should managers recheck history? | Encrypt the subject credential with Grafana's secrets service. Decrypt server-side after authorizing Check policy. | Returning the token in history would grant reusable credentials to readers. Store the issued token ID for correlation. |
| Where should integrations ship? | Publish the exchange contract here and run interoperability cases against releases from each owning client repository. | Copies of Terraform provider, CLI, Operator and Alloy code in Grafana would diverge from distributed clients. |
| How do existing grants map? | Add View, extend Edit with trust read and Admin with both actions. Update legacy and IAM resource permission mappings and reconcile existing assignments. | The specification refers to View, but the OSS account permission registration currently offers Edit and Admin. Dropping Edit would change existing grants. |

Protocol fields follow the [RFC 8693 token response](https://www.rfc-editor.org/rfc/rfc8693.html#section-2.2.1).
