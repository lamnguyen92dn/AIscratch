# AI Code Analyzer - User Manual

## Table of Contents

1. [Introduction](#introduction)
2. [Dashboard](#dashboard)
3. [Project Management](#project-management)
4. [Running Analysis](#running-analysis)
5. [Understanding Reports](#understanding-reports)
6. [Settings & Configuration](#settings--configuration)
7. [Model Management](#model-management)
8. [Model Training](#model-training)
9. [Analysis History](#analysis-history)
10. [Export & Sharing](#export--sharing)
11. [Advanced Features](#advanced-features)
12. [Troubleshooting](#troubleshooting)

---

## Introduction

AI Code Analyzer is a comprehensive code analysis platform that combines rule-based detection with AI-powered analysis to identify bugs, security vulnerabilities, performance issues, and code quality problems across multiple programming languages.

### System Architecture

The system uses a **hybrid detection approach**:

- **Rule-based Detectors** (100% accuracy):
  - Syntax errors (using native compilers/parsers)
  - Type errors (using static type checkers)
  - Undefined variables (using scope analysis)
  - Import errors

- **AI-based Detectors** (>90% accuracy):
  - Semantic errors
  - Security vulnerabilities
  - Performance issues
  - Code smells
  - Logic errors

### Supported Languages

- Python
- JavaScript
- TypeScript
- Java
- C++
- C#
- Go
- Rust
- PHP
- Ruby

---

## Dashboard

The Dashboard is your central hub for monitoring analysis activity and system health.

### Overview Cards

**Total Projects**: Number of projects uploaded and analyzed
**Errors Found**: Total errors detected across all analyses
**Avg Accuracy**: Average detection accuracy across all error types
**FPR**: False Positive Rate estimate

### Quick Actions

- **Upload Project**: Upload a ZIP file for analysis
- **Select Folder**: Choose a local directory to analyze
- **View History**: See all past analyses
- **Settings**: Configure system preferences

### Recent Analysis

View your most recent analysis results with:
- Project name
- Analysis timestamp
- Error count by severity
- Quick link to full report

### Charts

**Error Trend Chart**: Visualize error detection over time
**Language Distribution**: See which languages you analyze most

---

## Project Management

### Uploading Projects

#### Via ZIP File

1. Click **"Upload Project"** button
2. Select a ZIP file (max 1GB)
3. Wait for upload to complete
4. Project appears in your project list

**Supported ZIP formats**: `.zip`, `.tar.gz`, `.tar.bz2`

**What gets analyzed**:
- All code files in supported languages
- Configuration files (for context)
- Build files (for dependency analysis)

**What gets ignored**:
- Binary files
- Media files (images, videos)
- Large data files
- `node_modules`, `venv`, `.git` directories

#### Via Folder Selection

1. Click **"Select Folder"** button
2. Choose a directory on your local machine
3. System scans and loads all code files
4. Project appears in your project list

### Project List

Each project card shows:
- **Project name**
- **Size** (in MB)
- **File count**
- **Languages detected**
- **Last analyzed** timestamp
- **Status** (uploaded, analyzing, completed, failed)

### Project Actions

- **Analyze**: Start a new analysis
- **View Report**: See the latest analysis report
- **Re-analyze**: Run analysis again with different settings
- **Delete**: Remove project and all associated data

### Filtering & Search

**Filter by**:
- Language (Python, JavaScript, etc.)
- Status (uploaded, analyzing, completed)
- Date range

**Search**: Type project name or path to find specific projects

---

## Running Analysis

### Starting an Analysis

1. **Select a project** from the Project Management page
2. Click **"Analyze"** button
3. **Configure settings** (optional):
   - Confidence threshold (0.0 - 1.0)
   - Specific languages to analyze
   - Maximum analysis time
   - Enable/disable specific detector types

4. Click **"Start Analysis"**

### Real-time Progress Tracking

During analysis, you'll see:

**Progress Bar**: Overall completion percentage

**Current Stage**:
- Loading project files
- Parsing code
- Running rule-based detection
- Running AI-based detection
- Classifying severity
- Generating report

**Current File**: Which file is being analyzed

**Estimated Time Remaining**: Based on project size and system performance

**Cancel Button**: Stop analysis at any time

### Analysis Performance

**Expected Times** (for reference):
- Small project (<10MB, <100 files): 5-10 seconds
- Medium project (10-50MB, 100-500 files): 10-20 seconds
- Large project (50-100MB, 500-1000 files): 20-30 seconds
- Very large project (>100MB): May take longer or require chunking

**Performance Factors**:
- Project size and file count
- Code complexity
- GPU availability (8x faster with GPU)
- System resources (RAM, CPU)

---

## Understanding Reports

### Report Header

**Project Information**:
- Project name
- Analysis timestamp
- Duration (in seconds)
- Total files analyzed
- Total lines of code

**Actions**:
- Export PDF
- Export JSON
- Export HTML
- Share report
- Re-analyze

### Summary Cards

**Critical Errors** (Red):
- Null pointer dereferences
- Buffer overflows
- Infinite loops
- SQL injection vulnerabilities
- XSS vulnerabilities
- Hardcoded credentials

**High Severity** (Orange):
- Memory leaks
- Performance issues (O(n²) in main loops)
- Unhandled exceptions
- Race conditions (potential)

**Medium Severity** (Yellow):
- High cyclomatic complexity (>15)
- Long functions (>50 lines)
- Code duplication
- Missing error handling

**Low Severity** (Blue):
- Naming convention violations
- Formatting issues
- Missing documentation
- Minor code smells

### Error List Tab

Each error entry shows:

**Error Header**:
- Error type icon and name
- Severity badge
- Confidence score (0.0 - 1.0)

**Location**:
- File path (clickable)
- Line number and column
- Code snippet with highlighting

**Details**:
- **Message**: Brief description
- **Explanation**: Why this is an issue
- **Suggestion**: How to fix it (when available)
- **Detection Method**: Rule-based or AI-based

**Actions**:
- Mark as false positive
- Provide feedback (1-5 stars)
- Copy error details
- Jump to file location

### Filtering Errors

**Filter by Severity**:
- Show only Critical
- Show High and above
- Show Medium and above
- Show all

**Filter by Confidence**:
- High confidence (>0.8)
- Medium confidence (0.5-0.8)
- All errors

**Filter by Type**:
- Syntax errors
- Semantic errors
- Security vulnerabilities
- Performance issues
- Code smells

**Filter by File**:
- Select specific files or directories

**Search**: Find errors by keyword in message or explanation

### Quality Metrics Tab

**Code Metrics**:
- Total lines of code
- Total files
- Average file size
- Largest file

**Error Metrics**:
- Error density (errors per 1000 lines)
- Errors by type (pie chart)
- Errors by severity (bar chart)
- Errors by file (heatmap)

**Complexity Metrics**:
- Average cyclomatic complexity
- Maximum cyclomatic complexity
- Functions with high complexity

**Maintainability**:
- Maintainability index (0-100)
- Code duplication percentage
- Documentation coverage

### File Analysis Tab

**File List** with:
- File path
- Language
- Lines of code
- Error count
- Complexity score
- Status (clean, warnings, errors)

**File Details** (click to expand):
- Errors in this file
- Complexity breakdown
- Dependencies
- Code metrics

### Timeline Tab

**Analysis Timeline** showing:
- Project loaded (timestamp)
- Parsing started
- Parsing completed (X files)
- Rule-based detection started
- Rule-based detection completed (X errors found)
- AI-based detection started
- AI-based detection completed (X errors found)
- Severity classification completed
- Report generated
- Analysis completed

---

## Settings & Configuration

### General Settings

**Default Language**: Primary programming language for your projects

**Auto-delete Projects**: Automatically delete project data after analysis
- Never
- After 7 days
- After 30 days
- Immediately after analysis

**Theme**: Light or Dark mode

**Notifications**: Enable/disable desktop notifications

### Analysis Settings

**Confidence Threshold** (0.0 - 1.0):
- Default: 0.5
- Higher values = fewer false positives, may miss some issues
- Lower values = more detections, may include false positives

**Max Analysis Time** (seconds):
- Default: 300 (5 minutes)
- Set timeout for very large projects

**Enable Detectors**:
- ☑ Syntax errors (rule-based)
- ☑ Type errors (rule-based)
- ☑ Semantic errors (AI-based)
- ☑ Security vulnerabilities (AI-based)
- ☑ Performance issues (AI-based)
- ☑ Code smells (AI-based)

**Language-specific Settings**:
- Python: Enable mypy type checking
- JavaScript: Enable ESLint integration
- TypeScript: Enable tsc type checking

### Performance Settings

**Use GPU**: Enable GPU acceleration if available
- Requires NVIDIA GPU with CUDA support
- Minimum 4GB VRAM, recommended 8GB

**Max VRAM Usage** (GB):
- Default: 8GB
- Adjust based on your GPU capacity

**CPU Fallback**: Automatically use CPU if GPU unavailable

**Cache Settings**:
- Enable result caching
- Cache expiration (hours)
- Clear cache

**Batch Size**: Number of files to process simultaneously
- Auto (recommended)
- Custom (1-100)

### Privacy & Security Settings

**Offline Mode**: Run completely offline
- ☑ Enabled (default)
- No external network connections
- All processing happens locally

**Encrypt Data**: Encrypt code data during processing
- ☑ Enabled (default)
- AES-256 encryption

**Audit Logging**: Log all data access operations
- ☑ Enabled (default)
- Logs stored in `backend/logs/audit.log`

**Data Retention**:
- Keep analysis results: 30 days (default)
- Keep project files: Until manually deleted
- Keep training data: Indefinitely (for model improvement)

---

## Model Management

### Current Model Information

**Model Version**: e.g., v1.2.3

**Architecture**: Hybrid GNN + Transformer

**Training Date**: When the model was last trained

**Performance Metrics**:
- Accuracy: >95% (syntax/semantic)
- False Positive Rate: <25%
- VRAM Usage: <8GB
- Inference Time: ~30s per 100MB

### Model Versions

**Version History** showing:
- Version number
- Training date
- Performance metrics
- Status (active, archived)

**Actions**:
- **Activate**: Switch to this model version
- **Compare**: Compare with other versions
- **Download**: Export model weights
- **Delete**: Remove old versions

### Model Comparison

Compare multiple model versions side-by-side:

**Metrics Compared**:
- Accuracy by error type
- False Positive Rate
- VRAM usage
- Inference speed
- Training dataset size

**Visual Comparison**:
- Radar chart showing all metrics
- Bar charts for specific comparisons
- Performance trends over versions

### Updating Models

**Automatic Updates**:
- Check for updates: Daily/Weekly/Monthly
- Auto-install updates: Yes/No
- Notify before updating: Yes/No

**Manual Update**:
1. Click **"Check for Updates"**
2. Review new model performance
3. Click **"Update Model"**
4. System downloads and validates new model
5. Old model archived automatically

### Rollback

If a new model performs poorly:

1. Go to **Model Configuration** page
2. Click **"Version History"**
3. Select previous version
4. Click **"Rollback"**
5. System restores previous model
6. All analyses use the restored model

---

## Model Training

### Training Dashboard

The Training Dashboard allows you to train custom models on your own data.

**Active Training Jobs**: Currently running training sessions

**Training History**: Past training jobs with results

**Dataset Management**: View and manage training datasets

### Starting a New Training Job

1. Click **"Start New Training"** button

2. **Configure Dataset**:
   - Select data sources (GitHub, CVE, Static Analysis)
   - Set minimum samples per error type (default: 1000)
   - Enable synthetic data generation
   - Set real:synthetic ratio (default: 1:3)

3. **Configure Model**:
   - Model architecture (GNN + Transformer)
   - Hidden dimensions
   - Number of layers
   - Dropout rate

4. **Configure Training**:
   - Number of epochs (default: 50)
   - Batch size (default: 32)
   - Learning rate (default: 0.001)
   - Optimizer (AdamW recommended)
   - Learning rate schedule (Cosine with warmup)
   - Early stopping patience (default: 10)

5. **Validation Settings**:
   - Validation split (default: 15%)
   - Test split (default: 10%)
   - Minimum accuracy improvement (default: 2%)

6. Click **"Start Training"**

### Monitoring Training Progress

**Real-time Metrics**:
- Current epoch / Total epochs
- Progress percentage
- Train loss
- Train accuracy
- Validation loss
- Validation accuracy
- Learning rate
- Time remaining

**Training Curves**:
- Loss curve (train vs validation)
- Accuracy curve (train vs validation)
- Learning rate schedule

**Live Logs**:
- Epoch completion messages
- Checkpoint saves
- Validation results
- Warnings and errors

### Training Job Actions

**Pause**: Temporarily pause training
**Resume**: Continue paused training
**Cancel**: Stop training and discard progress
**Save Checkpoint**: Manually save current state

### Training Completion

When training completes:

**Performance Report**:
- Final accuracy by error type
- False Positive Rate
- Comparison with previous model
- Recommendation (deploy or discard)

**Actions**:
- **Deploy Model**: Make this the active model
- **Archive**: Save for later comparison
- **Discard**: Delete training results

### Dataset Management

**Dataset Statistics**:
- Total samples
- Samples by error type
- Samples by language
- Samples by source
- Quality score

**Data Sources**:
- GitHub repositories
- CVE database
- Static analysis tools
- Academic datasets
- User feedback

**Data Collection**:
- **Collect New Data**: Trigger data collection from all sources
- **Validate Dataset**: Run quality checks
- **Balance Dataset**: Ensure even distribution

**Data Quality Metrics**:
- Inter-annotator agreement
- Tool agreement threshold
- Synthetic data ratio
- Validation pass rate

---

## Analysis History

### Timeline View

**Chronological List** of all analyses:
- Project name
- Analysis date and time
- Duration
- Error count by severity
- Status (completed, failed, cancelled)

### History Actions

**View Report**: Open the full analysis report

**Compare**: Compare two analyses side-by-side

**Re-analyze**: Run analysis again with same settings

**Export**: Download analysis data

**Delete**: Remove from history

### Filtering History

**Filter by**:
- Date range (last 7 days, last 30 days, custom)
- Project
- Status
- Error count range

**Sort by**:
- Date (newest/oldest)
- Duration (fastest/slowest)
- Error count (most/least)

### Comparison View

Compare two analyses to see:
- New errors introduced
- Errors fixed
- Error count changes by type
- Quality metric improvements/regressions

---

## Export & Sharing

### Export Formats

**JSON Export**:
- Machine-readable format
- Complete analysis data
- Suitable for CI/CD integration
- Can be imported into other tools

**HTML Export**:
- Self-contained HTML file
- Interactive report
- Can be viewed in any browser
- Includes charts and filtering

**PDF Export**:
- Professional report format
- Suitable for documentation
- Includes summary and details
- Customizable template

### Export Options

**Include**:
- ☑ Summary statistics
- ☑ Error list
- ☑ Code snippets
- ☑ Quality metrics
- ☑ Charts and visualizations
- ☐ Full source code

**Filter Before Export**:
- Minimum confidence score
- Severity levels to include
- Specific error types

### Sharing Reports

**Generate Share Link**:
1. Click **"Share"** button on report
2. Set expiration (24 hours, 7 days, 30 days, never)
3. Set password protection (optional)
4. Copy share link

**Share Link Features**:
- View-only access
- No download of source code
- Expires automatically
- Can be revoked anytime

---

## Advanced Features

### API Integration

Use the REST API for programmatic access:

```bash
# Get API documentation
curl http://localhost:8000/docs

# Upload project
curl -X POST http://localhost:8000/api/v1/projects/upload \
  -F "file=@project.zip"

# Start analysis
curl -X POST http://localhost:8000/api/v1/analysis/start \
  -H "Content-Type: application/json" \
  -d '{"project_id": "proj_123", "confidence_threshold": 0.7}'

# Get report
curl http://localhost:8000/api/v1/analysis/{id}/report
```

See [API Documentation](../backend/API_DOCUMENTATION.md) for complete reference.

### WebSocket for Real-time Updates

Connect to WebSocket for live progress updates:

```javascript
const ws = new WebSocket('ws://localhost:8000/ws/analysis/{analysis_id}')

ws.onmessage = (event) => {
  const update = JSON.parse(event.data)
  console.log('Progress:', update.progress)
  console.log('Stage:', update.stage)
  console.log('Current file:', update.current_file)
}
```

### CI/CD Integration

**GitHub Actions Example**:

```yaml
name: Code Analysis

on: [push, pull_request]

jobs:
  analyze:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v3
      
      - name: Run AI Code Analyzer
        run: |
          curl -X POST http://analyzer.local/api/v1/projects/upload \
            -F "file=@project.zip" \
            -o project.json
          
          PROJECT_ID=$(jq -r '.project_id' project.json)
          
          curl -X POST http://analyzer.local/api/v1/analysis/start \
            -H "Content-Type: application/json" \
            -d "{\"project_id\": \"$PROJECT_ID\"}" \
            -o analysis.json
          
          ANALYSIS_ID=$(jq -r '.analysis_id' analysis.json)
          
          # Wait for completion
          while true; do
            STATUS=$(curl http://analyzer.local/api/v1/analysis/$ANALYSIS_ID/status | jq -r '.status')
            if [ "$STATUS" = "completed" ]; then
              break
            fi
            sleep 5
          done
          
          # Get report
          curl http://analyzer.local/api/v1/analysis/$ANALYSIS_ID/report \
            -o report.json
          
          # Fail if critical errors found
          CRITICAL=$(jq '.summary.critical' report.json)
          if [ "$CRITICAL" -gt 0 ]; then
            echo "Critical errors found!"
            exit 1
          fi
```

### Custom Rules

Add custom detection rules:

1. Create a rule file in `backend/src/detectors/custom/`
2. Implement the `CustomDetector` interface
3. Register the detector in configuration
4. Restart the backend

Example custom rule:

```python
from src.detectors.base import BaseDetector

class CustomSecurityDetector(BaseDetector):
    def detect(self, ast, code, language):
        errors = []
        
        # Custom detection logic
        if 'eval(' in code:
            errors.append(DetectedError(
                type='security_vulnerability',
                severity='critical',
                confidence=1.0,
                message='Use of eval() is dangerous',
                location=self.find_location(code, 'eval(')
            ))
        
        return errors
```

### Batch Analysis

Analyze multiple projects at once:

```bash
# Create batch file (batch.json)
{
  "projects": [
    {"path": "/path/to/project1"},
    {"path": "/path/to/project2"},
    {"path": "/path/to/project3"}
  ],
  "settings": {
    "confidence_threshold": 0.7
  }
}

# Run batch analysis
curl -X POST http://localhost:8000/api/v1/analysis/batch \
  -H "Content-Type: application/json" \
  -d @batch.json
```

---

## Troubleshooting

### Common Issues

#### 1. Backend Won't Start

**Symptoms**: Error when running `uvicorn main:app`

**Solutions**:
- Check Python version: `python --version` (must be 3.10+)
- Verify all dependencies installed: `pip install -r requirements.txt`
- Check PostgreSQL is running: `pg_isready`
- Check Redis is running: `redis-cli ping`
- Review logs: `backend/logs/app.log`

#### 2. Frontend Won't Start

**Symptoms**: Error when running `npm run dev`

**Solutions**:
- Check Node version: `node --version` (must be 18+)
- Delete `node_modules` and reinstall: `rm -rf node_modules && npm install`
- Check backend is running: `curl http://localhost:8000/health`
- Clear browser cache
- Check console for errors (F12 in browser)

#### 3. Analysis Takes Too Long

**Symptoms**: Analysis doesn't complete or takes >5 minutes

**Solutions**:
- Check project size (should be <1GB)
- Enable GPU acceleration in settings
- Increase max analysis time in settings
- Check system resources (RAM, CPU usage)
- Try analyzing a smaller subset first
- Review logs for bottlenecks

#### 4. High False Positive Rate

**Symptoms**: Many errors that aren't actually problems

**Solutions**:
- Increase confidence threshold (Settings → Analysis → Confidence Threshold)
- Filter by confidence score in report (show only >0.8)
- Provide feedback on false positives (helps improve model)
- Check if model needs updating
- Consider training custom model on your codebase

#### 5. GPU Not Detected

**Symptoms**: Analysis uses CPU even though GPU is available

**Solutions**:
- Check CUDA installation: `nvidia-smi`
- Verify PyTorch CUDA support: `python -c "import torch; print(torch.cuda.is_available())"`
- Install CUDA-enabled PyTorch: `pip install torch --index-url https://download.pytorch.org/whl/cu118`
- Enable GPU in settings
- Check VRAM availability (need at least 4GB free)

#### 6. Out of Memory Errors

**Symptoms**: Analysis crashes with memory error

**Solutions**:
- Reduce batch size in settings
- Enable CPU fallback mode
- Reduce max VRAM usage setting
- Close other applications
- Analyze smaller projects or split into chunks
- Increase system RAM if possible

#### 7. Database Connection Errors

**Symptoms**: "Could not connect to database" error

**Solutions**:
- Check PostgreSQL is running: `pg_isready`
- Verify database exists: `psql -l | grep ai_code_analyzer`
- Check connection string in `.env` file
- Verify database credentials
- Check firewall settings
- Review PostgreSQL logs

#### 8. WebSocket Connection Failed

**Symptoms**: Real-time progress not updating

**Solutions**:
- Check backend WebSocket endpoint: `ws://localhost:8000/ws`
- Verify firewall allows WebSocket connections
- Check browser console for errors
- Try different browser
- Disable browser extensions that might block WebSockets

### Performance Optimization

**For Faster Analysis**:
1. Use GPU acceleration
2. Enable result caching
3. Increase batch size (if you have enough RAM)
4. Use SSD for project storage
5. Close unnecessary applications
6. Analyze only changed files (incremental analysis)

**For Lower Memory Usage**:
1. Reduce batch size
2. Enable CPU fallback
3. Reduce max VRAM setting
4. Disable caching
5. Analyze smaller projects
6. Use model quantization (INT8 instead of FP32)

### Getting More Help

**Log Files**:
- Backend: `backend/logs/app.log`
- Backend errors: `backend/logs/error.log`
- Audit log: `backend/logs/audit.log`
- Training logs: `backend/logs/training.log`

**Debug Mode**:
Enable debug logging in `.env`:
```env
LOG_LEVEL=DEBUG
```

**System Information**:
Collect system info for bug reports:
```bash
# Backend info
python --version
pip list | grep torch
nvidia-smi  # if using GPU

# Frontend info
node --version
npm --version

# System info
uname -a  # Linux/macOS
systeminfo  # Windows
```

**Support Channels**:
- GitHub Issues: Report bugs and feature requests
- Documentation: Check latest docs online
- Community Forum: Ask questions and share tips
- Email Support: support@ai-code-analyzer.com

---

## Keyboard Shortcuts

**Global**:
- `Ctrl/Cmd + K`: Quick search
- `Ctrl/Cmd + ,`: Open settings
- `Ctrl/Cmd + H`: View history
- `Ctrl/Cmd + N`: New analysis

**Report View**:
- `Ctrl/Cmd + F`: Filter errors
- `Ctrl/Cmd + E`: Export report
- `Ctrl/Cmd + S`: Share report
- `Arrow Up/Down`: Navigate errors

**Dashboard**:
- `Ctrl/Cmd + U`: Upload project
- `Ctrl/Cmd + R`: Refresh data

---

## Best Practices

### For Accurate Results

1. **Keep code well-structured**: Better structure = better analysis
2. **Use type hints** (Python) or **TypeScript**: Improves type error detection
3. **Include configuration files**: Helps understand project context
4. **Provide complete projects**: Partial code may miss dependencies
5. **Review high-confidence errors first**: Start with confidence >0.8

### For Better Performance

1. **Analyze incrementally**: Only analyze changed files when possible
2. **Use appropriate confidence threshold**: Higher threshold = faster analysis
3. **Enable GPU**: 8x faster than CPU-only
4. **Cache results**: Avoid re-analyzing unchanged code
5. **Batch similar projects**: More efficient than one-by-one

### For Model Improvement

1. **Provide feedback**: Rate error accuracy (1-5 stars)
2. **Mark false positives**: Helps model learn
3. **Train on your codebase**: Custom models perform better
4. **Update regularly**: New models have better accuracy
5. **Share anonymized data**: Helps improve the system (optional)

---

## Glossary

**AST (Abstract Syntax Tree)**: Tree representation of code structure

**Confidence Score**: Probability (0-1) that a detected error is real

**False Positive**: Error reported that isn't actually an error

**False Positive Rate (FPR)**: Percentage of reported errors that are false positives

**Hybrid Detection**: Combination of rule-based and AI-based detection

**Inference**: Running the AI model to detect errors

**Rule-based Detection**: Detection using deterministic rules (100% accurate)

**AI-based Detection**: Detection using machine learning (>90% accurate)

**Severity**: Importance level of an error (Critical, High, Medium, Low)

**VRAM**: Video RAM (GPU memory)

**Quantization**: Reducing model precision (FP32 → INT8) to save memory

**Cyclomatic Complexity**: Measure of code complexity based on decision points

**Error Density**: Number of errors per 1000 lines of code

**Maintainability Index**: Score (0-100) indicating how easy code is to maintain

---

## Appendix

### Error Type Reference

| Error Type | Description | Severity | Detection Method |
|------------|-------------|----------|------------------|
| Syntax Error | Invalid code syntax | Critical | Rule-based (100%) |
| Type Error | Type mismatch | Critical | Rule-based (100%) |
| Undefined Variable | Variable used before definition | Critical | Rule-based (100%) |
| Null Pointer | Potential null dereference | Critical | AI-based (>90%) |
| SQL Injection | SQL injection vulnerability | Critical | AI-based (>90%) |
| XSS | Cross-site scripting vulnerability | Critical | AI-based (>90%) |
| Memory Leak | Memory not freed | High | AI-based (>85%) |
| Performance Issue | Inefficient algorithm | High | AI-based (>80%) |
| High Complexity | Cyclomatic complexity >15 | Medium | Rule-based (100%) |
| Long Function | Function >50 lines | Medium | Rule-based (100%) |
| Code Smell | Maintainability issue | Low | AI-based (>70%) |
| Style Violation | Formatting/naming issue | Low | Rule-based (100%) |

### Configuration File Reference

**Backend `.env` file**:
```env
# Database
DATABASE_URL=postgresql://localhost/ai_code_analyzer
REDIS_URL=redis://localhost:6379

# Security
SECRET_KEY=your-secret-key
ENCRYPTION_KEY=your-encryption-key

# Performance
MAX_VRAM_GB=8
USE_GPU=true
BATCH_SIZE=32

# Privacy
OFFLINE_MODE=true
ENCRYPT_DATA=true
AUTO_DELETE_DAYS=30

# Logging
LOG_LEVEL=INFO
LOG_FILE=logs/app.log

# Model
MODEL_VERSION=latest
CONFIDENCE_THRESHOLD=0.5
```

**Frontend `.env` file**:
```env
VITE_API_BASE_URL=http://localhost:8000/api/v1
VITE_WS_BASE_URL=ws://localhost:8000/ws
VITE_ENABLE_ANALYTICS=false
```

---

**Version**: 1.0.0  
**Last Updated**: 2024  
**For Support**: support@ai-code-analyzer.com
