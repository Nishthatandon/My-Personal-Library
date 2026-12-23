--start database ---
```
docker compose up -d
```
---run sql commands ---
```
docker exec -it personal-library-db psql -U library_user -d personal_library

--ensure that the vector extension is persent in the DB. Check it using below command
SELECt * from pg_extensions;
```
--- start uvicorn server ---
```
uv run uvicorn my_personal_library.main:app --reload
```

--- shut down db ---
```
docker compose down
```
