# Test Standards

## Test types
- `E2E`: the full flow through the UI and the real backend.
- `API`: direct calls to the real API, without the UI and without mocks.
- `INTEGRATION`: the real UI against a mocked backend.

## Split and coverage
- About 20% of the test cases are `E2E` and cover the main business flows.
- Every acceptance criterion is covered by at least one test case of any type.
- Every API endpoint is covered by at least one `API` test case.
- The remaining test cases are mostly `INTEGRATION`.
- This split is a guideline, not a strict rule: coverage matters more than exact percentages.

## What we always test

### Errors 400 and 500
- Send invalid data to the real API and expect `400`.
- Simulate `500` with the mocked backend, because the real one does not fail on demand.
- For both errors, check that the UI shows a clear error message.

### Boundary values
- For every limit, test the value on the limit, just below it and just above it.
- Example: for a price that must be positive, test `-0.01`, `0` and `0.01`.
- For text fields, test an empty value and the shortest valid value.

### Permissions
- A request from a user who is not signed in is rejected with `401`.
- A request from a user without the required permission is rejected with `403`.
- After a rejected request the data is unchanged and the UI shows a clear error message.
