# Phase 0 decisions

| Decision | Rationale and repository evidence | Alternative considered |
|---|---|---|
| Serve a native access.k8s.io/v1alpha1 group with generic registry storage | pkg/controlplane/instance.go can install gated storage alongside core APIs. Native strategies can stamp identity and isolate decisions. | CRDs alone cannot integrate ordinary pod connects. |
| Add an additive authorizer and enforce opening in Connect | pkg/registry/core/pod/rest/subresources.go checks create even on some GET upgrades. Authorization can run repeatedly and for reviews. | Charging during authorization counts probes. HTTP audit alone loses upgraded stream content. |
| Terminate both client protocols for grant streams and bridge decoded channels | Existing WebSocket translation, SPDY proxy and port-forward tunneling otherwise expose different framing. Use staging streaming primitives and client-go upstream. | Raw proxy byte copying loses stream identity and risks retaining forwarded data. |
| Serialize opens against one request using storage GuaranteedUpdate | Resource versions arbitrate across servers. A watch accelerates closure and consistent reads bound stale time. | Local counters split capacity. Informer-only admission is stale after restart. |
| Use opaque random credentials with durable digest lookup | Independent revocation checks and scope snapshots survive restarts without another signing infrastructure. | Ordinary impersonation or service account tokens delegate unrelated rights. |
| Use a controller-owned debug template with narrowly scoped admission integration | Pod Security runs on pod creation. A verified controller identity and exact template allow isolation per pod. | Namespace exemptions weaken every workload. |
| Keep evidence in bounded native objects and lifecycle work in controller-manager | Independent chunks avoid growing request writes. Existing workqueues support retries and leadership changes. | External storage is deferred. A synchronous hook would couple availability to notification delivery. |

Assume a configured trusted human group and stable UIDs. Treat missing identity evidence as ineligible. Use a Linux debug image pinned by operator digest. These deployment choices resolve the unspecified identity and image sources.
