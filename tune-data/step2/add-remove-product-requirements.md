# Feature: Add / Remove Product

## Description
Users need to be able to add a product and remove a product from the product list.
The UI must expose exactly two buttons: "Add product" and "Remove product".
Clicking "Add product" creates a new product and shows it in the list.
Clicking "Remove product" deletes the selected product and removes it from the list.
The "Remove product" button must be disabled when no product is selected.
After each action the list must refresh without a full page reload.
The UI must show a clear error message if an action fails.

## Backend Contract
The backend exposes two REST endpoints, and this contract is part of the story.

**Add product:** `POST /api/products`
Request body: `{ "name": string, "price": number }`
Response `201 Created`: `{ "id": string, "name": string, "price": number }`
Response `400 Bad Request` when `name` is empty or `price` is not a positive number.

**Remove product:** `DELETE /api/products/{id}`
Response `204 No Content` on success.
Response `404 Not Found` when the product with the given `id` does not exist.

## Acceptance Criteria
A product added via the API must be returned by the product list endpoint immediately afterwards.
A removed product must no longer appear in the list, and a repeated `DELETE` for the same `id` returns `404`.
