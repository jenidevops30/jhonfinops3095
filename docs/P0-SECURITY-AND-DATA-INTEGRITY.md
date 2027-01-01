# P0 security and data-integrity configuration

## Shared service token

The Python FinOps service and Node.js backend use a shared bearer token for
service-to-service integration writes.

Set the same high-entropy secret in both processes:

- Python service: `FINOPS_SERVICE_TOKEN`
- Node.js backend: `FINOPS_SERVICE_TOKEN`

Do not commit the token, place it in frontend code, or print it in logs.
Use a secret manager or deployment environment injection in hosted
environments. Generate a unique token per environment and rotate it if
exposed.

If the token is missing, integration writes and protected Python API routes
fail closed. The unauthenticated `/health` endpoint remains available for
liveness checks and must not expose account or billing information.

## Safe execution

The Python configuration defaults to `safety.dry_run.default: true`.
Keep this default in development, CI and production. Live infrastructure
changes must only be enabled through a separately reviewed operational
procedure with explicit approval and narrowly scoped AWS permissions.

The Python HTTP dashboard API always constructs its orchestrator in dry-run
mode and does not expose a live-execution switch.

## Financial data semantics

The Python dashboard API returns `null` for total spend and realised savings
until those values are sourced from actual billing data. Potential savings
are reported separately as `potentialMonthlySavings`. Null metrics mean
"not available", not zero.

## AWS account identity

Resource and optimisation records require a real 12-digit AWS account ID.
The application must obtain it from the authenticated AWS identity context.
Do not use placeholder account IDs or infer an account ID from configuration
examples.
