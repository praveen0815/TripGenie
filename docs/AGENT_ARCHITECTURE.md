# TripGenie Multi-Agent Architecture

## 1. Design Goals

The agent layer converts a trip request into a grounded, editable plan through deterministic state transitions. It must be explainable, bounded by tools, observable, and safe for user review.

## 2. Workflow State

The workflow state is a Pydantic model containing:

- Trip request and normalized preferences.
- Selected destinations and date assumptions.
- RAG passages and citations.
- Provider results and provenance.
- Draft itinerary.
- Constraint violations.
- Verification findings.
- Current review status.
- Correlation and workflow identifiers.
- Secret-free trace metadata.

## 3. Agent Roles

### Trip Intake Agent

- Normalizes input and asks for missing required fields.
- Converts ambiguous preferences into explicit assumptions.
- Never invents a destination or date.

### Destination Research Agent

- Retrieves relevant curated RAG passages.
- Calls maps and travel information tools.
- Reports source, provider, and freshness metadata.
- Separates live data, static data, and user assumptions.

### Itinerary Planning Agent

- Produces a day-by-day draft.
- Uses constraints and provider-normalized data.
- Marks uncertain or unavailable items.
- Returns structured itinerary JSON rather than only free text.

### Constraint Agent

- Checks budget, dates, opening-time assumptions, travel times, and user preferences.
- Performs deterministic checks where possible.
- Marks conflicts as violations instead of silently changing the request.

### Verification Agent

- Cross-checks agent claims against tool outputs.
- Rejects unsupported claims or outdated live-data assumptions.
- Requires provenance for user-visible factual statements.
- Can trigger a focused repair pass.

### Safety and Review Agent

- Prevents unauthorized bookings or payments.
- Ensures mock data is labeled.
- Converts tool errors into recoverable user-facing states.
- Requires approval before any side-effecting tool.

## 4. LangGraph Flow

```mermaid
flowchart TD
    Start[Normalize Request] --> Research[Destination Research]
    Research --> Plan[Build Itinerary]
    Plan --> Constraints[Check Constraints]
    Constraints -->|Violations| Repair[Repair or Clarify]
    Repair --> Constraints
    Constraints -->|Valid| Verify[Verify Provenance]
    Verify -->|Needs changes| Plan
    Verify -->|Approved| Review[Human Review]
    Review -->|Approved| Save[Save Itinerary Version]
    Review -->|Revisions| Plan
```

## 5. Routing and Termination

- A maximum node budget prevents runaway execution.
- A maximum tool-call budget limits provider cost.
- Repeated states trigger deterministic termination.
- Workflow runs can be paused for Human-in-the-Loop review.
- User cancellation sets a terminal `cancelled` state.
- Provider failure is represented as degraded coverage, not invented results.

## 6. Tool Contracts

All tools use Pydantic input and output models:

- `search_places(location, query, session_context)`
- `get_route(origin, destination, travel_mode)`
- `get_weather(location, date_range)`
- `search_knowledge(query, collection, filters)`
- `search_flights(...)` if credentials exist
- `search_lodging(...)` if credentials exist
- `search_activities(...)` if credentials exist

Booking and payment tools are not defined until explicit approval and provider requirements are available.

## 7. Prompt and Model Strategy

- Prompts are versioned in source control.
- System prompts define output schemas and source limitations.
- Structured output is validated on every node.
- LLM provider configuration is injected through an interface.
- Provider errors do not alter itinerary state silently.
- Prompt templates must not include secrets or raw credentials.

## 8. Provider Abstraction

```text
LLMPort
  GeminiAdapter
  OpenAICompatibleAdapter
```

Future provider selection is configuration-driven. The default development configuration should use a mock adapter or require explicit opt-in to a real provider.

## 9. Failure Behavior

| Failure | Behavior |
|---|---|
| LLM unavailable | Workflow fails safely or serves a partial saved plan |
| RAG unavailable | Continue only with explicit ungrounded-state warning |
| Provider unavailable | Mark affected plan elements unavailable |
| Invalid structured output | Retry once, then fail to verification |
| Timeout | Stop tool call; preserve partial state |
| Cancellation | Persist terminal state and no late writes |

## 10. Observability

Record:

- Workflow and step IDs.
- Prompt template version.
- Model name and provider.
- Tool name and normalized status.
- Latency and token usage.
- Correlation ID.
- Failure code.

Do not log API keys, full credentials, raw refresh tokens, or unnecessary personal data.

## 11. Human-in-the-Loop Policy

The workflow may stop for clarification or approval before:

- Using an external live-data provider that incurs cost.
- Executing a consequential side-effecting action.
- Discarding a large number of user edits.
- Replacing an itinerary after a new provider result.

For Phase 1, Human-in-the-Loop review is limited to itinerary confirmation and regeneration choices.
