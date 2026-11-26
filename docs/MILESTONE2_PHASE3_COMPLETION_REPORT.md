# Milestone 2 Phase 3 completion report

Milestone 2 Phase 3 delivers evidence-grounded Risk Detection and Delivery Forecasting over the validated scope analysis and project-scoped RAG evidence.

## Delivered behavior

- Requires a completed, valid scope analysis and at least one indexed project document.
- Retrieves schedule, dependency, ownership, resource, requirements and delivery evidence through four project-scoped semantic queries.
- Produces risks with probability, impact, mitigation and affected deliverables; dependency gaps; unknowns; and a delivery forecast.
- Requires validated citations for every risk, dependency gap and non-unknown forecast.
- Rejects citations outside the retrieved evidence or with mismatched document metadata or fabricated quotes.
- Recalculates each severity and the overall risk level deterministically in the backend.
- Persists pending, running, completed and sanitized failed risk-agent runs.
- Retries one provider `json_validate_failed` structured-output response, then fails safely if the retry does not succeed.

## API

- `POST /api/v1/projects/{project_id}/analysis/risks` runs a new analysis.
- `GET /api/v1/projects/{project_id}/analysis/risks` returns the latest completed analysis.
- Missing projects or analyses return HTTP 404.
- Missing scope analysis returns HTTP 409; insufficient risk evidence returns HTTP 422.
- Invalid or ungrounded model output returns HTTP 502 without provider details.
- Database, embedding or model availability failures return HTTP 503.

## Verification

- Fifteen focused risk-agent tests passed, plus one focused structured-output retry test.
- Full backend regression: 114 tests passed.
- Python application and tests compiled successfully.
- Frontend TypeScript, ESLint and optimized production build passed.
- Live Groq and Supabase risk analysis passed on 2026-11-26 using temporary labelled evidence.
- Live output contained three risks, one dependency gap, a critical overall risk level, an at-risk forecast and validated citations.
- The temporary project and all cascaded database records were deleted and absence was verified.

Three earlier one-shot live attempts received Groq `json_validate_failed` responses. A schema-only request proved the strict schema valid. A narrow, tested one-time retry was added for this provider failure mode, after which the complete live workflow passed. The API continues to return a sanitized availability error if both attempts fail.

## Deferred scope

Blocker/action extraction, multi-agent orchestration and frontend analysis panels remain later Milestone 2 phases. Authentication and ownership authorization remain required before public deployment.

## Next phase

Milestone 2 Phase 4 will implement blocker and action-item extraction after explicit approval.
