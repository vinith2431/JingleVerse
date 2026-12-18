# JingleVerse architecture

```mermaid
flowchart LR
  Browser -->|SRP sign-in| Cognito
  Browser -->|Access token| Gateway[API Gateway]
  Gateway -->|JWT claims| Lambda
  Lambda --> Service[RoomService]
  Service --> Engine[Game engine]
  Service -->|Conditional writes| DynamoDB
  Service --> Planner
  Planner -->|Optional| Bedrock
  Planner --> Catalog
  Lambda --> CloudWatch
```

This is the intended browser integration. The reviewed frontend still uses mock data.

API Gateway validates the JWT. Lambda checks the app client, access-token type and user identity. The server checks membership before reading a room and stores an invite hash. Keep raw invites out of logs and screenshots. Share them only with intended guests.

The engine projects an actor-specific view. The service checks the stored version on writes and retries conflicts. Only the winning party start triggers planning. Bedrock receives aggregated preferences and catalog choices. An invalid or late result falls back to the catalog. Clients must submit advance when allowed. Time alone does not write a new phase.

Local HTTP uses the same engine with in-memory storage, synthetic claims and the offline planner. The SAM Makefile excludes local handlers and tests.
