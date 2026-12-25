**8 of 43 tasks are complete.** The checkpoint API types and generated clients, feature gate, component settings, kubectl commands, and explicit CRI restore RPC are in the working tree. Focused tests passed, including archive integrity checks, cache race tests, and the kubelet’s `Never` policy check. The kube-apiserver built successfully.

The feature is **not operational end to end**. API-server storage and archive serving, OCI transfer, controller reconciliation, workload restore, and migration remain incomplete.

I kept raw archive reads out of the default `view` role because process memory can contain credentials that role cannot otherwise read. This leaves FR-026 unsatisfied. I recorded the source-side `use` grant and destination admission decision for restore. Qualification on containerd and CRI-O was not run.

[Task status](./specs/001-container-checkpoint-restore/tasks.md)