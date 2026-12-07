

\# PolicyDesk – Architecture Options



\## 1. Simplest Architecture



\### Design

A React frontend communicates with a Starlette backend. The backend uses SQLite for data storage, one background worker for processing, and an external model API for AI answers.



\### Mermaid Diagram



```mermaid

flowchart TD

&#x20;   U\[Users] --> B\[React Browser]

&#x20;   B --> A\[Starlette API]

&#x20;   A --> D\[(SQLite)]

&#x20;   A --> W\[Background Worker]

&#x20;   W --> D

&#x20;   A --> M\[External Model API]

```



\### Cost Drivers

\- One application server.

\- SQLite database.

\- External model API usage.

\- Basic monitoring and hosting.



\### Main Failure Risks

\- Single server failure affects the application.

\- SQLite has limited concurrent write capacity.

\- External model API outage affects AI answers.

\- Worker failure can delay background tasks.



\### Security Boundaries

\- Browser to backend HTTPS connection.

\- Backend to external model provider.

\- Strict document-level access checks.

\- Untrusted document text must not override system instructions.



\### Required Team Skills

\- Python and Starlette.

\- React and JavaScript.

\- SQLite and SQL.

\- REST API development.

\- Basic security and deployment.



\---



\## 2. Balanced Architecture



\### Design

Multiple Starlette application instances run behind a load balancer. PostgreSQL with pgvector handles persistent data and vector search. Redis manages caching and rate limits. Background workers process queued tasks.



\### Mermaid Diagram



```mermaid

flowchart TD

&#x20;   U\[Users] --> LB\[Load Balancer]

&#x20;   LB --> A1\[Starlette Instance 1]

&#x20;   LB --> A2\[Starlette Instance 2]



&#x20;   A1 --> DB\[(PostgreSQL + pgvector)]

&#x20;   A2 --> DB



&#x20;   A1 --> R\[Redis]

&#x20;   A2 --> R



&#x20;   A1 --> Q\[Background Queue]

&#x20;   A2 --> Q



&#x20;   Q --> W\[Workers]

&#x20;   W --> DB



&#x20;   A1 --> M\[Model API]

&#x20;   A2 --> M

```



\### Cost Drivers

\- Multiple application instances.

\- Managed PostgreSQL database.

\- Redis hosting.

\- Queue and worker infrastructure.

\- External model API usage.

\- Load balancer and monitoring.



\### Main Failure Risks

\- PostgreSQL outage affects data access.

\- Redis outage affects caching and rate limiting.

\- Queue delays can slow background processing.

\- Model API outage affects AI responses.

\- Network problems between components.



\### Security Boundaries

\- HTTPS between users and load balancer.

\- Authentication and authorization at the backend.

\- Organisation and department access checks.

\- Customer isolation in database queries.

\- Secure service-to-service communication.

\- Mask personal data before model API calls.



\### Required Team Skills

\- Python and Starlette.

\- React and JavaScript.

\- PostgreSQL and pgvector.

\- Redis and background queues.

\- Docker and deployment.

\- Monitoring and security.

\- Cloud infrastructure basics.



\---



\## 3. Most Scalable Architecture



\### Design

PolicyDesk is divided into independent services for authentication, search, ticket management, AI agents and administration. An API gateway routes requests. Managed databases, vector storage, queues and object storage support high workloads.



\### Mermaid Diagram



```mermaid

flowchart TD

&#x20;   U\[Users] --> G\[API Gateway]



&#x20;   G --> AU\[Authentication Service]

&#x20;   G --> S\[Search Service]

&#x20;   G --> T\[Ticket Service]

&#x20;   G --> AG\[AI Agent Service]

&#x20;   G --> AD\[Admin Service]



&#x20;   S --> V\[(Vector Database)]

&#x20;   T --> DB\[(Managed Database)]



&#x20;   AG --> Q\[Message Queue]

&#x20;   Q --> W\[Background Workers]



&#x20;   W --> M\[Model Provider]



&#x20;   AD --> O\[Monitoring]

&#x20;   G --> O

```



\### Cost Drivers

\- Multiple independently deployed services.

\- API gateway and load balancing.

\- Managed relational and vector databases.

\- Message queues and object storage.

\- More monitoring and security infrastructure.

\- Larger engineering and operations team.



\### Main Failure Risks

\- Network failures between services.

\- Distributed transaction complexity.

\- Queue backlogs and message duplication.

\- More difficult debugging and monitoring.

\- Configuration and deployment errors.

\- Increased infrastructure cost.



\### Security Boundaries

\- API gateway authentication.

\- Service-to-service authorization.

\- Network segmentation.

\- Centralized identity management.

\- Encryption in transit and at rest.

\- Strict tenant isolation.

\- Auditing and monitoring across services.



\### Required Team Skills

\- Backend and frontend engineering.

\- Microservices architecture.

\- Distributed systems.

\- PostgreSQL and vector databases.

\- Message queues.

\- Kubernetes and cloud infrastructure.

\- DevOps, observability and security.



\---



\## 4. Architecture Comparison



| Factor | Simplest | Balanced | Most Scalable |

|---|---|---|---|

| Infrastructure cost | Low | Medium | High |

| Complexity | Low | Medium | High |

| Deployment | Simple | Moderate | Complex |

| Scaling | Limited | Good | High |

| Maintenance | Easy initially | Manageable | Requires larger team |

| Best for | Prototype / v1 | Growing product | Large enterprise |



\---



\## 5. Recommendation



The balanced architecture is the recommended future target for PolicyDesk.



However, the current modular monolith should remain for version 1.



This avoids unnecessary infrastructure cost and engineering complexity while the product is still developing.



The system can gradually move to PostgreSQL, Redis, multiple application instances and background queues when actual usage requires them.



Microservices should only be introduced when clear domain boundaries, independent scaling requirements or team ownership justify them.



\---



\## 6. Evidence That Would Change the Recommendation



The recommendation should be reconsidered when:



1\. Search latency regularly exceeds 100 ms.

2\. The system grows beyond 5,000 document chunks.

3\. A second application server is required.

4\. Model request concurrency reaches the application thread limit.

5\. Background jobs create significant delays.

6\. Different teams need to deploy and scale independent modules.

7\. Customers require stronger data isolation or dedicated infrastructure.



Architecture decisions should be based on measured performance, security requirements, workload and operational needs rather than assumptions.



