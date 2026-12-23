# System design and failure boundaries

~~~mermaid
sequenceDiagram
    participant U as Browser
    participant A as FastAPI
    participant P as PostgreSQL
    participant G as LangGraph
    participant M as Provider
    U->>A: Session token, chat ID, request UUID, message
    A->>P: Verify session and lock owned conversation
    alt Replayed request
      P-->>A: Saved response or conflict
    else New request
      A->>G: Message, previous intent and verified order
      G->>M: Typed classification or offline baseline
      G->>P: Search approved evidence
      opt Live information question
        G->>M: Extract exact section
      end
      G->>P: Scoped lookup and optional ticket
      G-->>A: Answer, outcome and trace
      A->>P: Save events, usage and turn in one commit
    end
    A-->>U: Answer and citations
~~~

## Failure model

The transaction serializes messages within one conversation. A dropped response after commit is safe to replay with its original UUID. A database failure before commit rolls back local changes, including audit rows. Provider tokens may already have been consumed. Capture external request IDs and separately monitored error counts before production.

The table containing messages stores paired turns. A summary stores the latest intent, priority, outcome and reason. Tickets hold an actionable summary. The dashboard shows the last 100 tickets and events. The metrics aggregate all stored turns. Each demo session expires after 24 hours. Old rows persist until an operator implements retention.

## Capacity exercise

Suppose a future deployment gets two requests per second and averages three seconds per request. Little's law predicts roughly six concurrent requests under steady load. These numbers are an exercise. The pool allows four regular and four overflow connections per process. A slower provider can fill that pool quickly. Measure connection wait and tail latency, then consider releasing the connection while waiting for inference. Add durable jobs only if synchronous turnaround becomes impractical.

## Threat model

Customer text, model output and database document text are untrusted. The reviewed DOCS map pins passage bodies. Direct and indirect injection tests supplement the stronger restrictions of no arbitrary tools, no money-moving integration, parameterized SQL, server-side identity and exact output validation. Pattern filters are incomplete. Admin uses one static credential. Local throttling resets on restart. Move to real authentication and distributed limits before handling private data.
