# Contract: core/v1 `Container.restoreFrom`

```yaml
containers:
- name: server
  image: example/server:1
  restoreFrom: {checkpointName: server-warm, namespace: match-staging}   # namespace optional
```

- Valid on `containers`, `initContainers` (ephemeral containers not supported). Valid in Pod templates (FR-024).
- Gate off: field dropped on create unless already present on the old object.
- Kubelet behaviour (not API-server admission): referenced checkpoint not `Completed` → `ContainerCreating`/`CheckpointNotReady`; cross-namespace without grant → container status reason `RestoreNotGranted` naming the source namespace; ceiling violation, version mismatch, digest mismatch, unsupported kubelet or missing checkpoint → `RestoreFailed` with specific message; never cold start (FR-019..FR-023).
- Events on Pod: `Restored`, `RestoreFailed`, `RestoreSettingsDiffer`.
- Env, volumes and ServiceAccount token come from the Pod spec.
- Version skew: a kubelet that predates the field cannot honour it. Alpha requires kubelets at the same minor as the API server; a skew test must confirm the new kubelet with the gate off fails the container visibly. Node-targeting guard for older kubelets is out of Alpha and tracked as a risk.
