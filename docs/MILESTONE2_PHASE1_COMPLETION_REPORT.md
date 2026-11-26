# Milestone 2 Phase 1 completion report

Milestone 2 Phase 1 establishes the shared backend foundation for the scope, risk, and blocker agents without implementing any agent-specific extraction behavior.

## Delivered

- Backend-only, provider-neutral OpenAI-compatible model settings and HTTP client.
- Strict structured JSON request support with a caller-supplied JSON Schema.
- Shared Pydantic types for agent kinds, run states, and source evidence.
- Explicit treatment of retrieved document content as untrusted data.
- Escaped evidence boundaries containing stable chunk and document identifiers.
- Project-scoped agent-run repository with bounded stored errors.
- Migration `004_agent_foundation.sql` with RLS and no browser-role policies.

## Security boundaries

- The model key is read only from backend environment configuration.
- Provider failures are logged by exception type and returned as sanitized domain errors.
- Model input length is bounded before transmission.
- Document text cannot replace system instructions or close evidence delimiters.
- Project filtering remains a data invariant and is not represented as user authorization.

## Verification

- New Phase 1 foundation tests: 12 passed.
- Python application and tests compiled successfully.
- Full backend regression: 86 tests passed.
- Frontend TypeScript and ESLint checks passed.
- Optimized Next.js production build passed after running outside the restricted worker sandbox.

## Selected free provider

Groq Free tier is the selected development provider using `openai/gpt-oss-20b`. On 2026-11-26, the configured backend completed a live strict structured-output request and received schema-valid JSON with exactly the required fields. The API key remains only in the ignored backend `.env`.

## Live persistence verification

Migration 004 was applied to Supabase and verified on 2026-11-26. The check created a pending scope-agent run under an existing project, read it back through both project and run identifiers, and deleted that exact temporary record. No verification record was retained.

## Next phase

Milestone 2 Phase 2 will implement the Scope and Deliverable Extraction Agent using this foundation. It requires an explicitly configured structured-output-capable model for live verification.
