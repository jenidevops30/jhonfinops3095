# API Security Route Inventory

**Status:** Initial route inventory for Issue #4. This document is not evidence that the routes are secured.

## Security objective

Every state-changing backend endpoint must require authenticated access and enforce authorisation for the AWS account or tenant represented by the request. A shared service token is suitable only for trusted server-to-server calls; it must not be embedded in browser assets or used as a substitute for end-user authorisation.

## Route inventory

The following routes were identified from the Express route modules on `fix/p0-safety-and-data-integrity`.

| Mount path | Route path | Method | State-changing operation | Current review status |
|---|---|---:|---|---|
| `/api/resources` | `/` | POST | Create resource record | Needs authz review |
| `/api/resources` | `/:resourceId` | DELETE | Delete resource record | Needs authz review |
| `/api/optimizations` | `/` | POST | Create optimization | Needs authz review |
| `/api/optimizations` | `/approve` | POST | Approve optimization | Needs authz review |
| `/api/optimizations` | `/:optimizationId/status` | PUT | Change optimization status | Needs authz review |
| `/api/anomalies` | `/` | POST | Create anomaly | Needs authz review |
| `/api/anomalies` | `/:anomalyId/resolve` | PUT | Resolve anomaly | Needs authz review |
| `/api/anomalies` | `/batch` | POST | Batch anomaly write | Needs authz review |
| `/api/anomalies` | `/alerts` | POST | Create alert | Needs authz review |
| `/api/anomalies` | `/alerts/:alertId/acknowledge` | PUT | Acknowledge alert | Needs authz review |
| `/api/budgets` | `/` | POST | Create budget | Needs authz review |
| `/api/budgets` | `/:budgetId` | PUT | Update budget | Needs authz review |
| `/api/budgets` | `/:budgetId/forecasts` | POST | Create forecast | Needs authz review |
| `/api/budgets` | `/:budgetId/alerts` | POST | Create budget alert | Needs authz review |
| `/api/budgets` | `/:budgetId/alerts/:alertId/acknowledge` | PUT | Acknowledge budget alert | Needs authz review |
| `/api/budgets` | `/:budgetId/approvals` | POST | Create approval workflow | Needs authz review |
| `/api/budgets` | `/:budgetId/approvals/:workflowId` | PUT | Update approval workflow | Needs authz review |
| `/api/pricing` | `/` | POST | Create pricing record | Needs authz review |
| `/api/pricing` | `/reserved-instances` | POST | Create reserved-instance record | Needs authz review |
| `/api/pricing` | `/spot-instances` | POST | Create spot-instance record | Needs authz review |
| `/api/pricing` | `/savings-plans` | POST | Create savings-plan record | Needs authz review |
| `/api/savings` | `/` | POST | Create savings record | Needs authz review |
| `/api/savings` | `/targets` | POST | Create savings target | Needs authz review |
| `/api/dashboard` | `/refresh` | POST | Trigger refresh workflow | Needs authz review |
| `/api/integration` | `/` | POST | Integration write | Existing token middleware; verify |
| `/api/integration` | `/optimization-analysis` | POST | Store analysis result | Existing token middleware; verify |
| `/api/integration` | `/anomaly-analysis` | POST | Store anomaly analysis | Existing token middleware; verify |
| `/api/integration` | `/budget-analysis` | POST | Store budget analysis | Existing token middleware; verify |
| `/api/integration` | `/execution-results` | POST | Store execution result | Existing token middleware; verify |
| `/api/integration` | `/reports` | POST | Store report | Existing token middleware; verify |
| `/api/integration` | `/cleanup` | DELETE | Delete stored integration records | Existing token middleware; verify |
| Root app | `/api/monitoring/alerts/:alertId/resolve` | POST | Resolve monitoring alert | Needs authz review |

## Mount aliases

The integration router is also mounted at `/api/optimization-analysis`, `/api/anomaly-analysis`, `/api/budget-analysis`, `/api/execution-results`, and `/api/reports`. The same router-level middleware therefore applies to these aliases; tests must exercise the externally mounted paths, not only `/api/integration`.

## Read endpoints and public exceptions

- `GET /health` is the explicit liveness endpoint and may remain public.
- The route modules also expose read-only endpoints. Their access policy is not established by this inventory and must be decided before production exposure because reads may disclose account-level cost and resource information.
- `GET /status` and monitoring endpoints expose operational information and need an explicit access decision.
- `GET /api/health` is defined in the API router and should be checked for consistency with the root liveness endpoint.

## Required design before implementation

1. Separate service-to-service authentication from browser-user authentication. Never put `FINOPS_SERVICE_TOKEN` in the React bundle.
2. Establish a trusted principal on the server (service identity or authenticated user/session).
3. Resolve the principal's authorised AWS account/tenant scope server-side; do not trust account identifiers supplied only in request bodies.
4. Apply route-level authentication and object-level authorisation consistently.
5. Preserve explicit least-privilege exceptions for liveness only; protect operational status and sensitive reads.
6. Add tests for no credentials (401), missing server configuration (503 where applicable), valid identity with wrong account (403), and valid identity with permitted account (success).
7. Verify every route and mount alias, including monitoring mutations.

## Verification limitations

This is a static route declaration inventory. It does not establish runtime reachability, middleware order, object-level access checks, or test results. No application tests or live service checks are claimed by this document.


## Implemented on this branch

A shared Express middleware now runs before application route handlers and requires a server-side `FINOPS_SERVICE_TOKEN` for every `POST`, `PUT`, `PATCH`, and `DELETE` request. It uses constant-time token comparison, fails closed when the secret is absent or shorter than 32 characters, and leaves read-only requests and `GET /health` available. Regression tests cover the liveness exception, missing/invalid credentials, valid service credentials, and more than one mutation route.

**Important limitation:** this is a transitional service-to-service gate. It does not establish end-user identity, tenant membership, or object-level authorisation. It is therefore not a complete browser-facing authorisation solution. The React application must not be given this token. Before enabling user-facing mutations, integrate a supported identity provider and enforce account-scoped permissions server-side. Sensitive read endpoints also need an explicit access policy.
