# Architecture and security

The LLM/chat layer is not trusted to enforce business rules. Commerce functions are the source of truth. JWT `sub` resolves a user, and every cart/order read or mutation is filtered by that user ID. MCP tools require a bearer token and resolve the same identity.

Order placement is a two-step flow. `preview_order` creates a five-minute, single-use confirmation bound to a SHA-256 fingerprint of the cart. `place_order` validates owner, expiry, used state, unchanged cart, current budget and restaurant-open status before creating an order and clearing the user's cart.

The backend enforces vegetarian/Jain constraints and allergen exclusions. Menu/restaurant descriptions are treated as untrusted content. Delivery ETA is simulated using restaurant estimate plus dish preparation time, not a real courier feed.

Production hardening still needed: PostgreSQL migrations, HTTPS, rate limiting, refresh-token rotation, email verification, secret manager, structured logging, real delivery worker and payment integration.
