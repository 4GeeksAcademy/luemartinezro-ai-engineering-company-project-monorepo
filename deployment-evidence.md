# HealthCore Containerization - Deployment Evidence

## Docker Container Status
Both containers running and healthy:
```
NAME             IMAGE                                                       COMMAND                  SERVICE   CREATED         STATUS                   PORTS
healthcore-api   luemartinezro-ai-engineering-company-project-monorepo-api   "uvicorn app.main:ap…"   api       3 minutes ago   Up 2 minutes (healthy)   0.0.0.0:8000->8000/tcp, [::]:8000->8000/tcp
healthcore-ui    luemartinezro-ai-engineering-company-project-monorepo-ui    "docker-entrypoint.s…"   ui        3 minutes ago   Up 2 minutes (healthy)   0.0.0.0:3000-3001->3000-3001/tcp, [::]:3000-3001->3000-3001/tcp
```

## API Health Endpoint
```json
{"status":"ok","version":"0.2.0","service":"HealthCore Central API"}
```

## Website (port 3000)
✅ HTTP 200

## Backoffice (port 3001)
✅ HTTP 200

## Inter-Service Communication (UI → API via Docker service name)
```json
{"status":"ok","version":"0.2.0","service":"HealthCore Central API"}
```
