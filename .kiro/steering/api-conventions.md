# API Conventions

## RESTful Design Principles

- Use nouns for resources, not verbs
- Use HTTP methods correctly (GET, POST, PUT, PATCH, DELETE)
- Use plural nouns for collections
- Use nested routes for relationships
- Return appropriate HTTP status codes

## Base URL Structure

```
https://api.example.com/api/v1/
```

- `/api` - API namespace
- `/v1` - API version
- Always version your API

## Endpoint Naming

### Resources
```
GET    /api/v1/projects              # List all projects
POST   /api/v1/projects              # Create new project
GET    /api/v1/projects/{id}         # Get specific project
PUT    /api/v1/projects/{id}         # Update entire project
PATCH  /api/v1/projects/{id}         # Partial update
DELETE /api/v1/projects/{id}         # Delete project
```

### Nested Resources
```
GET    /api/v1/projects/{id}/reports           # Get project reports
POST   /api/v1/projects/{id}/analyze           # Start analysis
GET    /api/v1/projects/{id}/errors            # Get project errors
GET    /api/v1/projects/{id}/errors/{error_id} # Get specific error
```

### Actions (when REST doesn't fit)
```
POST   /api/v1/projects/{id}/analyze    # Start analysis
POST   /api/v1/projects/{id}/cancel     # Cancel analysis
POST   /api/v1/models/train             # Train model
POST   /api/v1/reports/{id}/export      # Export report
```

## HTTP Methods

### GET - Retrieve Resources
```python
@router.get("/projects")
async def list_projects(
    skip: int = 0,
    limit: int = 100,
    language: Optional[str] = None
) -> List[ProjectResponse]:
    """List all projects with pagination."""
    pass
```

### POST - Create Resources
```python
@router.post("/projects", status_code=201)
async def create_project(
    project: ProjectCreate
) -> ProjectResponse:
    """Create a new project."""
    pass
```

### PUT - Full Update
```python
@router.put("/projects/{project_id}")
async def update_project(
    project_id: str,
    project: ProjectUpdate
) -> ProjectResponse:
    """Replace entire project."""
    pass
```

### PATCH - Partial Update
```python
@router.patch("/projects/{project_id}")
async def partial_update_project(
    project_id: str,
    updates: ProjectPartialUpdate
) -> ProjectResponse:
    """Update specific fields."""
    pass
```

### DELETE - Remove Resources
```python
@router.delete("/projects/{project_id}", status_code=204)
async def delete_project(project_id: str) -> None:
    """Delete a project."""
    pass
```

## HTTP Status Codes

### Success Codes
- `200 OK` - Successful GET, PUT, PATCH
- `201 Created` - Successful POST
- `202 Accepted` - Request accepted, processing async
- `204 No Content` - Successful DELETE

### Client Error Codes
- `400 Bad Request` - Invalid request data
- `401 Unauthorized` - Authentication required
- `403 Forbidden` - Authenticated but not authorized
- `404 Not Found` - Resource doesn't exist
- `409 Conflict` - Resource conflict (duplicate)
- `422 Unprocessable Entity` - Validation error
- `429 Too Many Requests` - Rate limit exceeded

### Server Error Codes
- `500 Internal Server Error` - Server error
- `503 Service Unavailable` - Service temporarily down

## Request/Response Format

### Request Body (JSON)
```json
{
  "name": "my-project",
  "language": "python",
  "settings": {
    "confidence_threshold": 0.8,
    "max_analysis_time": 300
  }
}
```

### Response Body (JSON)
```json
{
  "id": "proj_123abc",
  "name": "my-project",
  "language": "python",
  "status": "analyzing",
  "created_at": "2024-01-15T10:30:00Z",
  "updated_at": "2024-01-15T10:35:00Z"
}
```

### Error Response
```json
{
  "error": {
    "code": "VALIDATION_ERROR",
    "message": "Invalid project configuration",
    "details": [
      {
        "field": "confidence_threshold",
        "message": "Must be between 0 and 1"
      }
    ]
  }
}
```

## Pagination

### Query Parameters
```
GET /api/v1/projects?skip=0&limit=20
```

### Response Format
```json
{
  "data": [...],
  "pagination": {
    "total": 150,
    "skip": 0,
    "limit": 20,
    "has_more": true
  }
}
```

## Filtering and Sorting

### Filtering
```
GET /api/v1/projects?language=python&status=completed
GET /api/v1/errors?severity=critical&confidence_min=0.8
```

### Sorting
```
GET /api/v1/projects?sort=created_at&order=desc
GET /api/v1/errors?sort=confidence&order=desc
```

### Search
```
GET /api/v1/projects?search=authentication
```

## Field Selection

```
GET /api/v1/projects?fields=id,name,status
```

Response:
```json
{
  "data": [
    {
      "id": "proj_123",
      "name": "my-project",
      "status": "completed"
    }
  ]
}
```

## Versioning

### URL Versioning (Preferred)
```
/api/v1/projects
/api/v2/projects
```

### Header Versioning (Alternative)
```
Accept: application/vnd.api+json; version=1
```

## Authentication

### Bearer Token
```
Authorization: Bearer <token>
```

### API Key
```
X-API-Key: <api_key>
```

## Rate Limiting

### Headers
```
X-RateLimit-Limit: 1000
X-RateLimit-Remaining: 999
X-RateLimit-Reset: 1640000000
```

### Response when exceeded
```
HTTP/1.1 429 Too Many Requests
Retry-After: 3600

{
  "error": {
    "code": "RATE_LIMIT_EXCEEDED",
    "message": "Rate limit exceeded. Try again in 1 hour."
  }
}
```

## CORS Headers

```python
from fastapi.middleware.cors import CORSMiddleware

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
```

## Request/Response Examples

### Upload Project
```http
POST /api/v1/projects/upload
Content-Type: multipart/form-data

file: project.zip
```

Response:
```json
{
  "project_id": "proj_123abc",
  "name": "my-project",
  "size_mb": 15.2,
  "files_count": 42,
  "status": "uploaded"
}
```

### Start Analysis
```http
POST /api/v1/projects/proj_123abc/analyze
Content-Type: application/json

{
  "confidence_threshold": 0.7,
  "languages": ["python", "javascript"]
}
```

Response:
```json
{
  "analysis_id": "analysis_456def",
  "project_id": "proj_123abc",
  "status": "queued",
  "estimated_duration": 45
}
```

### Get Analysis Report
```http
GET /api/v1/projects/proj_123abc/report
```

Response:
```json
{
  "project_id": "proj_123abc",
  "analysis_id": "analysis_456def",
  "status": "completed",
  "timestamp": "2024-01-15T10:45:00Z",
  "duration": 42,
  "summary": {
    "total_files": 42,
    "total_lines": 5420,
    "total_errors": 15,
    "critical": 2,
    "high": 5,
    "medium": 6,
    "low": 2
  },
  "errors": [...],
  "metrics": {...}
}
```

## WebSocket Endpoints

### Real-time Analysis Progress
```
ws://api.example.com/api/v1/projects/{id}/progress
```

Message format:
```json
{
  "type": "progress",
  "data": {
    "progress": 45,
    "stage": "parsing",
    "current_file": "src/main.py"
  }
}
```

## Documentation

- Use OpenAPI/Swagger for API documentation
- Auto-generate from FastAPI
- Available at `/docs` (Swagger UI) and `/redoc` (ReDoc)
