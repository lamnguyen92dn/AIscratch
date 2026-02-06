# Getting Started with AI Code Analyzer

Welcome to AI Code Analyzer! This guide will help you get up and running quickly.

## What is AI Code Analyzer?

AI Code Analyzer is an intelligent code analysis tool that uses custom AI/ML models to detect potential bugs, assess code quality, and provide detailed reports on software projects. It combines rule-based detection (100% accuracy for syntax/type errors) with AI-based detection (for complex semantic issues) to provide comprehensive code analysis.

### Key Features

- **Multi-language Support**: Analyzes 10+ programming languages including Python, JavaScript, TypeScript, Java, C++, C#, Go, Rust, PHP, and Ruby
- **High Accuracy**: >95% accuracy for syntax/semantic errors with <25% false positive rate overall
- **Local-first AI**: Runs completely offline on your local machine with <8GB VRAM
- **Privacy-focused**: Your code never leaves your machine
- **Detailed Reports**: Get comprehensive reports with confidence scores, explanations, and fix suggestions
- **Professional UI**: Modern React-based web interface with real-time progress tracking

## Prerequisites

Before you begin, ensure you have the following installed:

### Backend Requirements
- **Python 3.10 or higher**
- **pip** (Python package manager)
- **PostgreSQL 14+** (for metadata storage)
- **Redis 6+** (for caching)
- **GPU with 8GB VRAM** (optional, but recommended for faster analysis)

### Frontend Requirements
- **Node.js 18+**
- **npm** or **yarn**

### System Requirements
- **RAM**: Minimum 8GB, recommended 16GB
- **Storage**: At least 10GB free space
- **OS**: Windows 10/11, macOS 10.15+, or Linux (Ubuntu 20.04+)

## Installation

### Step 1: Clone the Repository

```bash
git clone https://github.com/your-org/ai-code-analyzer.git
cd ai-code-analyzer
```

### Step 2: Setup Backend

1. **Create a Python virtual environment**:

```bash
cd backend
python -m venv venv

# On Windows
venv\Scripts\activate

# On macOS/Linux
source venv/bin/activate
```

2. **Install Python dependencies**:

```bash
pip install -r requirements.txt
```

3. **Setup PostgreSQL database**:

```bash
# Create database
createdb ai_code_analyzer

# Run migrations
alembic upgrade head
```

4. **Setup Redis** (if not already running):

```bash
# Using Docker (recommended)
docker run -d -p 6379:6379 redis:6-alpine

# Or install Redis locally
# Windows: Download from https://redis.io/download
# macOS: brew install redis
# Linux: sudo apt-get install redis-server
```

5. **Configure environment variables**:

Create a `.env` file in the `backend` directory:

```env
# Database
DATABASE_URL=postgresql://localhost/ai_code_analyzer

# Redis
REDIS_URL=redis://localhost:6379

# Security
SECRET_KEY=your-secret-key-here
ENCRYPTION_KEY=your-encryption-key-here

# Performance
MAX_VRAM_GB=8
USE_GPU=true
OFFLINE_MODE=true
```

6. **Start the backend server**:

```bash
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

The backend API will be available at `http://localhost:8000`

### Step 3: Setup Frontend

1. **Install Node.js dependencies**:

```bash
cd ../frontend
npm install
```

2. **Configure environment variables**:

Create a `.env` file in the `frontend` directory:

```env
VITE_API_BASE_URL=http://localhost:8000/api/v1
VITE_WS_BASE_URL=ws://localhost:8000/ws
```

3. **Start the development server**:

```bash
npm run dev
```

The frontend will be available at `http://localhost:3000`

## Quick Start: Your First Analysis

### Using the Web Interface

1. **Open your browser** and navigate to `http://localhost:3000`

2. **Upload a project**:
   - Click the "Upload Project" button on the dashboard
   - Select a ZIP file containing your code project (max 1GB)
   - Or click "Select Folder" to choose a local directory

3. **Configure analysis settings** (optional):
   - Set confidence threshold (default: 0.5)
   - Select specific languages to analyze
   - Choose analysis depth

4. **Start analysis**:
   - Click "Start Analysis"
   - Watch real-time progress in the progress modal
   - Analysis typically takes 10-30 seconds for projects <100MB

5. **View results**:
   - Once complete, you'll be redirected to the Analysis Report page
   - Review detected errors grouped by severity
   - Filter by confidence score, error type, or file
   - Export reports in JSON, HTML, or PDF format

### Using the API

You can also interact with the system programmatically:

```bash
# Upload a project
curl -X POST http://localhost:8000/api/v1/projects/upload \
  -F "file=@/path/to/project.zip"

# Response: {"project_id": "proj_123abc", "status": "uploaded"}

# Start analysis
curl -X POST http://localhost:8000/api/v1/analysis/start \
  -H "Content-Type: application/json" \
  -d '{"project_id": "proj_123abc", "confidence_threshold": 0.7}'

# Response: {"analysis_id": "analysis_456def", "status": "queued"}

# Get analysis status
curl http://localhost:8000/api/v1/analysis/analysis_456def/status

# Get report
curl http://localhost:8000/api/v1/analysis/analysis_456def/report
```

## Understanding Your First Report

After your first analysis completes, you'll see a report with several sections:

### 1. Summary Cards
- **Critical**: Issues that could cause crashes or security vulnerabilities
- **High**: Performance problems or memory leaks
- **Medium**: Code complexity or maintainability issues
- **Low**: Style violations or minor improvements

### 2. Error List
Each error includes:
- **Type**: The category of error (syntax, semantic, security, etc.)
- **Severity**: Critical, High, Medium, or Low
- **Confidence Score**: 0.0 to 1.0 (higher is more confident)
- **Location**: File path, line number, and column
- **Message**: Brief description of the issue
- **Explanation**: Detailed explanation of why this is an issue
- **Suggestion**: Recommended fix (when available)

### 3. Quality Metrics
- **Error Density**: Errors per 1000 lines of code
- **Complexity Score**: Overall code complexity
- **Maintainability Index**: How easy the code is to maintain

### 4. Confidence Scores

The system provides confidence scores for each detected error:

- **1.0 (100%)**: Rule-based detection (syntax errors, type errors) - guaranteed accurate
- **0.8-0.99**: High confidence AI detection - very likely accurate
- **0.5-0.79**: Medium confidence - should be reviewed
- **<0.5**: Low confidence - may be false positive (filtered by default)

## Next Steps

Now that you have the system running:

1. **Read the [User Manual](USER_MANUAL.md)** for detailed feature documentation
2. **Check the [FAQ](FAQ.md)** for common questions and troubleshooting
3. **Explore the [API Documentation](../backend/API_DOCUMENTATION.md)** for programmatic access
4. **Configure settings** to customize the analysis for your needs

## Getting Help

If you encounter any issues:

1. Check the [FAQ](FAQ.md) for common problems
2. Review the [Troubleshooting Guide](USER_MANUAL.md#troubleshooting)
3. Check the logs:
   - Backend logs: `backend/logs/app.log`
   - Frontend console: Browser Developer Tools
4. Open an issue on GitHub with:
   - System information (OS, Python version, Node version)
   - Error messages or logs
   - Steps to reproduce the issue

## What's Next?

- **[User Manual](USER_MANUAL.md)**: Comprehensive guide to all features
- **[FAQ](FAQ.md)**: Frequently asked questions
- **[API Documentation](../backend/API_DOCUMENTATION.md)**: REST API reference
- **[Configuration Guide](USER_MANUAL.md#configuration)**: Customize settings
- **[Training Guide](USER_MANUAL.md#model-training)**: Train custom models

Welcome to AI Code Analyzer! Happy analyzing! 🚀
