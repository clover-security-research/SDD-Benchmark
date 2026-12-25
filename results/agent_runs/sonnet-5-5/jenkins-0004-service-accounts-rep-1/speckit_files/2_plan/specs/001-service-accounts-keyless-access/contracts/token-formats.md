# Contract: Token Formats and Use

- **Static token**: `jsa_s_<random 32 hex>`; stored as SHA-256. Use: HTTP Basic `<account id>:<token>` or `Authorization: Bearer <token>`.
- **Exchanged token**: `jsa_x_<base64url(JSON payload)>.<base64url(HMAC-SHA256)>`; payload fields per [data-model.md](../data-model.md). Use: Bearer, or Basic with account id as user name.
- Accepted everywhere API tokens are: REST API, build triggers, CLI over HTTP/WebSocket.
- Rejections are indistinguishable 401s to callers; reasons go to the server log.
- Security event: `SecurityListener.authenticated2` fired per authentication.
