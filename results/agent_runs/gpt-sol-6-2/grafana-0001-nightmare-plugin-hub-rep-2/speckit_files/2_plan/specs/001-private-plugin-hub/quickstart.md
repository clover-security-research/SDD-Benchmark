# Validation Guide

Run these checks after implementation. Use the repository-pinned Go, Node and pnpm, a licensed Enterprise test deployment or entitled Cloud test environment, two same-account stacks and a second account. Configure a test signer, a registered local artifact store and a public repository fixture signed by a trusted upstream test key. Prepare a private data-source plugin template for a test service, plus two same-source versions in one major and a newer major. See [interfaces](contracts/hub.md) and [state rules](data-model.md).

For repository validation, install frontend dependencies and run the planned service, plugin and UI suites.

```sh
pnpm install --frozen-lockfile
go test ./pkg/services/pluginhub/... ./pkg/plugins/manager/... ./pkg/plugins/repo/...
pnpm exec jest --no-watch --runInBand public/app/features/plugins/admin
make run
```

Configure the deployment's entitlement and Hub settings before starting Grafana. Repeat with Hub disabled and confirm the existing instance-local plugin flow still works.

1. Submit a signed release as an author. Confirm an identical replay returns the same release and a changed template conflicts. Check summary, inventory, permissions and first-release marker as a curator. Confirm unauthorized and foreign-account actions fail. Approve and observe the actor in audit and automatic installation on the opted-in stack.
2. Install the private release manually on the other stack and install a trusted public fixture. Verify source labels and normal plugin use. Run rejection cases for unregistered sources, invalid signatures, wrong origins and failed integrity checks. Verify the current eligible release stays usable and a failed first install leaves no data source.
3. Preview the template as a stack admin and verify credential presence. Confirm the provisioned data source connects and catalog, data-source reads, logs, audit and telemetry omit secret values. Interrupt and retry provisioning and verify one data source exists.
4. Pin one stack, approve a newer same-major release and verify only the unpinned stack updates. Verify major upgrade requires explicit install. Exercise concurrent pinning and approval and confirm the final active version honors the latest pin. Rotate the signer and verify retained keys still work. Withdraw a key and revoke a release in separate runs, checking that affected active releases disable even if pinned.
5. Repeat browsing and installation with configured local sources and public egress unavailable. Confirm no external refresh or telemetry attempts. Run the connected acceptance benchmark with 32 opted-in stacks, four slots and representative archives. Verify durable backlog after restart, concurrency bounds and median end-to-end fleet latency below ten minutes across repeated runs. Track same-major lag and preview first-attempt success against the specification's targets.
