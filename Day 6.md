

\# Day 6 – SOLID Principles, Configuration and Ports



\## 1. Learning Objectives



\- Understand the SOLID principles.

\- Learn Ports and Adapters Architecture.

\- Implement environment-based application configuration.

\- Use Python Protocol for interface definitions.

\- Improve application security through configuration validation.



\## 2. SOLID Principles



\- \*\*S – Single Responsibility Principle:\*\* Each class should have one reason to change.

\- \*\*O – Open/Closed Principle:\*\* Software should be open for extension but closed for modification.

\- \*\*L – Liskov Substitution Principle:\*\* Implementations should be replaceable without breaking functionality.

\- \*\*I – Interface Segregation Principle:\*\* Prefer small and specific interfaces.

\- \*\*D – Dependency Inversion Principle:\*\* Depend on abstractions rather than concrete implementations.



\## 3. Files Implemented



\### app/config.py

\- Created a frozen Settings dataclass.

\- Loaded configuration from environment variables.

\- Added default application settings.

\- Generated a random secret key in development.

\- Rejected weak SECRET\_KEY values in production.

\- Required LLM\_API\_KEY when using a real LLM provider.



\### app/ports.py

\- Created ChatModel Protocol.

\- Created Embedder Protocol.

\- Defined interfaces for chat completion and text embedding.



\## 4. Security Validation



Production environment:

\- Rejects empty secret keys.

\- Rejects short secret keys.

\- Rejects the development-only default secret.



Provider validation:

\- Requires an API key for real LLM providers.



\## 5. Testing Results



Command:



`python -m scripts.lab check 6`



Initial result: \*\*4 passed\*\*



Break-It test:



`python -m pytest tests/test\_domain.py`



Result: \*\*1 failed, 3 passed\*\*



The failure was expected because production secret validation was temporarily disabled.



After restoring the original condition:



Final result: \*\*4 passed\*\*



\## 6. Key Takeaways



\- Learned SOLID principles and clean architecture concepts.

\- Understood the purpose of Ports and Adapters.

\- Implemented configuration management using environment variables.

\- Used Protocol interfaces for flexible provider implementations.

\- Verified production security checks through automated tests.



\## 7. Day 6 Status



\*\*Completed Successfully – All 4 Tests Passed.\*\*



