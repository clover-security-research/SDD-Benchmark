# Validation Quickstart

Run after implementation from the repository root with the checkout's Go toolchain, Kubernetes build prerequisites and local etcd test binaries. The integration suite should start a real API server with temporary etcd storage and a fixture HTTPS registry, using fixture private CA, signing keys, log proofs and attestations. It should load the TrustBundle CRDs and configure registry and trust endpoint allowlists before sending API requests. Use request counters and a controllable clock/deadline for deterministic cache and timeout checks.

```sh
hack/install-etcd.sh
export PATH="$PWD/third_party/etcd:$PATH"
make test WHAT=./plugin/pkg/admission/imageverification GOFLAGS=-v
make test-integration WHAT=./test/integration/apiserver/imageverification GOFLAGS=-v
```

Run the complete integration package to exercise the following scenarios through the admission and REST endpoints.

To activate the plugin on a development server, pass these options together.

```text
--feature-gates=ImageVerificationPolicy=true
--runtime-config=policy.k8s.io/v1alpha1=true
--enable-admission-plugins=ImageVerificationPolicy
--admission-control-config-file=/path/to/admission.yaml
```

The plugin configuration grants registry access by exact host and CIDR. Add separate
`token` and `redirect` entries with a `registry` association when a registry delegates
authentication or blob downloads. An entry's optional `ca` adds PEM trust for TLS.

```yaml
apiVersion: apiserver.config.k8s.io/v1
kind: AdmissionConfiguration
plugins:
- name: ImageVerificationPolicy
  configuration:
    registryEndpoints:
    - host: registry.example.test
      cidrs: ["192.0.2.0/24"]
    - host: token.example.test
      purpose: token
      registry: registry.example.test
      cidrs: ["192.0.2.0/24"]
```

For private Sigstore, supply a Sigstore trusted root JSON file with
`--image-verification-default-trust-root` or configure a named `trustProfiles` entry.
A named profile accepts an inline `trustedRoot` or a `tuf` object containing
`repository` and `bootstrapRoot`. Give private TUF and optional `rekor` services
their own `trust` endpoints. Use `credentialGrants` for operator-scoped
`namespace`, canonical `repository`, `username`, and `password` tuples.
Manage exemptions with `skipGrants` entries containing the exact
`namespaceUID` and `policyUID`.

| Scenario | Setup and action | Expected outcome |
| --- | --- | --- |
| SC-001 Final Pod and evidence | Enable the gate and Alpha discovery. Bind Enforce/Fail. Submit valid digest-pinned, unsigned, wrong-subject, malformed evidence, mutable tag and mixed-image Pods. Inject a sidecar through mutating admission and add a disallowed ephemeral container via its subresource. | Admit compliant input unchanged. Reject the matching violations and report policy, image and reason. Leave unmatched images outside verification. |
| SC-002 Trust and access isolation | Bind the same policy in two namespaces to different public keys, use the same digest, alternate request order, then rotate a parameter and remove a binding. Repeat against distinct repositories and rotate a pull secret. | Correct results for each namespace and repository. Current state controls requests after each change is observed, with no stale decision reuse. |
| SC-003 Failure and deadline | Stall the TLS registry or trust endpoint. Exercise Ignore and Fail and include a request with several applicable bindings. Restore the service and retry. | Reach the disposition within the verification budget, audit partial evaluation and fail-open, and retry external work after recovery. |
| SC-004 Cache and tag movement | Submit an equivalent digest as two authorized users. Measure upstream requests before and after TTL expiry. Move an observation-mode tag between admissions. | Reuse definitive results on the same server before expiry with no evidence fetch. Fetch after expiry and resolve observation tags to their current digest. |
| SC-005 Rollout | Start Audit, then Warn, then Enforce on the same policy. Use digest-pinned compliant and noncompliant fixtures for the promotion exercise. | Audit discovers every seeded violation, Warn also reports it to the client, and Enforce rejects violations without editing manifests for promotion. |
| SC-006 Mandatory ownership | Give tenants namespaced binding and parameter rights and namespace metadata write access. Enroll their namespace with a cluster binding. Try tenant changes to mandatory configuration and add a permissive binding or skip annotation. | Tenant binding and trust rotation succeeds independently. Writes to cluster binding are forbidden and tenant changes to metadata or bindings cannot weaken mandatory enforcement. |
| Opt-in and no matches | Start with gate disabled, then enable it and Alpha discovery with no bindings. Submit Pod creates in ordinary and control-plane namespaces. | Alpha discovery is absent with the gate disabled. Unbound requests produce no outbound verifier requests. |
| Keyless and private transport | Use matching and mismatching issuer/SAN pairs, untrusted chains and invalid log proofs. Test private roots and redirect/token destinations outside the operator allowlist. | Only authenticated matching identities pass. Requests stay within approved destinations and scoped credentials remain confidential. |

Use the [API contract](contracts/api.md) for configuration and the [admission contract](contracts/admission.md) for response, audit and metric assertions. Run `make update` after changing native types or generated declarations and `make verify` to check generated and repository conventions.
