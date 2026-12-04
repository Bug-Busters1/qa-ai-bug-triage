# Postman collection

`QA_Triage_API.postman_collection.json` has 24 requests covering all 10 operations on the 9 paths of the backend, with example bodies and a test script on every request (valid cases and the 404 and 422 cases).

Run it on an empty database:

```
cd backend
DATABASE_URL=sqlite:////tmp/postman.db python -m uvicorn app.main:app --port 8001
```

In Postman: import the file, set the `baseUrl` collection variable if the API is not on `http://localhost:8000`, and run the collection. From the command line:

```
npx newman run postman/QA_Triage_API.postman_collection.json --env-var baseUrl=http://localhost:8001
```

Last run (4 December 2026, newman, fresh SQLite database, current main): 24 requests, 49 assertions, 0 failed.

The collection does not work against an instance started with `DEMO_MODE=1`, which rejects every write.
