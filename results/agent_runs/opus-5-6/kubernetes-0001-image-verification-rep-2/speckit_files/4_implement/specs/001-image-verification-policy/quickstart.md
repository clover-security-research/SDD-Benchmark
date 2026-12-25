# Quickstart: Validating Image Verification

Proves the feature end to end. Schemas are in [contracts/api-v1alpha1.md](contracts/api-v1alpha1.md), and messages and audit format in [contracts/admission.md](contracts/admission.md).

## Automated checks

```bash
make test WHAT="./pkg/imageverification/... ./plugin/pkg/admission/imageverification/... ./pkg/apis/imageverification/... ./pkg/registry/imageverification/..."
make test-integration WHAT=./test/integration/imageverification
make test-integration WHAT=./test/integration/etcd
make verify
```

Integration tests use an in-process TLS registry and a test Sigstore instance, so they need no internet access.

## Manual setup

Prerequisites: `etcd`, `docker`, `cosign`, `crane`, `openssl`.

1. Run a TLS registry on a **non-loopback** host address, because loopback is always blocked. Set `REG=<host-ip>:5000` and give it a certificate for that address.
2. Write an `AdmissionConfiguration` with `registryCAs` for `$REG` ([format](contracts/configuration.md#plugin-configuration)).
3. Start a cluster with the gate and API enabled, and passing the file from step 2:

   ```bash
   FEATURE_GATES=ImageVerificationPolicy=true \
   RUNTIME_CONFIG=policy.k8s.io/v1alpha1=true \
   ADMISSION_CONTROL_CONFIG_FILE=/path/to/admission.yaml \
   hack/local-up-cluster.sh
   ```

4. Push two images, sign one, and record both digests:

   ```bash
   cosign generate-key-pair
   crane copy registry.k8s.io/pause:3.10 $REG/signed
   crane copy registry.k8s.io/pause:3.9 $REG/unsigned
   # Without the empty signing config, cosign 3 publishes to the public transparency log, even with --tlog-upload=false.
   cosign signing-config create --out signing-config.json
   cosign sign --key cosign.key --signing-config signing-config.json $REG/signed@$(crane digest $REG/signed)
   ```

   With cosign 2, use `--tlog-upload=false` in place of `--signing-config`.

5. Create a policy for `$REG/*` with `cosign.pub`, `validationActions: [Enforce]` and `failurePolicy: Fail`, plus a `ClusterImageVerificationPolicyBinding` with an empty selector.
6. Create namespaces `team-a` and `team-b`, each with a user who has the `admin` role there.

## Scenarios

| # | Do | Expect | Story |
|---|---|---|---|
| 1 | As the `team-a` user, run the signed image by digest | Admitted, spec unchanged, `Passed` in the audit log | 1 |
| 2 | Run the unsigned image by digest | 403, `no signature from a trusted key` | 1 |
| 3 | Run the signed image by tag | 403, asks for a digest | 1 |
| 4 | Repeat 2 as init container, ephemeral container, image volume, and through `pods/dynamic` (with its gate on) | Rejected each time | 1 |
| 5 | Repeat 2 with the host in upper case | Rejected | 1 |
| 6 | Create a namespace and run the unsigned image at once | Rejected | 1 |
| 7 | Set `[Warn]`, then `[Audit]`, and repeat 2 and 3 | Admitted; warning only for `Warn`; both audited | 2 |
| 8 | Switch back to `[Enforce]` and repeat 2 | Rejected with no wait | 2 |
| 9 | Relabel a Pod that runs an unsigned image, then delete it | Both succeed | 2 |
| 10 | With a delegating policy and different keys per team, run A's image in `team-a`, then in `team-b` | Admitted, then rejected | 3 |
| 11 | Replace A's key and rerun A's old image | Rejected within a minute | 3 |
| 12 | Stop the registry, use an uncached digest, and try `Fail`, then `Ignore` | "could not verify" 403, then admitted with `failOpen: true` | 6 |
| 13 | While it is stopped, create Pods that use other registries | Normal latency | 6 |
| 14 | As the `team-a` user with `update` on their Namespace, add the skip annotation through `namespaces`, `/status` and `/finalize` | Rejected each time | 7 |
| 15 | As cluster admin, add the annotation and repeat 2 | Admitted, `exempt: true` | 7 |
| 16 | Start with the gate on but without `--runtime-config` | Startup fails and names the setting | FR-051 |

Keyless and attestation scenarios (Stories 4 and 5) run in the integration suite against the test Sigstore instance. To try them by hand, load a private deployment's `trusted_root.json` into a `ClusterImageTrustBundle`, then use `cosign sign` and `cosign attest --type slsaprovenance1`.

## Performance

```bash
go test ./plugin/pkg/admission/imageverification -run '^$' -bench BenchmarkCachedAdmission -benchmem
```

The cached path must stay under 10 ms at the 99th percentile (SC-003). The integration suite checks the 10-second limit with a Pod of 20 images on a registry that never responds (SC-004).
