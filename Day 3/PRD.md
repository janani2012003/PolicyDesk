# Product requirements: PolicyDesk 1.0

## Scope
In: cited answers from policy documents, access control by organisation and department, helpdesk assistant with approval, ticket routing, feedback, privacy rights, monitoring.

Out for version 1: single sign-on, file upload of PDF or Word, voice, chat history, mobile app, answers about individual salary or leave balance.

## Main user story
As an employee, I want to ask questions about company policies and receive a clear, brief answer with the relevant document reference, so I can find the information I need without contacting HR.

Acceptance: Given a signed-in employee, when the answer is in a document they may read, then the reply shows the answer, the document title and the section. When it is not, the reply says so and offers a ticket.

## Functional requirements
| ID | The system must | Priority | Proof |
| --- | --- | --- | --- |
| FR-01 | Allow users to sign in, show a single error message for each failed sign-in, and end sessions after 30 minutes | Must | Test |
| FR-02 | Restrict employees to general documents and documents from their own department, while allowing administrators to access all organisational documents | Must | Test |
| FR-03 | Answer a question with citations to document and section | Must | Test |
| FR-04 | Say "not found" without calling the model when no document is relevant | Must | Test |
| FR-05 | Draft a ticket and create it only after the user confirms, once only | Must | Test |
| FR-06 | Route each ticket to a queue; send unclear ones to a person | Should | Test |
| FR-07 | Let an administrator add or update documents; saving unchanged text does nothing | Must | Test |
| FR-08 | Let a user rate their own answers | Should | Test |
| FR-09 | Show employees their own tickets and support staff the organisation's tickets | Must | Test |
| FR-10 | Keep a tamper-evident audit log that administrators can read | Must | Test |
| FR-11 | Offer read-only MCP tools that keep the user's access rights | Could | Test |
| FR-12 | Let a user download their data | Must | Test |
| FR-13 | Let a user erase the text of their questions and tickets | Must | Test |
| FR-14 | Process queued documents in the background and show their status | Should | Test |
| FR-15 | Show administrators answers, latency, tokens, cost and health | Should | Test |


## Non-functional requirements
Targets are design assumptions: 10,000 users, 20% active daily, 5 questions each.

### Performance and scale
| ID | Target | Proof |
| --- | --- | --- |
| NFR-PERF-01 | 95% of replies within 3 seconds at 2 questions per second | Load test |
| NFR-PERF-02 | Serve a repeated question from cache; expire after 5 minutes or any document change | Test |
| NFR-PERF-03 | Capacity estimate kept with the code: 10,000 questions a day, bursts of 2 per second | Test |
| NFR-PERF-04 | Search under 100 ms up to 1,000 chunks; change the search design before 5,000 | Benchmark |
| NFR-SCAL-01 | A written, staged plan for ten times the load | Review |

### Availability and reliability
| ID | Target | Proof |
| --- | --- | --- |
| NFR-AVL-01 | 99.5% monthly availability (about 3.6 hours down in 30 days) | Monitor |
| NFR-REL-01 | A failed operation leaves no partial data | Test |
| NFR-REL-02 | Model calls time out at 20 seconds and retry once, only for temporary errors | Test |
| NFR-REL-03 | After 3 failures, stop calling the model for 30 seconds | Test |
| NFR-REL-04 | Without the model, show the closest passages | Test |
| NFR-REL-05 | Jobs run once, retry with growing delay, stop after 3 tries, survive a crash | Test |
| NFR-REL-06 | Recovery point 1 hour, recovery time 4 hours; backups proven by restoring | Test |

### Security and privacy
| ID | Target | Proof |
| --- | --- | --- |
| NFR-SEC-01 | Production does not start with a missing or weak secret | Test |
| NFR-SEC-02 | No data, search result or cached answer crosses organisations or access groups | Test |
| NFR-SEC-03 | Passwords stored only as salted scrypt hashes | Test |
| NFR-SEC-04 | Lock an account after 5 failures; rate limit sign-in and requests | Test |
| NFR-SEC-05 | Check sign-in and role on the server for every private request | Test |
| NFR-SEC-06 | Validate all input and limit its size | Test |
| NFR-SEC-07 | Protect against cross-site requests and send security headers | Test |
| NFR-SEC-08 | Errors show no internal details | Test |
| NFR-SEC-09 | Verify a model file before loading it | Test |
| NFR-SEC-10 | No secrets in the repository | Test |
| NFR-PRV-01 | Mask emails, phone numbers and ID numbers before storage and model calls | Test |
| NFR-PRV-02 | Erase question text after 90 days | Test |

### AI quality and safety
| ID | Target | Proof |
| --- | --- | --- |
| NFR-AI-01 | Correct document in the top 3 for at least 90% of retrieval cases | Test |
| NFR-AI-02 | Never show an answer without a valid citation, or with links or HTML | Test |
| NFR-AI-03 | Block known injection phrases and exclude documents that contain them | Test |
| NFR-AI-04 | Ticket model macro F1 at least 0.75 on new wording, with a model card | Test |
| NFR-AI-05 | Agent uses only allowed tools and checked arguments; approvals are per user and expire | Test |
| NFR-AI-06 | Agent stops after 4 steps, a token cap or a repeated call | Test |
| NFR-AI-07 | Release only if 50 golden cases pass the gate with zero access leaks | Test |

### Cost, operations, accessibility, maintainability, deployment
| ID | Target | Proof |
| --- | --- | --- |
| NFR-COST-01 | Monthly token budget per organisation; above it, no model calls | Test |
| NFR-COST-02 | Cost per user and price model kept with the code | Test |
| NFR-OBS-01 | Record model, prompt version, tokens, cost and latency for every answer | Test |
| NFR-OBS-02 | Health, readiness and protected metrics endpoints | Test |
| NFR-OBS-03 | Logs carry a request id and never the question or password | Test |
| NFR-ACC-01 | Labelled fields, contrast 4.5 to 1 or better, visible focus, real page title and icon | Test |
| NFR-MNT-01 | Change the model provider by configuration only | Test |
| NFR-MNT-02 | Bad configuration fails at start; database migrations are repeatable | Test |
| NFR-MNT-03 | Code passes lint, format and type checks | Pipeline |
| NFR-DEP-01 | One container image, non-root user, health check, settings from environment | Review |
| NFR-DEP-02 | Release only after checks pass; return to the previous version within 15 minutes | Drill |

## Pricing (a proposal to test, not market research)
Method: cost per user, then price for a 70% gross margin, then check that customers value it more than it costs. Run `python -m scripts.pricing` with your own numbers.

| Plan | For | Limits | Price idea per user per month |
| --- | --- | --- | --- |
| Pilot | Up to 50 users | Small token budget, community support | Free for one month |
| Business | 500 users or more | Token budget, backups, email support | Cost per user divided by 0.30 |
| Enterprise | 5,000 users or more | Single sign-on, own region, service level | Quoted from usage and support needs |

Small customers carry the same fixed cost over fewer users, so recompute the price for each plan.

## Open questions
- Which identity provider will the first customer use?
- In which region must data stay?
- How long must audit records be kept?