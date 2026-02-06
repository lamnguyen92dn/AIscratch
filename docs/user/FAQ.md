# AI Code Analyzer - Frequently Asked Questions (FAQ)

## Table of Contents

1. [General Questions](#general-questions)
2. [Installation & Setup](#installation--setup)
3. [Usage & Features](#usage--features)
4. [Performance & Optimization](#performance--optimization)
5. [Accuracy & Results](#accuracy--results)
6. [Privacy & Security](#privacy--security)
7. [Model Training](#model-training)
8. [Troubleshooting](#troubleshooting)
9. [Integration & API](#integration--api)
10. [Pricing & Licensing](#pricing--licensing)

---

## General Questions

### What is AI Code Analyzer?

AI Code Analyzer is an intelligent code analysis tool that uses a hybrid approach combining rule-based detection (100% accuracy for syntax/type errors) with AI-powered analysis (>90% accuracy for semantic issues) to identify bugs, security vulnerabilities, performance problems, and code quality issues across 10+ programming languages.

### How is this different from other code analyzers?

**Key Differences**:
- **Hybrid Approach**: Combines 100% accurate rule-based detection with AI-based detection
- **Local-first**: Runs completely offline on your machine
- **Privacy-focused**: Your code never leaves your computer
- **Custom AI Model**: Built from scratch, optimized for code analysis
- **Low Resource Usage**: Runs with <8GB VRAM
- **Multi-language**: Supports 10+ languages with one tool
- **Confidence Scores**: Every error includes a confidence score
- **Continuous Learning**: Model improves over time with feedback

### Which programming languages are supported?

**Fully Supported** (with both rule-based and AI-based detection):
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

**Planned Support**:
- Kotlin
- Swift
- Scala
- R

### Is this tool free?

The core tool is open-source and free to use. Enterprise features (team collaboration, advanced reporting, priority support) may require a license. Check the LICENSE file for details.

### Can I use this in commercial projects?

Yes! The tool is designed for both personal and commercial use. Check the license terms for specific details about redistribution and modifications.

### Does this replace manual code review?

No, it complements manual code review. The tool excels at finding common bugs, security issues, and code quality problems, but human reviewers are still essential for:
- Business logic validation
- Architecture decisions
- User experience considerations
- Context-specific requirements

---

## Installation & Setup

### What are the minimum system requirements?

**Minimum**:
- CPU: 4 cores
- RAM: 8GB
- Storage: 10GB free space
- OS: Windows 10, macOS 10.15, or Linux (Ubuntu 20.04+)

**Recommended**:
- CPU: 8+ cores
- RAM: 16GB
- GPU: NVIDIA GPU with 8GB VRAM
- Storage: 20GB free space (SSD preferred)
- OS: Latest version

### Do I need a GPU?

No, but it's highly recommended. The system works in CPU-only mode but is 8x slower. With a GPU:
- Small projects: 5-10 seconds
- Large projects: 20-30 seconds

Without GPU:
- Small projects: 40-80 seconds
- Large projects: 2-4 minutes

### What GPU is recommended?

**Recommended GPUs** (8GB+ VRAM):
- NVIDIA RTX 3070 or better
- NVIDIA RTX 4060 or better
- NVIDIA Tesla T4 or better
- NVIDIA A10 or better

**Minimum GPU** (4GB VRAM):
- NVIDIA GTX 1650
- NVIDIA RTX 3050

**Note**: AMD GPUs are not currently supported (CUDA required).

### Can I run this on a laptop?

Yes! The system is optimized for laptops:
- Works without GPU (CPU-only mode)
- Configurable memory usage
- Battery-friendly settings available
- Can analyze while on battery power

### How much disk space do I need?

**Base Installation**: ~5GB
- Backend dependencies: ~2GB
- Frontend dependencies: ~500MB
- AI model: ~2GB
- Database: ~500MB

**Additional Space**:
- Project storage: Varies (projects are deleted after analysis by default)
- Cache: ~1GB (configurable)
- Logs: ~100MB (rotated automatically)
- Training data: ~10GB (if training custom models)

**Recommendation**: 20GB free space for comfortable usage

### Installation failed. What should I check?

**Common Issues**:

1. **Python version**: Must be 3.10 or higher
   ```bash
   python --version
   ```

2. **Node.js version**: Must be 18 or higher
   ```bash
   node --version
   ```

3. **PostgreSQL not running**:
   ```bash
   pg_isready
   ```

4. **Redis not running**:
   ```bash
   redis-cli ping
   ```

5. **Missing dependencies**: Reinstall
   ```bash
   pip install -r requirements.txt --force-reinstall
   ```

6. **Port conflicts**: Check if ports 8000 (backend) and 3000 (frontend) are available

---

## Usage & Features

### How do I analyze my first project?

**Quick Start**:
1. Open http://localhost:3000
2. Click "Upload Project"
3. Select a ZIP file or folder
4. Click "Start Analysis"
5. Wait 10-30 seconds
6. View your report!

See [Getting Started Guide](GETTING_STARTED.md) for detailed instructions.

### What file formats can I upload?

**Supported Formats**:
- ZIP files (`.zip`)
- Tar archives (`.tar.gz`, `.tar.bz2`)
- Folders (via folder selection)

**What's Inside**:
- Source code files in supported languages
- Configuration files
- Build files
- Documentation (for context)

**What's Excluded**:
- Binary files
- Media files (images, videos, audio)
- Large data files
- Dependencies (`node_modules`, `venv`, `.git`)

### What's the maximum project size?

**Default Limit**: 1GB

**Why the Limit**:
- Memory constraints
- Analysis time (>1GB can take >5 minutes)
- Storage considerations

**For Larger Projects**:
- Split into modules and analyze separately
- Exclude test files and dependencies
- Use incremental analysis (analyze only changed files)
- Contact support for enterprise solutions

### How long does analysis take?

**Typical Times**:
- Small (<10MB, <100 files): 5-10 seconds
- Medium (10-50MB, 100-500 files): 10-20 seconds
- Large (50-100MB, 500-1000 files): 20-30 seconds
- Very Large (>100MB): 30-60 seconds

**Factors Affecting Speed**:
- Project size and complexity
- GPU availability (8x faster)
- System resources
- Number of files
- Code complexity

### Can I analyze just one file?

Yes! You can:
1. Create a ZIP with just that file
2. Create a folder with just that file
3. Use the API to analyze a code snippet directly

```bash
curl -X POST http://localhost:8000/api/v1/analyze/snippet \
  -H "Content-Type: application/json" \
  -d '{"code": "your code here", "language": "python"}'
```

### Can I analyze code from GitHub directly?

Not directly through the UI, but you can:

**Option 1**: Clone and analyze
```bash
git clone https://github.com/user/repo.git
cd repo
zip -r repo.zip .
# Upload repo.zip to analyzer
```

**Option 2**: Use the API
```bash
# Download repo as ZIP
curl -L https://github.com/user/repo/archive/main.zip -o repo.zip

# Upload to analyzer
curl -X POST http://localhost:8000/api/v1/projects/upload \
  -F "file=@repo.zip"
```

**Option 3**: GitHub Actions integration (see User Manual)

### How do I filter false positives?

**In the UI**:
1. Go to Analysis Report
2. Use the confidence filter: Show only >0.8
3. Use severity filter: Show only Critical/High
4. Mark false positives (helps improve the model)

**In Settings**:
- Increase confidence threshold (default: 0.5 → 0.7 or 0.8)
- Disable specific detector types
- Adjust language-specific settings

**Provide Feedback**:
- Rate each error (1-5 stars)
- Mark as false positive
- This helps the model learn and improve

### Can I export reports?

Yes! Multiple formats:

**JSON**: Machine-readable, for CI/CD integration
**HTML**: Interactive, self-contained, view in browser
**PDF**: Professional format, for documentation

**Export Options**:
- Include/exclude code snippets
- Filter by confidence or severity
- Customize report template

### Can I compare two analyses?

Yes! In the Analysis History page:
1. Select two analyses
2. Click "Compare"
3. See:
   - New errors introduced
   - Errors fixed
   - Quality metric changes
   - Side-by-side comparison

---

## Performance & Optimization

### Analysis is too slow. How can I speed it up?

**Quick Wins**:
1. **Enable GPU**: Settings → Performance → Use GPU
2. **Increase confidence threshold**: Fewer detections = faster
3. **Enable caching**: Settings → Performance → Cache Results
4. **Close other applications**: Free up RAM and CPU

**Advanced**:
5. **Increase batch size**: Settings → Performance → Batch Size
6. **Disable unnecessary detectors**: Settings → Analysis → Enable Detectors
7. **Use incremental analysis**: Only analyze changed files
8. **Upgrade hardware**: More RAM, better GPU

### The system is using too much memory. What can I do?

**Reduce Memory Usage**:
1. **Reduce batch size**: Settings → Performance → Batch Size → Lower value
2. **Reduce max VRAM**: Settings → Performance → Max VRAM Usage → 4GB
3. **Enable CPU fallback**: Settings → Performance → CPU Fallback
4. **Disable caching**: Settings → Performance → Cache → Disable
5. **Analyze smaller projects**: Split large projects
6. **Close other applications**: Free up RAM

**Check Memory Usage**:
```bash
# Linux/macOS
top
htop

# Windows
Task Manager (Ctrl+Shift+Esc)
```

### Can I run multiple analyses simultaneously?

**Current Limitation**: One analysis at a time per instance

**Workarounds**:
1. **Run multiple instances**: Different ports
2. **Use batch analysis**: API endpoint for multiple projects
3. **Queue analyses**: System queues them automatically

**Why the Limitation**:
- Memory constraints (each analysis uses 4-8GB)
- GPU can only run one model at a time
- Prevents system overload

### How can I optimize for battery life (laptops)?

**Battery-Friendly Settings**:
1. **Disable GPU**: Use CPU-only mode
2. **Reduce batch size**: Lower CPU usage
3. **Increase confidence threshold**: Fewer computations
4. **Disable caching**: Less disk I/O
5. **Analyze smaller projects**: Shorter runtime

**Power Settings**:
- Run analyses when plugged in
- Use power-saving mode
- Close unnecessary applications

---

## Accuracy & Results

### How accurate is the detection?

**Rule-based Detection** (100% accuracy):
- Syntax errors
- Type errors (in typed languages)
- Undefined variables
- Import errors

**AI-based Detection**:
- Semantic errors: >90% accuracy
- Security vulnerabilities: >90% accuracy
- Performance issues: 70-80% accuracy
- Code smells: 60-70% accuracy

**Overall**: >95% accuracy for critical errors, <25% false positive rate

### What does the confidence score mean?

**Confidence Score** (0.0 to 1.0):
- **1.0**: Rule-based detection, guaranteed accurate
- **0.8-0.99**: High confidence AI detection, very likely accurate
- **0.5-0.79**: Medium confidence, should be reviewed
- **<0.5**: Low confidence, may be false positive (filtered by default)

**How to Use**:
- Trust errors with confidence >0.8
- Review errors with confidence 0.5-0.8
- Ignore or mark false positives <0.5

### Why am I getting false positives?

**Common Reasons**:
1. **Low confidence threshold**: Lower threshold = more false positives
2. **Complex code patterns**: AI may misinterpret
3. **Domain-specific code**: Model not trained on your domain
4. **Incomplete context**: Missing dependencies or configuration

**Solutions**:
- Increase confidence threshold (0.5 → 0.7 or 0.8)
- Provide complete project (include dependencies)
- Mark false positives (helps model learn)
- Train custom model on your codebase

### Can I trust Critical severity errors?

**Critical Errors** are highly reliable:
- Most are from rule-based detection (100% accurate)
- AI-detected critical errors have >0.9 confidence
- Examples: null pointers, SQL injection, buffer overflows

**Recommendation**: Always review and fix Critical errors

### Why didn't it find a bug I know exists?

**Possible Reasons**:
1. **Complex logic error**: AI may not understand business logic
2. **Runtime-only bug**: Static analysis can't detect all runtime issues
3. **Confidence below threshold**: Error detected but filtered out
4. **Model limitation**: Not trained on this pattern

**What to Do**:
- Lower confidence threshold temporarily
- Check if error type is enabled
- Provide feedback (helps model learn)
- Consider training custom model
- Use complementary tools (dynamic analysis, testing)

### How do I improve accuracy for my codebase?

**Best Practices**:
1. **Train custom model**: Use your codebase as training data
2. **Provide feedback**: Rate errors, mark false positives
3. **Include complete context**: Dependencies, configuration
4. **Use type hints**: Python type hints, TypeScript
5. **Follow conventions**: Standard coding practices
6. **Update regularly**: New models have better accuracy

---

## Privacy & Security

### Is my code sent to external servers?

**No!** By default:
- All processing happens locally
- No external network connections
- Offline mode enabled by default
- Your code never leaves your machine

**Optional External Connections**:
- Model updates (can be disabled)
- Anonymous usage statistics (opt-in only)
- Feedback submission (opt-in only)

### How is my code protected?

**Security Measures**:
1. **Encryption**: AES-256 encryption during processing
2. **Auto-deletion**: Projects deleted after analysis (configurable)
3. **No cloud storage**: Everything stored locally
4. **Audit logging**: All data access logged
5. **Offline mode**: No external connections

### Can I use this for proprietary code?

**Yes!** The system is designed for proprietary code:
- Runs completely offline
- No data transmission
- Encrypted processing
- Configurable data retention
- Audit trail for compliance

**Enterprise Features**:
- Air-gapped deployment
- Custom encryption keys
- Compliance reporting
- Data residency controls

### What data is collected?

**By Default** (all local):
- Project metadata (name, size, language)
- Analysis results
- Error statistics
- Performance metrics
- Audit logs

**Never Collected**:
- Source code content (unless you opt-in for training)
- Personal information
- Credentials or secrets
- Network traffic

**Optional** (opt-in):
- Anonymous usage statistics
- Error feedback for model improvement
- Crash reports

### How long is my data stored?

**Default Retention**:
- Project files: Deleted after analysis
- Analysis results: 30 days
- Audit logs: 90 days
- Model checkpoints: Indefinitely

**Configurable**:
- Settings → Privacy → Data Retention
- Options: Immediate, 7 days, 30 days, 90 days, Never delete

**Manual Deletion**:
- Delete individual projects
- Clear all history
- Purge cache
- Delete training data

### Is this GDPR compliant?

**Yes**, when configured properly:
- Data minimization (only necessary data)
- Purpose limitation (only for analysis)
- Storage limitation (configurable retention)
- Data security (encryption, access controls)
- Right to erasure (manual deletion)

**For GDPR Compliance**:
1. Enable encryption
2. Set data retention limits
3. Enable audit logging
4. Document data processing
5. Implement access controls

---

## Model Training

### Can I train my own model?

**Yes!** The system supports custom model training:
1. Go to Training Dashboard
2. Click "Start New Training"
3. Configure dataset and parameters
4. Monitor training progress
5. Deploy when complete

See [User Manual - Model Training](USER_MANUAL.md#model-training) for details.

### How much data do I need to train a model?

**Minimum Requirements**:
- 1,000 samples per error type
- At least 10 error types
- Total: ~10,000 samples minimum

**Recommended**:
- 5,000+ samples per error type
- 20+ error types
- Total: ~100,000 samples
- Mix of real and synthetic data

**Data Sources**:
- Your own codebase
- Open source repositories
- Static analysis tool results
- CVE database
- Academic datasets

### How long does training take?

**Typical Training Times**:
- Small dataset (10K samples): 1-2 hours
- Medium dataset (50K samples): 4-6 hours
- Large dataset (100K+ samples): 8-12 hours

**Factors**:
- Dataset size
- Model complexity
- GPU performance
- Number of epochs
- Early stopping

**Recommendation**: Start training overnight or during off-hours

### Will training affect system performance?

**During Training**:
- High GPU usage (80-100%)
- High CPU usage (50-70%)
- High memory usage (8-16GB)
- System may be slower

**Recommendations**:
- Train during off-hours
- Close other applications
- Don't run analyses during training
- Monitor system temperature

### Can I use the system while training?

**Limited Usage**:
- ✅ View existing reports
- ✅ Browse history
- ✅ Export reports
- ❌ Start new analyses (will queue)
- ❌ Train multiple models simultaneously

**Best Practice**: Complete training before starting new analyses

---

## Troubleshooting

### "Connection refused" error

**Cause**: Backend not running or wrong URL

**Solutions**:
1. Check backend is running: `curl http://localhost:8000/health`
2. Start backend: `cd backend && uvicorn main:app --reload`
3. Check port: Backend should be on port 8000
4. Check firewall: Allow port 8000
5. Check `.env` file: Verify API_BASE_URL

### "Database connection failed"

**Cause**: PostgreSQL not running or wrong credentials

**Solutions**:
1. Check PostgreSQL: `pg_isready`
2. Start PostgreSQL: `sudo service postgresql start` (Linux)
3. Check database exists: `psql -l | grep ai_code_analyzer`
4. Create database: `createdb ai_code_analyzer`
5. Check credentials in `.env` file
6. Run migrations: `alembic upgrade head`

### "Out of memory" error

**Cause**: Insufficient RAM or VRAM

**Solutions**:
1. Reduce batch size: Settings → Performance → Batch Size
2. Reduce max VRAM: Settings → Performance → Max VRAM Usage
3. Enable CPU fallback: Settings → Performance → CPU Fallback
4. Close other applications
5. Analyze smaller projects
6. Restart the system

### "CUDA out of memory"

**Cause**: GPU memory exhausted

**Solutions**:
1. Reduce max VRAM setting
2. Close other GPU applications
3. Use smaller batch size
4. Enable CPU fallback
5. Restart GPU: `sudo nvidia-smi --gpu-reset`
6. Check GPU memory: `nvidia-smi`

### Analysis stuck at "Parsing"

**Cause**: Large file or complex code

**Solutions**:
1. Wait longer (may take a few minutes for large files)
2. Check logs: `backend/logs/app.log`
3. Cancel and retry
4. Exclude problematic files
5. Increase timeout: Settings → Analysis → Max Analysis Time

### Frontend shows "Loading..." forever

**Cause**: Backend not responding or CORS issue

**Solutions**:
1. Check backend health: `curl http://localhost:8000/health`
2. Check browser console (F12) for errors
3. Clear browser cache
4. Check CORS settings in backend
5. Try different browser
6. Restart both frontend and backend

### "Model not found" error

**Cause**: Model files missing or corrupted

**Solutions**:
1. Check model directory: `backend/models/`
2. Download model: Settings → Model → Check for Updates
3. Verify model files exist
4. Re-run setup script
5. Check logs for download errors

### Training fails immediately

**Cause**: Invalid configuration or insufficient data

**Solutions**:
1. Check dataset size: Need minimum 1000 samples per type
2. Verify data quality: Run dataset validation
3. Check GPU availability: `nvidia-smi`
4. Review training logs: `backend/logs/training.log`
5. Reduce model complexity
6. Use smaller batch size

---

## Integration & API

### How do I integrate with CI/CD?

See [User Manual - CI/CD Integration](USER_MANUAL.md#cicd-integration) for examples:
- GitHub Actions
- GitLab CI
- Jenkins
- CircleCI
- Travis CI

### Is there a REST API?

**Yes!** Full REST API available:
- API Documentation: http://localhost:8000/docs
- OpenAPI spec: http://localhost:8000/openapi.json
- See [API Documentation](../backend/API_DOCUMENTATION.md)

### Can I use this in VS Code?

**Not yet**, but planned:
- VS Code extension (in development)
- Real-time analysis as you type
- Inline error highlighting
- Quick fixes

**Current Workaround**:
- Use API to analyze current file
- Set up file watcher to auto-analyze
- Use command-line interface

### How do I automate analysis?

**Option 1**: Use the API
```bash
#!/bin/bash
# analyze.sh
curl -X POST http://localhost:8000/api/v1/projects/upload \
  -F "file=@$1" | jq -r '.project_id' > project_id.txt

PROJECT_ID=$(cat project_id.txt)

curl -X POST http://localhost:8000/api/v1/analysis/start \
  -H "Content-Type: application/json" \
  -d "{\"project_id\": \"$PROJECT_ID\"}"
```

**Option 2**: Use cron jobs
```bash
# Analyze every night at 2 AM
0 2 * * * /path/to/analyze.sh /path/to/project.zip
```

**Option 3**: Use file watchers
```bash
# Watch for changes and auto-analyze
fswatch -o /path/to/project | xargs -n1 /path/to/analyze.sh
```

### Can I integrate with Slack/Teams?

**Yes!** Use webhooks:

```bash
# After analysis, send to Slack
REPORT=$(curl http://localhost:8000/api/v1/analysis/$ANALYSIS_ID/report)
CRITICAL=$(echo $REPORT | jq '.summary.critical')

curl -X POST https://hooks.slack.com/services/YOUR/WEBHOOK/URL \
  -H 'Content-Type: application/json' \
  -d "{\"text\": \"Analysis complete: $CRITICAL critical errors found\"}"
```

---

## Pricing & Licensing

### Is this tool free?

**Core Tool**: Free and open-source

**Enterprise Features** (optional):
- Team collaboration
- Advanced reporting
- Priority support
- Custom training
- On-premise deployment
- SLA guarantees

Contact sales for enterprise pricing.

### What license is this under?

Check the LICENSE file in the repository. Typically:
- Core: MIT or Apache 2.0 (permissive)
- Models: Custom license (check model LICENSE)
- Documentation: CC BY 4.0

### Can I modify the code?

**Yes!** The code is open-source:
- Fork and modify
- Submit pull requests
- Create custom detectors
- Train custom models
- Deploy internally

**Requirements**:
- Follow license terms
- Attribute original authors
- Share improvements (if required by license)

### Can I sell this as a service?

**Check License**: Some licenses allow commercial use, others don't

**Typical Restrictions**:
- Can't claim as your own
- Must attribute original authors
- May need to share modifications
- May need commercial license for SaaS

**Recommendation**: Contact the project maintainers for clarification

---

## Additional Resources

### Where can I find more help?

**Documentation**:
- [Getting Started Guide](GETTING_STARTED.md)
- [User Manual](USER_MANUAL.md)
- [API Documentation](../backend/API_DOCUMENTATION.md)
- [Developer Guide](../developer/DEVELOPER_GUIDE.md)

**Community**:
- GitHub Issues: Bug reports and feature requests
- GitHub Discussions: Questions and community support
- Discord/Slack: Real-time chat (if available)
- Stack Overflow: Tag with `ai-code-analyzer`

**Support**:
- Email: support@ai-code-analyzer.com
- Enterprise Support: Available with enterprise license

### How can I contribute?

**Ways to Contribute**:
1. **Report bugs**: Open GitHub issues
2. **Suggest features**: GitHub discussions
3. **Submit code**: Pull requests
4. **Improve docs**: Documentation PRs
5. **Share feedback**: Rate errors, mark false positives
6. **Spread the word**: Star on GitHub, share with colleagues

See [CONTRIBUTING.md](../CONTRIBUTING.md) for guidelines.

### Where can I report security issues?

**Security Issues**: Do NOT open public issues

**Report To**:
- Email: security@ai-code-analyzer.com
- Use GitHub Security Advisories (if available)
- PGP key available on website

**Include**:
- Description of vulnerability
- Steps to reproduce
- Potential impact
- Suggested fix (if any)

### How often is the tool updated?

**Release Schedule**:
- Major releases: Every 6 months
- Minor releases: Monthly
- Patch releases: As needed
- Security patches: Immediately

**Model Updates**:
- Quarterly (every 3 months)
- Based on new training data
- Performance improvements
- New error patterns

**Check for Updates**:
- Settings → Model → Check for Updates
- GitHub releases page
- Subscribe to release notifications

---

**Last Updated**: 2024  
**Version**: 1.0.0  
**For More Help**: support@ai-code-analyzer.com
