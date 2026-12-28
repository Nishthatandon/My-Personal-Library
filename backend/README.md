--start database ---
```
docker compose up -d
```
---run sql commands ---
```
docker exec -it personal-library-db psql -U library_user -d personal_library

--ensure that the vector extension is persent in the DB. Check it using below command
SELECt * from pg_extensions;
uv run alembic init
```

--- check setting load correctly---
```
uv run python -c "from my_personal_library.config import settings; print(settings.app_name)"
```
--- check DB connection ---
```
uv run python -c "from my_personal_library.database.session import check_database_connection; print(check_database_connection())"
```

---alembic commands    generate, apply, verify---
```
uv run alembic revision --autogenerate -m "create documents table"
check the SQL at the location -> backend/migrations/versions/
uv run alembic upgrade head
uv run alembic current
```

--- start uvicorn server ---
```
uv run uvicorn my_personal_library.main:app --reload
```

--- shut down db ---
```
docker compose down
```

-- run test--
'''
uv run pytest tests/services -v
'''