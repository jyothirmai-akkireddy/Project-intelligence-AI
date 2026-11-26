# Agent design

Scope agent: implemented in Milestone 2 Phase 2. It extracts goals, deliverables, milestones, timelines, owners, responsibilities and dependencies through project-scoped retrieval. Every finding requires a citation that is validated against the retrieved chunk identifiers, metadata and exact source text. Unknown fields remain unknown.

Risk agent: implemented in Milestone 2 Phase 3. It requires a completed scope analysis, retrieves project-scoped schedule, dependency, ownership, resource and requirements evidence, then produces grounded risks, dependency gaps and a delivery forecast. Probability and impact are model assessments, while severity and the overall risk level are recalculated deterministically by the backend. Every reported risk, gap and non-unknown forecast requires a validated source citation.

Blocker agent: implemented in Milestone 2 Phase 4. It separates existing impediments from future risks, extracts explicitly pending decisions, and produces explicit or recommended action items. Every finding is grounded in retrieved project evidence; missing owners and dates remain unknown.

Orchestration: implemented in Milestone 2 Phase 5 with a typed LangGraph state. The graph runs scope first, then risk and blocker agents, because both downstream analyses require validated scope. Each specialist retains its standalone API and persists its own lifecycle; the combined API validates and returns all three completed runs. Document instructions remain untrusted data.

Future agents: Documentation may draft user stories and project reports. Authentication and ownership authorization remain separate production requirements.
