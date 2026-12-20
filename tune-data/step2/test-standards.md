# Test Standards

## Test strategy overview
Our test suite is split into two layers:

| Layer | Share of tests | Focus |
|---|---|---|
| End-to-end (E2E) tests | 80% | Important, main test cases, frontend and backend together |
| Integration tests | 20% | Edge cases, errors, permissions and unusual scenarios |

The integration layer is split into two groups: backend tests against the real API, and UI tests against a mocked backend.

## End-to-end tests (80%)
E2E tests walk through the whole application, from the UI to the real backend.
They focus on the important test cases: the main paths a customer clicks through and the main acceptance criteria.

Example for the add/remove product feature:
- Add a product: the user fills in the form, clicks "Add product" and sees the new product in the list.
- Remove a product: the user selects a product, clicks "Remove product" and the product disappears from the list.

Rules:
- Keep E2E tests focused on key business scenarios, not on every possible variant.
- Each important test case must be covered by at least one E2E test.

## Integration tests (20%)

### Backend integration tests (real API)
These tests call the real API directly, without the UI and without mocks.
They cover the same operations as E2E, plus the cases that are hard or slow to reach through the UI.

Example for the add/remove product feature:
- Add a product and remove a product through the API and verify status codes and response bodies.
- Try to remove a product that does not exist (expect `404`).
- Try to add a product with invalid data (expect `400`).
- Check different privileges and access levels, for example a user without permission is rejected (`401` / `403`).

### UI integration tests (mocked backend)
These tests run the real UI against a mocked backend, so we control every response.
We use the mock to simulate unusual and extreme situations.

Example for the add/remove product feature:
- The backend returns an error (`400`, `404`, `500`) and the UI shows the correct error message.
- The backend responds very slowly or times out.
- The backend returns an empty list, a very long list or unexpected and malformed data.
- The backend rejects the action because of missing permissions.

## Rules of thumb
- E2E answers the question: "does the main business flow work for the customer?"
- Backend integration answers: "does the real API behave correctly, including errors and permissions?"
- Mocked UI integration answers: "does the UI handle strange and unexpected situations correctly?"
