# Luca — MongoDB CRUD REST API

**All CRUD implementation tasks are NOT STARTED.** Own HTTP behavior, automated API tests and Swagger documentation. The empty router is already registered at `/api`.

## Proposed operations

Replace `{resource}` with the agreed collection resource after Ioana confirms the model.

| Method | Path | Success |
|---|---|---|
| POST | `/api/{resource}` | 201 with created document |
| GET | `/api/{resource}` | 200 with a bounded list |
| GET | `/api/{resource}/{id}` | 200 with one document |
| PATCH or PUT | `/api/{resource}/{id}` | 200 with updated document |
| DELETE | `/api/{resource}/{id}` | 204 with empty body |

## Files and implementation checklist

- [ ] Obtain Ioana's collection accessor, sanitized example, BSON types, ID rules, mutable fields, unique indexes and relationship policies. Agree on a test database and safe deletion behavior.
- [ ] In `app/api/schemas.py` define separate Pydantic create, update and response models. Validate field bounds, identifiers and required values. Reject immutable changes and convert BSON IDs to JSON-safe strings.
- [ ] In `app/api/services.py` implement `create_document`, `list_documents`, `get_document`, `update_document` and `delete_document` using PyMongo only. Check matched and deleted counts. Treat an unchanged matched document as found.
- [ ] In `app/api/routes.py` add routes, response models, summaries and documented errors. Use PATCH for partial changes or PUT for full replacement. Keep query logic in services.
- [ ] Return 422 for invalid input, 404 for absent records, 409 for uniqueness conflicts and 503 for temporary Atlas unavailability. Keep internal errors and secrets out of responses.
- [ ] In `tests/test_api.py` use TestClient and isolated service dependencies for success and failure cases. Test empty lists, invalid IDs, duplicates, missing records, immutable fields and deletion. Verify persistence separately on an isolated Atlas test collection.
- [ ] In `/docs` use Try it out to create a disposable record, copy its returned ID, list, fetch, update, re-fetch and delete it. Confirm the final GET returns 404.

## Definition of done and demonstration

- [ ] All operations work against Atlas with SQL unavailable. Automated tests pass and Swagger accurately describes requests, responses and status codes.
- [ ] Add verified, sanitized request and response examples to this guide. During the demo show the returned ID, persisted change in Atlas and final 404.
