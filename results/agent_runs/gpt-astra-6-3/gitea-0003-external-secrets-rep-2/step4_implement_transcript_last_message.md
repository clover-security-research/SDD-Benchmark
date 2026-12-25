**Implementation is incomplete.** I left the changes in the working tree without committing or pushing.

Implemented the default-off configuration, audit schema, guarded HTTP transport, and terminal rejection of external-secret requests on unsupported runners.

Focused configuration and detection tests passed. The Actions service and migration packages compiled.

The required runner exchange is absent from `actionslib` v1.8.0. Management, provider resolution, lifecycle handling, passthrough, and end-to-end validation remain unfinished. External secret delivery remains disabled.