# AI Code Analyzer - API Documentation

## Overview

The AI Code Analyzer API is a RESTful API built with FastAPI that provides endpoints for code analysis, project management, model training, and dataset management. The API follows REST principles and returns JSON responses.

**Base URL:** `http://localhost:8000/api`

**API Version:** v1 (implicit in current implementation)

**Interactive Documentation:**
- Swagger UI: `http://localhost:8000/docs`
- ReDoc: `http://localhost:8000/redoc`
- OpenAPI Schema: `http://localhost:8000/openapi.json`

## Table of Contents

1. [Authentication](#authentication)
2. [Projects API](#projects-api)
3. [Analysis API](#analysis-api)
4. [Reports API](#reports-api)
5. [Settings API](#settings-api)
6. [Models API](#models-api)
7. [Training API](#training-api)
8. [Datasets API](#datasets-api)
9. [Statistics API](#statistics-api)
10. [WebSocket API](#websocket-api)
11. [Error Handling](#error-handling)
12. [Rate Limiting](#rate-limiting)

## Authentication

Currently, the API does not require authentication. In production, implement:
- Bearer token authentication
- API key authentication
- OAuth 2.0 for third-party integrations

## Projects API

Manage code projects for analysis.

### Upload Project (ZIP)

Upload a project as a ZIP file for analysis.

**Endpoint:** `POST /api/projects/upload`

**Request:**
```http
POST /api/projects/upload?auto_delete=true
Content-Type: multipart/form-data

file: project.zip
```

**Parameters:**
- `file` (required): ZIP file containing the project
- `auto_delete` (query, optional): Auto-delete after analysis (default: true)

**Response:** `201 Created`
```json
{
  "id": "proj_a1b2c3d4",
  "name": "my-project",
  "description": "Uploaded from project.zip",
  "size_mb": 15.2,
  "files_count": 42,
  "languages": ["python", "javascript"],
  "status": "uploaded",
  "auto_delete": true,
  "created_at": "2024-01-15T10:30:00Z",
  "updated_at": "2024-01-15T10:30:00Z"
}
```

**Errors:**
- `400 Bad Request`: Invalid file type or project too large
- `500 Internal Server Error`: Server error during upload

---

### Load Project (Folder)

Load a project from a local folder path.

**Endpoint:** `POST /api/projects/folder`

**Request:**
```json
{
  "folder_path": "/path/to/project",
  "name": "My Project",
  "description": "Project description",
  "auto_delete": false
}
```

**Response:** `201 Created`
```json
{
  "id": "proj_e5f6g7h8",
  "name": "My Project",
  "description": "Project description",
  "size_mb": 8.5,
  "files_count": 28,
  "languages": ["python"],
  "status": "uploaded",
  "auto_delete": false,
  "created_at": "2024-01-15T10:35:00Z",
  "updated_at": "2024-01-15T10:35:00Z"
}
```

**Errors:**
- `400 Bad Request`: Folder doesn't exist or invalid path
- `500 Internal Server Error`: Server error

---

### List Projects

List all projects with pagination and filtering.

**Endpoint:** `GET /api/projects`

**Query Parameters:**
- `skip` (optional): Number of records to skip (default: 0)
- `limit` (optional): Maximum records to return (default: 100, max: 1000)
- `language` (optional): Filter by programming language
- `status` (optional): Filter by status (uploaded, analyzing, completed, failed)

**Request:**
```http
GET /api/projects?skip=0&limit=20&language=python&status=completed
```

**Response:** `200 OK`
```json
{
  "data": [
    {
      "id": "proj_a1b2c3d4",
      "name": "my-project",
      "description": "Project description",
      "size_mb": 15.2,
      "files_count": 42,
      "languages": ["python", "javascript"],
      "status": "completed",
      "auto_delete": true,
      "created_at": "2024-01-15T10:30:00Z",
      "updated_at": "2024-01-15T11:00:00Z"
    }
  ],
  "total": 150,
  "skip": 0,
  "limit": 20
}
```

---

### Get Project

Get details of a specific project.

**Endpoint:** `GET /api/projects/{project_id}`

**Response:** `200 OK`
```json
{
  "id": "proj_a1b2c3d4",
  "name": "my-project",
  "description": "Project description",
  "size_mb": 15.2,
  "files_count": 42,
  "languages": ["python", "javascript"],
  "status": "completed",
  "auto_delete": true,
  "created_at": "2024-01-15T10:30:00Z",
  "updated_at": "2024-01-15T11:00:00Z"
}
```

**Errors:**
- `404 Not Found`: Project not found

---

### Update Project

Update project metadata.

**Endpoint:** `PATCH /api/projects/{project_id}`

**Request:**
```json
{
  "name": "Updated Project Name",
  "description": "Updated description",
  "auto_delete": false
}
```

**Response:** `200 OK`
```json
{
  "id": "proj_a1b2c3d4",
  "name": "Updated Project Name",
  "description": "Updated description",
  "size_mb": 15.2,
  "files_count": 42,
  "languages": ["python", "javascript"],
  "status": "completed",
  "auto_delete": false,
  "created_at": "2024-01-15T10:30:00Z",
  "updated_at": "2024-01-15T11:30:00Z"
}
```

**Errors:**
- `404 Not Found`: Project not found

---

### Delete Project

Delete a project (soft delete).

**Endpoint:** `DELETE /api/projects/{project_id}`

**Response:** `204 No Content`

**Errors:**
- `404 Not Found`: Project not found

---

## Analysis API

Start and manage code analysis jobs.

### Start Analysis

Start analysis for a project.

**Endpoint:** `POST /api/analysis/start`

**Query Parameters:**
- `project_id` (required): Project ID to analyze

**Request:**
```json
{
  "confidence_threshold": 0.7,
  "max_analysis_time": 300,
  "languages": ["python", "javascript"]
}
```

**Field Descriptions:**
- `confidence_threshold`: Minimum confidence score (0.0-1.0, default: 0.5)
- `max_analysis_time`: Maximum analysis time in seconds (optional)
- `languages`: Specific languages to analyze (optional, analyzes all if not specified)

**Response:** `202 Accepted`
```json
{
  "id": "analysis_x9y8z7",
  "project_id": "proj_a1b2c3d4",
  "status": "queued",
  "started_at": null,
  "completed_at": null,
  "duration_seconds": null,
  "progress": 0,
  "current_stage": "queued",
  "error_message": null
}
```

**Errors:**
- `404 Not Found`: Project not found
- `409 Conflict`: Analysis already in progress for this project

---

### Get Analysis Status

Get the current status of an analysis.

**Endpoint:** `GET /api/analysis/{analysis_id}/status`

**Response:** `200 OK`
```json
{
  "id": "analysis_x9y8z7",
  "project_id": "proj_a1b2c3d4",
  "status": "running",
  "started_at": "2024-01-15T10:35:00Z",
  "completed_at": null,
  "duration_seconds": null,
  "progress": 45,
  "current_stage": "analyzing",
  "error_message": null
}
```

**Status Values:**
- `queued`: Waiting to start
- `running`: Currently analyzing
- `completed`: Analysis finished successfully
- `failed`: Analysis failed with error
- `cancelled`: Analysis was cancelled

**Errors:**
- `404 Not Found`: Analysis not found

---

### Get Analysis Report

Get the complete analysis report.

**Endpoint:** `GET /api/analysis/{analysis_id}/report`

**Response:** `200 OK`
```json
{
  "id": "analysis_x9y8z7",
  "project_id": "proj_a1b2c3d4",
  "status": "completed",
  "started_at": "2024-01-15T10:35:00Z",
  "completed_at": "2024-01-15T10:37:00Z",
  "duration_seconds": 120,
  "total_files_analyzed": 42,
  "total_lines_analyzed": 5420,
  "total_errors_found": 15,
  "critical_count": 2,
  "high_count": 5,
  "medium_count": 6,
  "low_count": 2,
  "false_positive_estimate": 0.18,
  "accuracy_estimate": 0.95,
  "errors": [
    {
      "id": "err_001",
      "type": "syntax_error",
      "severity": "critical",
      "message": "Unexpected token ';'",
      "file_path": "src/main.py",
      "line_number": 42,
      "column_number": 15,
      "confidence": 1.0,
      "explanation": "Python syntax error detected by compiler",
      "suggested_fix": "Remove the semicolon at the end of the line",
      "code_snippet": "def calculate();\n    return 42"
    }
  ],
  "quality_metrics": {
    "total_lines": 5420,
    "total_files": 42,
    "code_complexity_avg": 8.5,
    "maintainability_index": 72.3,
    "test_coverage": null
  }
}
```

**Errors:**
- `404 Not Found`: Analysis not found
- `400 Bad Request`: Analysis not completed yet

---

### Cancel Analysis

Cancel a running analysis.

**Endpoint:** `POST /api/analysis/{analysis_id}/cancel`

**Response:** `200 OK`
```json
{
  "id": "analysis_x9y8z7",
  "project_id": "proj_a1b2c3d4",
  "status": "cancelled",
  "started_at": "2024-01-15T10:35:00Z",
  "completed_at": "2024-01-15T10:36:00Z",
  "duration_seconds": 60,
  "progress": 30,
  "current_stage": "cancelled",
  "error_message": null
}
```

**Errors:**
- `404 Not Found`: Analysis not found
- `400 Bad Request`: Cannot cancel analysis (already completed/failed)

---

## Reports API

Export analysis reports in various formats.

### Export Report (JSON)

Export analysis report as JSON.

**Endpoint:** `GET /api/reports/{analysis_id}/export/json`

**Response:** `200 OK`
```json
{
  "analysis_id": "analysis_x9y8z7",
  "project": {
    "id": "proj_a1b2c3d4",
    "name": "my-project"
  },
  "timestamp": "2024-01-15T10:37:00Z",
  "duration_seconds": 120,
  "summary": {
    "total_files": 42,
    "total_lines": 5420,
    "total_errors": 15,
    "critical": 2,
    "high": 5,
    "medium": 6,
    "low": 2
  },
  "metrics": {
    "accuracy_estimate": 0.95,
    "false_positive_estimate": 0.18
  },
  "errors": [],
  "quality_metrics": {}
}
```

**Headers:**
- `Content-Disposition`: `attachment; filename="analysis_report_x9y8z7_20240115_103700.json"`

**Errors:**
- `404 Not Found`: Analysis not found
- `400 Bad Request`: Analysis not completed

---

### Export Report (HTML)

Export analysis report as HTML.

**Endpoint:** `GET /api/reports/{analysis_id}/export/html`

**Response:** `200 OK` (HTML content)

**Headers:**
- `Content-Type`: `text/html`
- `Content-Disposition`: `attachment; filename="analysis_report_x9y8z7_20240115_103700.html"`

**Errors:**
- `404 Not Found`: Analysis not found
- `400 Bad Request`: Analysis not completed

---

### Export Report (PDF)

Export analysis report as PDF.

**Endpoint:** `GET /api/reports/{analysis_id}/export/pdf`

**Response:** `200 OK` (PDF binary)

**Headers:**
- `Content-Type`: `application/pdf`
- `Content-Disposition`: `attachment; filename="analysis_report_x9y8z7_20240115_103700.pdf"`

**Errors:**
- `404 Not Found`: Analysis not found
- `400 Bad Request`: Analysis not completed
- `501 Not Implemented`: PDF library not installed (requires reportlab)

---

## Settings API

Manage application settings.

### Get Settings

Get current application settings.

**Endpoint:** `GET /api/settings`

**Response:** `200 OK`
```json
{
  "general": {
    "default_language": "python",
    "auto_delete_projects": true,
    "theme": "light"
  },
  "analysis": {
    "confidence_threshold": 0.5,
    "max_analysis_time": 300,
    "enable_ai_detection": true,
    "enable_rule_based_detection": true
  },
  "performance": {
    "use_gpu": true,
    "max_vram_gb": 8,
    "enable_caching": true,
    "batch_size": 32
  },
  "privacy": {
    "offline_mode": false,
    "encrypt_data": true,
    "auto_cleanup": true,
    "retention_days": 30
  }
}
```

---

### Update Settings

Update application settings.

**Endpoint:** `PUT /api/settings`

**Request:**
```json
{
  "general": {
    "default_language": "javascript",
    "theme": "dark"
  },
  "analysis": {
    "confidence_threshold": 0.7
  },
  "performance": {
    "max_vram_gb": 6
  }
}
```

**Response:** `200 OK`
```json
{
  "general": {
    "default_language": "javascript",
    "auto_delete_projects": true,
    "theme": "dark"
  },
  "analysis": {
    "confidence_threshold": 0.7,
    "max_analysis_time": 300,
    "enable_ai_detection": true,
    "enable_rule_based_detection": true
  },
  "performance": {
    "use_gpu": true,
    "max_vram_gb": 6,
    "enable_caching": true,
    "batch_size": 32
  },
  "privacy": {
    "offline_mode": false,
    "encrypt_data": true,
    "auto_cleanup": true,
    "retention_days": 30
  }
}
```

**Validation Rules:**
- `confidence_threshold`: Must be between 0.0 and 1.0
- `max_analysis_time`: Must be at least 1 second
- `max_vram_gb`: Must be at least 1 GB
- `batch_size`: Must be at least 1
- `retention_days`: Must be at least 1 day

**Errors:**
- `400 Bad Request`: Invalid settings values

---

## Models API

Manage AI model versions.

### Get Current Model

Get the currently active model version.

**Endpoint:** `GET /api/models/current`

**Response:** `200 OK`
```json
{
  "id": "model_v1_2_3",
  "version": "1.2.3",
  "name": "CodeAnalyzer v1.2.3",
  "description": "Improved accuracy for Python and JavaScript",
  "architecture": "Hybrid GNN + Transformer",
  "parameters_count": 125000000,
  "model_size_mb": 476.8,
  "accuracy": 0.952,
  "precision": 0.948,
  "recall": 0.956,
  "f1_score": 0.952,
  "false_positive_rate": 0.182,
  "is_active": true,
  "is_production": true,
  "created_at": "2024-01-10T08:00:00Z"
}
```

**Errors:**
- `404 Not Found`: No active model found

---

### List Model Versions

List all available model versions.

**Endpoint:** `GET /api/models/versions`

**Response:** `200 OK`
```json
[
  {
    "id": "model_v1_2_3",
    "version": "1.2.3",
    "name": "CodeAnalyzer v1.2.3",
    "description": "Improved accuracy for Python and JavaScript",
    "architecture": "Hybrid GNN + Transformer",
    "parameters_count": 125000000,
    "model_size_mb": 476.8,
    "accuracy": 0.952,
    "precision": 0.948,
    "recall": 0.956,
    "f1_score": 0.952,
    "false_positive_rate": 0.182,
    "is_active": true,
    "is_production": true,
    "created_at": "2024-01-10T08:00:00Z"
  },
  {
    "id": "model_v1_2_2",
    "version": "1.2.2",
    "name": "CodeAnalyzer v1.2.2",
    "accuracy": 0.948,
    "is_active": false,
    "is_production": false,
    "created_at": "2024-01-05T08:00:00Z"
  }
]
```

---

### Update Model

Switch to a different model version.

**Endpoint:** `POST /api/models/update`

**Request:**
```json
{
  "version_id": "model_v1_2_3"
}
```

**Response:** `200 OK`
```json
{
  "id": "model_v1_2_3",
  "version": "1.2.3",
  "name": "CodeAnalyzer v1.2.3",
  "is_active": true,
  "is_production": true,
  "created_at": "2024-01-10T08:00:00Z"
}
```

**Errors:**
- `404 Not Found`: Model version not found

---

### Rollback Model

Rollback to a previous model version.

**Endpoint:** `POST /api/models/rollback`

**Request:**
```json
{
  "version_id": "model_v1_2_2"
}
```

**Response:** `200 OK`
```json
{
  "id": "model_v1_2_2",
  "version": "1.2.2",
  "name": "CodeAnalyzer v1.2.2",
  "is_active": true,
  "is_production": false,
  "created_at": "2024-01-05T08:00:00Z"
}
```

**Errors:**
- `404 Not Found`: Model version not found
- `400 Bad Request`: Cannot rollback to currently active model

---

## Training API

Manage model training jobs.

### Start Training Job

Start a new model training job.

**Endpoint:** `POST /api/training/start`

**Request:**
```json
{
  "name": "Training Run 1",
  "dataset_config": {
    "sources": ["github", "cve", "static_analysis"],
    "target_size": 100000,
    "synthetic_ratio": 3.0
  },
  "model_config": {
    "embedding_dim": 256,
    "hidden_dim": 512,
    "num_gnn_layers": 4,
    "num_transformer_layers": 6
  },
  "training_config": {
    "epochs": 50,
    "batch_size": 32,
    "learning_rate": 0.0001,
    "early_stopping_patience": 10
  }
}
```

**Response:** `202 Accepted`
```json
{
  "job_id": "train_job_123abc",
  "status": "queued"
}
```

**Errors:**
- `500 Internal Server Error`: Failed to start training job

---

### List Training Jobs

List all training jobs with optional status filter.

**Endpoint:** `GET /api/training/jobs`

**Query Parameters:**
- `status_filter` (optional): Filter by status (queued, running, completed, failed, cancelled)

**Request:**
```http
GET /api/training/jobs?status_filter=running
```

**Response:** `200 OK`
```json
{
  "jobs": [
    {
      "job_id": "train_job_123abc",
      "name": "Training Run 1",
      "status": "running",
      "progress": 45,
      "current_epoch": 23,
      "total_epochs": 50,
      "started_at": "2024-01-15T10:00:00Z",
      "completed_at": null,
      "estimated_completion": "2024-01-15T12:00:00Z",
      "error_message": null,
      "metrics": {
        "train_loss": 0.234,
        "train_accuracy": 0.892,
        "val_loss": 0.267,
        "val_accuracy": 0.876
      },
      "checkpoint_path": "checkpoints/train_job_123abc_epoch_20.pt",
      "final_model_path": null
    }
  ]
}
```

---

### Get Training Job

Get detailed information about a specific training job.

**Endpoint:** `GET /api/training/jobs/{job_id}`

**Response:** `200 OK`
```json
{
  "job_id": "train_job_123abc",
  "name": "Training Run 1",
  "status": "running",
  "progress": 45,
  "current_epoch": 23,
  "total_epochs": 50,
  "started_at": "2024-01-15T10:00:00Z",
  "completed_at": null,
  "estimated_completion": "2024-01-15T12:00:00Z",
  "error_message": null,
  "metrics": {
    "train_loss": 0.234,
    "train_accuracy": 0.892,
    "val_loss": 0.267,
    "val_accuracy": 0.876,
    "learning_rate": 0.00008
  },
  "checkpoint_path": "checkpoints/train_job_123abc_epoch_20.pt",
  "final_model_path": null
}
```

**Errors:**
- `404 Not Found`: Training job not found

---

### Cancel Training Job

Cancel a running training job.

**Endpoint:** `POST /api/training/jobs/{job_id}/cancel`

**Response:** `200 OK`
```json
{
  "status": "cancelled"
}
```

**Errors:**
- `400 Bad Request`: Cannot cancel job (invalid state)
- `404 Not Found`: Training job not found

---

### Get Training Logs

Get training logs for a job.

**Endpoint:** `GET /api/training/jobs/{job_id}/logs`

**Query Parameters:**
- `lines` (optional): Number of log lines to return (default: 100)

**Request:**
```http
GET /api/training/jobs/train_job_123abc/logs?lines=50
```

**Response:** `200 OK`
```json
{
  "logs": [
    "2024-01-15 10:00:00 - INFO - Starting training...",
    "2024-01-15 10:00:05 - INFO - Epoch 1/50 - Loss: 0.456",
    "2024-01-15 10:01:00 - INFO - Epoch 2/50 - Loss: 0.398"
  ]
}
```

**Errors:**
- `404 Not Found`: Training job not found

---

### Get Training Metrics

Get complete metrics history for a training job.

**Endpoint:** `GET /api/training/jobs/{job_id}/metrics`

**Response:** `200 OK`
```json
{
  "metrics": [
    {
      "epoch": 1,
      "train_loss": 0.456,
      "train_accuracy": 0.823,
      "val_loss": 0.489,
      "val_accuracy": 0.812,
      "learning_rate": 0.0001,
      "timestamp": "2024-01-15T10:05:00Z"
    },
    {
      "epoch": 2,
      "train_loss": 0.398,
      "train_accuracy": 0.847,
      "val_loss": 0.421,
      "val_accuracy": 0.835,
      "learning_rate": 0.00009,
      "timestamp": "2024-01-15T10:10:00Z"
    }
  ]
}
```

**Errors:**
- `404 Not Found`: Training job not found

---

## Datasets API

Manage training datasets.

### Get Dataset Statistics

Get comprehensive statistics about the training dataset.

**Endpoint:** `GET /api/datasets/stats`

**Response:** `200 OK`
```json
{
  "statistics": {
    "total_examples": 50000,
    "total_errors": 75000,
    "examples_by_language": {
      "python": 20000,
      "javascript": 15000,
      "java": 15000
    },
    "errors_by_type": {
      "syntax_error": 25000,
      "semantic_error": 25000,
      "security_vulnerability": 25000
    },
    "errors_by_severity": {
      "critical": 10000,
      "high": 20000,
      "medium": 30000,
      "low": 15000
    },
    "synthetic_ratio": 0.75,
    "quality_score": 0.92,
    "last_updated": "2024-01-15T10:00:00Z"
  }
}
```

---

### Start Data Collection

Start a data collection job from specified sources.

**Endpoint:** `POST /api/datasets/collect`

**Request:**
```json
{
  "sources": ["github", "cve", "static_analysis"]
}
```

**Field Descriptions:**
- `sources` (optional): List of data sources to collect from. If null, collects from all sources.

**Response:** `202 Accepted`
```json
{
  "job_id": "job_123abc",
  "status": "running",
  "message": "Data collection started successfully"
}
```

---

### List Data Sources

List all available data sources with their status.

**Endpoint:** `GET /api/datasets/sources`

**Response:** `200 OK`
```json
{
  "sources": [
    {
      "name": "github",
      "type": "repository_mining",
      "status": "active",
      "description": "Mine GitHub repositories for bug fix commits",
      "samples_collected": 15000,
      "error_rate": 0.05
    },
    {
      "name": "cve",
      "type": "vulnerability_database",
      "status": "active",
      "description": "CVE database for security vulnerabilities",
      "samples_collected": 8000,
      "error_rate": 0.02
    },
    {
      "name": "static_analysis",
      "type": "tool_output",
      "status": "active",
      "description": "Static analysis tool outputs",
      "samples_collected": 27000,
      "error_rate": 0.01
    }
  ],
  "total": 3
}
```

---

### Validate Dataset

Validate the quality of the current training dataset.

**Endpoint:** `GET /api/datasets/validate`

**Response:** `200 OK`
```json
{
  "validation": {
    "is_valid": true,
    "total_samples": 50000,
    "samples_by_type": {
      "syntax_error": 15000,
      "semantic_error": 20000,
      "security_vulnerability": 15000
    },
    "validation_errors": [],
    "timestamp": "2024-01-15T10:00:00Z"
  }
}
```

**Validation Errors Example:**
```json
{
  "validation": {
    "is_valid": false,
    "total_samples": 800,
    "samples_by_type": {
      "syntax_error": 800
    },
    "validation_errors": [
      "Insufficient samples for error type 'semantic_error': 0 < 1000",
      "Insufficient samples for error type 'security_vulnerability': 0 < 1000"
    ],
    "timestamp": "2024-01-15T10:00:00Z"
  }
}
```

---

### Get Collection Job

Get the status of a data collection job.

**Endpoint:** `GET /api/datasets/jobs/{job_id}`

**Response:** `200 OK`
```json
{
  "id": "job_123abc",
  "status": "running",
  "sources": ["github", "cve"],
  "samples_collected": 5000,
  "started_at": "2024-01-15T10:00:00Z",
  "completed_at": null,
  "error_message": null
}
```

**Errors:**
- `404 Not Found`: Collection job not found

---

### List Collection Jobs

List all data collection jobs.

**Endpoint:** `GET /api/datasets/jobs`

**Response:** `200 OK`
```json
[
  {
    "id": "job_123abc",
    "status": "completed",
    "sources": ["github", "cve"],
    "samples_collected": 15000,
    "started_at": "2024-01-15T10:00:00Z",
    "completed_at": "2024-01-15T12:00:00Z",
    "error_message": null
  }
]
```

---

## Statistics API

Get dashboard and trend statistics.

### Get Dashboard Statistics

Get statistics for the dashboard overview.

**Endpoint:** `GET /api/stats/dashboard`

**Response:** `200 OK`
```json
{
  "total_projects": 150,
  "total_analyses": 287,
  "total_errors_found": 4325,
  "avg_accuracy": 0.952,
  "avg_false_positive_rate": 0.184,
  "recent_analyses": [
    {
      "id": "analysis_x9y8z7",
      "project_id": "proj_a1b2c3d4",
      "status": "completed",
      "started_at": "2024-01-15T10:35:00Z",
      "completed_at": "2024-01-15T10:37:00Z",
      "duration_seconds": 120,
      "progress": 100,
      "current_stage": "completed",
      "error_message": null
    }
  ]
}
```

---

### Get Trends

Get trend data for charts.

**Endpoint:** `GET /api/stats/trends`

**Query Parameters:**
- `days` (optional): Number of days to include (default: 30, min: 1, max: 365)

**Request:**
```http
GET /api/stats/trends?days=30
```

**Response:** `200 OK`
```json
{
  "error_trends": [
    {
      "date": "2024-01-01",
      "value": 125.0
    },
    {
      "date": "2024-01-02",
      "value": 142.0
    }
  ],
  "accuracy_trends": [
    {
      "date": "2024-01-01",
      "value": 0.948
    },
    {
      "date": "2024-01-02",
      "value": 0.952
    }
  ],
  "language_distribution": {
    "python": 65,
    "javascript": 48,
    "java": 22,
    "typescript": 15
  }
}
```

---

## WebSocket API

Real-time updates for training and analysis progress.

### Training Progress WebSocket

Connect to receive real-time training progress updates.

**Endpoint:** `ws://localhost:8000/ws/training/{job_id}`

**Message Format:**
```json
{
  "type": "progress",
  "data": {
    "epoch": 23,
    "progress": 45,
    "train_loss": 0.234,
    "train_accuracy": 0.892,
    "val_loss": 0.267,
    "val_accuracy": 0.876,
    "learning_rate": 0.00008,
    "time_remaining": 3600
  }
}
```

**Message Types:**
- `progress`: Training progress update
- `completed`: Training completed
- `failed`: Training failed
- `cancelled`: Training cancelled

**Example (JavaScript):**
```javascript
const ws = new WebSocket('ws://localhost:8000/ws/training/train_job_123abc');

ws.onmessage = (event) => {
  const update = JSON.parse(event.data);
  
  if (update.type === 'progress') {
    console.log(`Epoch ${update.data.epoch}: ${update.data.progress}%`);
    console.log(`Train Loss: ${update.data.train_loss}`);
  } else if (update.type === 'completed') {
    console.log('Training completed!');
  }
};

ws.onerror = (error) => {
  console.error('WebSocket error:', error);
};

ws.onclose = () => {
  console.log('WebSocket connection closed');
};
```

---

### Analysis Progress WebSocket

Connect to receive real-time analysis progress updates.

**Endpoint:** `ws://localhost:8000/ws/analysis/{analysis_id}`

**Message Format:**
```json
{
  "type": "progress",
  "data": {
    "progress": 45,
    "stage": "analyzing",
    "current_file": "src/main.py",
    "files_processed": 19,
    "total_files": 42
  }
}
```

**Message Types:**
- `progress`: Analysis progress update
- `completed`: Analysis completed
- `failed`: Analysis failed
- `cancelled`: Analysis cancelled

---

## Error Handling

All API errors follow a consistent format.

### Error Response Format

```json
{
  "detail": "Error message describing what went wrong"
}
```

### Common HTTP Status Codes

| Status Code | Meaning | When Used |
|-------------|---------|-----------|
| 200 OK | Success | Successful GET, PUT, PATCH requests |
| 201 Created | Resource created | Successful POST creating a resource |
| 202 Accepted | Request accepted | Async operations (analysis, training) |
| 204 No Content | Success, no content | Successful DELETE |
| 400 Bad Request | Invalid request | Validation errors, invalid parameters |
| 404 Not Found | Resource not found | Requested resource doesn't exist |
| 409 Conflict | Resource conflict | Duplicate resource, conflicting state |
| 422 Unprocessable Entity | Validation error | Request validation failed |
| 500 Internal Server Error | Server error | Unexpected server errors |
| 501 Not Implemented | Not implemented | Feature not available |

### Example Error Responses

**400 Bad Request:**
```json
{
  "detail": "confidence_threshold must be between 0 and 1"
}
```

**404 Not Found:**
```json
{
  "detail": "Project not found"
}
```

**409 Conflict:**
```json
{
  "detail": "Analysis already in progress for this project"
}
```

**422 Validation Error:**
```json
{
  "detail": [
    {
      "loc": ["body", "confidence_threshold"],
      "msg": "ensure this value is less than or equal to 1.0",
      "type": "value_error.number.not_le"
    }
  ]
}
```

---

## Rate Limiting

Currently not implemented. In production, implement rate limiting with:

**Headers:**
```
X-RateLimit-Limit: 1000
X-RateLimit-Remaining: 999
X-RateLimit-Reset: 1640000000
```

**429 Too Many Requests Response:**
```json
{
  "detail": "Rate limit exceeded. Try again in 3600 seconds."
}
```

---

## CORS Configuration

The API supports CORS for frontend integration. Configure allowed origins in production.

**Current Configuration:**
- Allowed Origins: `["http://localhost:3000"]`
- Allowed Methods: All
- Allowed Headers: All
- Credentials: Enabled

---

## Best Practices

### 1. Always Check Status Codes

Check HTTP status codes to handle success and error cases appropriately.

### 2. Use Pagination

When listing resources, use `skip` and `limit` parameters to paginate results.

### 3. Handle Async Operations

For async operations (analysis, training), poll the status endpoint or use WebSockets for real-time updates.

### 4. Set Appropriate Timeouts

Set reasonable timeouts for long-running operations like analysis and training.

### 5. Validate Input

Validate input data before sending to the API to avoid unnecessary errors.

### 6. Use Filters

Use query parameters to filter results and reduce response size.

---

## Code Examples

### Python Example

```python
import requests

# Base URL
BASE_URL = "http://localhost:8000/api"

# Upload project
with open("project.zip", "rb") as f:
    response = requests.post(
        f"{BASE_URL}/projects/upload",
        files={"file": f},
        params={"auto_delete": True}
    )
    project = response.json()
    print(f"Project uploaded: {project['id']}")

# Start analysis
response = requests.post(
    f"{BASE_URL}/analysis/start",
    params={"project_id": project["id"]},
    json={
        "confidence_threshold": 0.7,
        "max_analysis_time": 300
    }
)
analysis = response.json()
print(f"Analysis started: {analysis['id']}")

# Poll for status
import time
while True:
    response = requests.get(
        f"{BASE_URL}/analysis/{analysis['id']}/status"
    )
    status = response.json()
    print(f"Status: {status['status']} - Progress: {status['progress']}%")
    
    if status['status'] in ['completed', 'failed', 'cancelled']:
        break
    
    time.sleep(5)

# Get report
if status['status'] == 'completed':
    response = requests.get(
        f"{BASE_URL}/analysis/{analysis['id']}/report"
    )
    report = response.json()
    print(f"Total errors found: {report['total_errors_found']}")
```

### JavaScript Example

```javascript
const BASE_URL = 'http://localhost:8000/api';

// Upload project
async function uploadProject(file) {
  const formData = new FormData();
  formData.append('file', file);
  
  const response = await fetch(
    `${BASE_URL}/projects/upload?auto_delete=true`,
    {
      method: 'POST',
      body: formData
    }
  );
  
  return await response.json();
}

// Start analysis
async function startAnalysis(projectId) {
  const response = await fetch(
    `${BASE_URL}/analysis/start?project_id=${projectId}`,
    {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json'
      },
      body: JSON.stringify({
        confidence_threshold: 0.7,
        max_analysis_time: 300
      })
    }
  );
  
  return await response.json();
}

// Get analysis status
async function getAnalysisStatus(analysisId) {
  const response = await fetch(
    `${BASE_URL}/analysis/${analysisId}/status`
  );
  
  return await response.json();
}

// Usage
const file = document.getElementById('fileInput').files[0];
const project = await uploadProject(file);
console.log('Project uploaded:', project.id);

const analysis = await startAnalysis(project.id);
console.log('Analysis started:', analysis.id);

// Poll for status
const interval = setInterval(async () => {
  const status = await getAnalysisStatus(analysis.id);
  console.log(`Status: ${status.status} - Progress: ${status.progress}%`);
  
  if (['completed', 'failed', 'cancelled'].includes(status.status)) {
    clearInterval(interval);
  }
}, 5000);
```

---

## Changelog

### Version 1.0.0 (Current)
- Initial API release
- Projects management
- Analysis execution
- Report export (JSON, HTML, PDF)
- Settings management
- Model management
- Training jobs
- Dataset management
- Statistics and trends
- WebSocket support for real-time updates

---

## Support

For issues, questions, or feature requests:
- GitHub Issues: [repository-url]/issues
- Documentation: http://localhost:8000/docs
- Email: support@example.com
