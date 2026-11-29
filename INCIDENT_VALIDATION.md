# Incident pipeline validation

The integration test exercises a synthetic test fixture stored in an isolated in-memory SQLite database, the actual account plan, candidate selection and remediation flow creation. Account-console tasks are blocked. No test fixture is inserted into production and no external service is called. The existing remediation end-to-end test covers subsequent CI, artifact and temporary validation transitions with mocked external adapters. Live Gmail retrieval, GitHub dispatch and Play validation still require authorized operational testing.
