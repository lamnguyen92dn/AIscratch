# AI Code Analyzer API

Welcome to the AI Code Analyzer API documentation! This API provides comprehensive code analysis capabilities using custom AI models and rule-based detection.

## 📚 Documentation

- **[API Documentation](API_DOCUMENTATION.md)** - Complete API reference with all endpoints, request/response formats, and examples
- **[Quick Start Guide](API_QUICKSTART.md)** - Get started in 5 minutes with practical examples
- **[Interactive Swagger UI](http://localhost:8000/docs)** - Test API endpoints directly in your browser
- **[ReDoc Documentation](http://localhost:8000/redoc)** - Alternative API documentation interface

## 🚀 Quick Links

### Core Endpoints

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/api/projects/upload` | POST | Upload project ZIP file |
| `/api/projects` | GET | List all projects |
| `/api/analysis/start` | POST | Start code analysis |
| `/api/analysis/{id}/status` | GET | Check analysis status |
| `/api/analysis/{id}/report` | GET | Get analysis report |
| `/api/reports/{id}/export/json` | GET | Export report as JSON |
| `/api/settings` | GET/PUT | Manage settings |
| `/api/models/current` | GET | Get current model |
| `/api/training/start` | POST | Start training job |
| `/api/datasets/stats` | GET | Get dataset statistics |
| `/api/stats/dashboard` | GET | Get dashboard stats |

### WebSocket Endpoints

| Endpoint | Description |
|----------|-------------|
| `ws://localhost:8000/ws/training/{job_id}` | Real-time training progress |
| `ws://localhost:8000/ws/analysis/{analysis_id}` | Real-time analysis progress |

## 🎯 Key Features

### 1. **Hybrid Error Detection**
- **Rule-based detection**: 100% accuracy for syntax, type, and scope errors
- **AI-based detection**: Advanced pattern recognition for complex issues
- **Confidence scoring**: Every error includes a confidence score (0.0-1.0)

### 2. **Multi-Language Support**
Supports 10+ programming languages:
- Python, JavaScript, TypeScript
- Java, C++, C#
- Go, Rust, PHP, Ruby

### 3. **Comprehensive Analysis**
- Syntax and semantic errors
- Security vulnerabilities
- Performance issues
- Code smells and anti-patterns
- Quality metrics

### 4. **Flexible Export**
Export reports in multiple formats:
- JSON (machine-readable)
- HTML (human-readable)
- PDF (presentation-ready)

### 5. **Real-time Updates**
- WebSocket support for live progress
- Asynchronous processing
- Background job management

## 📖 Usage Examples

### Python

```python
import requests

BASE_URL = "http://localhost:8000/api"

# Upload project
with open("project.zip", "rb") as f:
    response = requests.post(
        f"{BASE_URL}/projects/upload",
        files={"file": f}
    )
    project = response.json()

# Start analysis
response = requests.post(
    f"{BASE_URL}/analysis/start",
    params={"project_id": project["id"]},
    json={"confidence_threshold": 0.7}
)
analysis = response.json()

# Get report
response = requests.get(
    f"{BASE_URL}/analysis/{analysis['id']}/report"
)
report = response.json()

print(f"Found {report['total_errors_found']} errors")
```

### JavaScript

```javascript
const BASE_URL = 'http://localhost:8000/api';

// Upload project
const formData = new FormData();
formData.append('file', fileInput.files[0]);

const uploadResponse = await fetch(`${BASE_URL}/projects/upload`, {
  method: 'POST',
  body: formData
});
const project = await uploadResponse.json();

// Start analysis
const analysisResponse = await fetch(
  `${BASE_URL}/analysis/start?project_id=${project.id}`,
  {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ confidence_threshold: 0.7 })
  }
);
const analysis = await analysisResponse.json();

// WebSocket for real-time updates
const ws = new WebSocket(`ws://localhost:8000/ws/analysis/${analysis.id}`);
ws.onmessage = (event) => {
  const update = JSON.parse(event.data);
  console.log(`Progress: ${update.data.progress}%`);
};
```

### cURL

```bash
# Upload project
curl -X POST "http://localhost:8000/api/projects/upload" \
  -F "file=@project.zip"

# Start analysis
curl -X POST "http://localhost:8000/api/analysis/start?project_id=proj_123" \
  -H "Content-Type: application/json" \
  -d '{"confidence_threshold": 0.7}'

# Get report
curl "http://localhost:8000/api/analysis/analysis_456/report"
```

## 🔧 Configuration

### Analysis Configuration

```json
{
  "confidence_threshold": 0.7,
  "max_analysis_time": 300,
  "languages": ["python", "javascript"]
}
```

**Parameters:**
- `confidence_threshold` (0.0-1.0): Minimum confidence to report errors
- `max_analysis_time` (seconds): Maximum analysis duration
- `languages` (array): Specific languages to analyze (optional)

### Settings

```json
{
  "general": {
    "default_language": "python",
    "auto_delete_projects": true
  },
  "analysis": {
    "confidence_threshold": 0.5,
    "enable_ai_detection": true
  },
  "performance": {
    "use_gpu": true,
    "max_vram_gb": 8
  },
  "privacy": {
    "offline_mode": false,
    "encrypt_data": true
  }
}
```

## 📊 Response Format

### Analysis Report

```json
{
  "id": "analysis_x9y8z7",
  "project_id": "proj_a1b2c3d4",
  "status": "completed",
  "duration_seconds": 120,
  "total_errors_found": 15,
  "critical_count": 2,
  "high_count": 5,
  "medium_count": 6,
  "low_count": 2,
  "accuracy_estimate": 0.95,
  "false_positive_estimate": 0.18,
  "errors": [
    {
      "id": "err_001",
      "type": "syntax_error",
      "severity": "critical",
      "message": "Unexpected token",
      "file_path": "src/main.py",
      "line_number": 42,
      "confidence": 1.0,
      "explanation": "Python syntax error",
      "suggested_fix": "Remove semicolon"
    }
  ]
}
```

### Error Severity Levels

| Severity | Description | Examples |
|----------|-------------|----------|
| **Critical** | Crashes, security issues, data loss | Null pointer, SQL injection, buffer overflow |
| **High** | Performance problems, memory leaks | O(n²) in main loop, memory not freed |
| **Medium** | Code smells, high complexity | Cyclomatic complexity >15, functions >50 lines |
| **Low** | Style violations | Naming conventions, formatting |

## 🎓 Advanced Features

### Model Training

Start a custom training job:

```python
response = requests.post(
    f"{BASE_URL}/training/start",
    json={
        "name": "Training Run 1",
        "dataset_config": {
            "sources": ["github", "cve"],
            "target_size": 100000
        },
        "training_config": {
            "epochs": 50,
            "batch_size": 32,
            "learning_rate": 0.0001
        }
    }
)
```

### Dataset Management

Collect training data:

```python
response = requests.post(
    f"{BASE_URL}/datasets/collect",
    json={"sources": ["github", "cve", "static_analysis"]}
)
```

Get dataset statistics:

```python
response = requests.get(f"{BASE_URL}/datasets/stats")
stats = response.json()
print(f"Total samples: {stats['statistics']['total_examples']}")
```

### Model Management

Switch model versions:

```python
response = requests.post(
    f"{BASE_URL}/models/update",
    json={"version_id": "model_v1_2_3"}
)
```

Rollback to previous version:

```python
response = requests.post(
    f"{BASE_URL}/models/rollback",
    json={"version_id": "model_v1_2_2"}
)
```

## 🔍 Error Handling

All errors follow a consistent format:

```json
{
  "detail": "Error message"
}
```

### Common Status Codes

- `200 OK` - Success
- `201 Created` - Resource created
- `202 Accepted` - Async operation started
- `400 Bad Request` - Invalid input
- `404 Not Found` - Resource not found
- `409 Conflict` - Resource conflict
- `500 Internal Server Error` - Server error

## 🚦 Rate Limiting

Currently not implemented. In production:
- 1000 requests per hour per IP
- Headers: `X-RateLimit-Limit`, `X-RateLimit-Remaining`
- 429 status code when exceeded

## 🔐 Authentication

Currently not required. In production, use:
- Bearer token authentication
- API key authentication
- OAuth 2.0 for third-party apps

## 📈 Performance

### Expected Response Times

| Operation | Duration |
|-----------|----------|
| Upload project (<100MB) | 1-5 seconds |
| Start analysis | <1 second (async) |
| Analysis execution | 30-120 seconds |
| Get report | <1 second |
| Export report | 1-3 seconds |

### Resource Requirements

- **Memory**: 4-8GB RAM
- **GPU**: Optional, 8GB VRAM recommended
- **Storage**: 10GB for models and cache
- **CPU**: 4+ cores recommended

## 🐛 Troubleshooting

### Connection Issues

```bash
# Check if server is running
curl http://localhost:8000/docs

# Start server
cd backend
uvicorn main:app --reload
```

### Analysis Timeout

Increase timeout in configuration:

```json
{
  "max_analysis_time": 600
}
```

### Out of Memory

Reduce batch size in settings:

```python
requests.put(
    f"{BASE_URL}/settings",
    json={
        "performance": {
            "batch_size": 16,
            "max_vram_gb": 6
        }
    }
)
```

## 📝 Best Practices

1. **Use pagination** for large result sets
2. **Set appropriate timeouts** for long operations
3. **Poll status endpoints** or use WebSockets for async operations
4. **Filter by confidence** to reduce false positives
5. **Export reports** for offline analysis
6. **Monitor resource usage** during analysis

## 🔗 Related Resources

- [Requirements Document](.kiro/specs/ai-code-analyzer/requirements.md)
- [Design Document](.kiro/specs/ai-code-analyzer/design.md)
- [API Conventions](../.kiro/steering/api-conventions.md)
- [Testing Guide](../tests/README.md)

## 📞 Support

- **Documentation**: http://localhost:8000/docs
- **Issues**: GitHub Issues
- **Email**: support@example.com

## 📄 License

Copyright © 2024 AI Code Analyzer. All rights reserved.

---

**Version**: 1.0.0  
**Last Updated**: 2024-01-15  
**API Status**: ✅ Operational
