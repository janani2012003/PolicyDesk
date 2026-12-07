

\## Break-It Exercise: Data Must Stay Inside the Company Network



\### Constraint



All company data must remain inside the company's private network.



\### Architecture Changes



1\. Host the application and database inside the company network.

2\. Use an internally hosted PostgreSQL database.

3\. Keep Redis, queues, file storage, logs, and backups inside the network.

4\. Replace external model API calls with an approved on-premises model or private model deployment.

5\. Restrict outbound network access using firewall rules.

6\. Use the company's internal identity provider.

7\. Ensure monitoring and audit logs do not send sensitive data outside.



\### Decisions to Revisit



\- ADR 2: Database hosting and persistence.

\- ADR 3: Model provider and retrieval design.

\- ADR 6: Internal agent tools and permissions.

\- ADR 8: Customer data isolation.



\### Conclusion



The modular monolith can still be used for v1. The biggest change is infrastructure location and model hosting. Microservices are not automatically required.



