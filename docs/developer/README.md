# Developer Documentation

Welcome to the AI Code Analyzer developer documentation! This guide will help you understand, set up, and contribute to the project.

## 📚 Documentation Overview

### Getting Started

1. **[Architecture Overview](./ARCHITECTURE.md)** - Understand the system design
   - System components and layers
   - Data flow and processing pipeline
   - Technology stack and design patterns
   - Scalability and security architecture

2. **[Development Setup](./DEVELOPMENT_SETUP.md)** - Set up your development environment
   - Prerequisites and requirements
   - Backend and frontend setup
   - Database configuration
   - Running the application
   - Troubleshooting guide

3. **[Contributing Guide](./CONTRIBUTING_GUIDE.md)** - Learn how to contribute
   - Development workflow
   - Code standards and style guides
   - Testing requirements
   - Pull request process
   - Code review guidelines

### Additional Resources

- **[API Documentation](../../backend/API_DOCUMENTATION.md)** - REST API reference
- **[User Manual](../user/USER_MANUAL.md)** - End-user documentation
- **[Performance Benchmarking](../../backend/PERFORMANCE_BENCHMARKING.md)** - Performance testing guide
- **[Memory Profiling](../../backend/MEMORY_PROFILING.md)** - Memory optimization guide

## 🚀 Quick Start for Developers

### 1. Clone and Setup

```bash
# Clone the repository
git clone https://github.com/your-org/ai-code-analyzer.git
cd ai-code-analyzer

# Run automated setup
./scripts/setup.sh

# Verify setup
./scripts/verify-setup.sh
```

### 2. Start Development Environment

```bash
# Option 1: Docker Compose (Recommended)
docker-compose up -d

# Option 2: Manual Start
# Terminal 1 - Backend
cd backend
source venv/bin/activate
uvicorn main:app --reload

# Terminal 2 - Frontend
cd frontend
npm run dev
```

### 3. Access the Application

- **Frontend:** http://localhost:3000
- **Backend API:** http://localhost:8000
- **API Docs:** http://localhost:8000/docs
- **ReDoc:** http://localhost:8000/redoc

### 4. Run Tests

```bash
# Backend tests
cd backend
pytest

# Frontend tests
cd frontend
npm test

# E2E tests
npm run test:e2e
```

## 🏗️ Project Structure

```
ai-code-analyzer/
├── backend/                    # Python backend (FastAPI)
│   ├── src/
│   │   ├── api/               # REST API endpoints
│   │   ├── core/              # Business logic
│   │   ├── ai/                # AI/ML components
│   │   ├── detectors/         # Error detection modules
│   │   ├── parsers/           # Language parsers
│   │   ├── models/            # Data models
│   │   └── storage/           # Database & cache
│   ├── tests/                 # Backend tests
│   └── scripts/               # Utility scripts
│
├── frontend/                  # React frontend (TypeScript)
│   ├── src/
│   │   ├── components/        # React components
│   │   ├── pages/             # Page components
│   │   ├── store/             # Redux state
│   │   ├── api/               # API client
│   │   └── hooks/             # Custom hooks
│   ├── e2e/                   # E2E tests
│   └── public/                # Static assets
│
├── docs/                      # Documentation
│   ├── developer/             # Developer docs (you are here)
│   └── user/                  # User documentation
│
├── scripts/                   # Setup and utility scripts
├── .github/                   # GitHub workflows
└── docker-compose.yml         # Docker configuration
```

## 🔑 Key Concepts

### Hybrid Detection Strategy

The system uses a two-phase approach:

1. **Rule-Based Detection (Phase 1)**
   - 100% accuracy for deterministic issues
   - Compiler-based syntax checking
   - Static type checking
   - Scope analysis
   - Fast execution

2. **AI-Based Detection (Phase 2)**
   - >90% accuracy for complex patterns
   - Semantic error detection
   - Security vulnerability identification
   - Performance issue detection
   - Code smell identification

### Custom Neural Network

- **Architecture:** Hybrid GNN (Graph Neural Network) + Transformer
- **Purpose:** Understand code structure (AST) and sequences
- **Optimization:** <8GB VRAM, gradient checkpointing, mixed precision
- **Training:** Curriculum learning, transfer learning from CodeBERT

### Data Pipeline

```
Project Upload → Parsing → Rule-Based Detection → AI Detection → 
Classification → Report Generation → Export
```

## 🛠️ Development Workflow

### 1. Pick an Issue

- Browse [GitHub Issues](https://github.com/your-org/ai-code-analyzer/issues)
- Look for `good-first-issue` or `help-wanted` labels
- Comment to claim the issue

### 2. Create a Branch

```bash
git checkout -b feature/your-feature-name
```

### 3. Make Changes

- Follow [Code Standards](./CONTRIBUTING_GUIDE.md#code-standards)
- Write tests for new features
- Update documentation

### 4. Test Your Changes

```bash
# Run tests
pytest  # Backend
npm test  # Frontend

# Run linters
black src/  # Python
npm run lint  # TypeScript
```

### 5. Commit and Push

```bash
git add .
git commit -m "feat: add your feature"
git push origin feature/your-feature-name
```

### 6. Create Pull Request

- Use the PR template
- Link related issues
- Wait for review

## 📋 Common Tasks

### Adding a New Language Parser

1. Create parser class in `backend/src/parsers/`
2. Implement `BaseParser` interface
3. Register in `ParserFactory`
4. Add tests in `tests/unit/parsers/`
5. Update documentation

Example:
```python
# backend/src/parsers/rust_parser.py
from .base_parser import BaseParser

class RustParser(BaseParser):
    def parse(self, code: str) -> AST:
        # Implementation
        pass
```

### Adding a New Error Detector

1. Create detector in `backend/src/detectors/ai_based/` or `rule_based/`
2. Implement detection logic
3. Add to `HybridErrorDetector`
4. Write unit tests
5. Add property-based tests

### Adding a New UI Component

1. Create component in `frontend/src/components/`
2. Write TypeScript types
3. Add Tailwind styling
4. Write component tests
5. Document in Storybook (if available)

### Adding a New API Endpoint

1. Create route in `backend/src/api/routes/`
2. Define Pydantic models
3. Implement business logic
4. Add OpenAPI documentation
5. Write integration tests

## 🧪 Testing Strategy

### Test Pyramid

```
        /\
       /  \      E2E Tests (Few)
      /____\     - User workflows
     /      \    - Critical paths
    /________\   
   /          \  Integration Tests (Some)
  /____________\ - Component interactions
 /              \
/________________\ Unit Tests (Many)
                   - Individual functions
                   - Edge cases
```

### Test Coverage Requirements

- **Overall:** >80%
- **Critical Paths:** >95%
- **New Code:** 100%

### Running Specific Tests

```bash
# Backend
pytest tests/unit/test_project_loader.py
pytest tests/integration/test_analysis_workflow.py
pytest -k "test_parse"  # Run tests matching pattern

# Frontend
npm test -- Button.test.tsx
npm test -- --watch  # Watch mode
npm run test:e2e -- 01-upload-and-analyze.spec.ts
```

## 🐛 Debugging

### Backend Debugging

```python
# Add breakpoint
import pdb; pdb.set_trace()

# Or use debugpy for VS Code
import debugpy
debugpy.listen(5678)
debugpy.wait_for_client()
```

### Frontend Debugging

```typescript
// Browser DevTools
console.log('Debug:', data)
debugger  // Breakpoint

// React DevTools
// Install browser extension
```

### Database Debugging

```bash
# Connect to PostgreSQL
psql -U analyzer_user -d ai_code_analyzer

# View tables
\dt

# Query data
SELECT * FROM projects LIMIT 10;
```

### Redis Debugging

```bash
# Connect to Redis
redis-cli

# View keys
KEYS *

# Get value
GET analysis:project_123
```

## 📊 Performance Optimization

### Profiling

```bash
# Memory profiling
cd backend/scripts
python memory_profiler.py

# Performance benchmarking
python performance_benchmark.py

# Load testing
cd backend/tests/load
./run_load_tests.sh
```

### Optimization Tips

1. **Use Caching:** Cache expensive computations
2. **Batch Processing:** Process multiple files in parallel
3. **Lazy Loading:** Load data only when needed
4. **Database Indexes:** Add indexes for frequent queries
5. **Connection Pooling:** Reuse database connections

## 🔒 Security Best Practices

1. **Never Commit Secrets:** Use environment variables
2. **Validate Inputs:** Sanitize all user inputs
3. **Use Parameterized Queries:** Prevent SQL injection
4. **Encrypt Sensitive Data:** Use encryption for code data
5. **Keep Dependencies Updated:** Regular security updates

## 📝 Documentation Standards

### Code Comments

```python
# Good: Explain why, not what
# Use binary search for O(log n) performance
result = binary_search(array, target)

# Bad: Obvious comment
# Loop through array
for item in array:
    pass
```

### Docstrings

- **Python:** Use Google-style docstrings
- **TypeScript:** Use JSDoc comments
- Include examples for complex functions

### Documentation Files

- Keep README.md updated
- Update CHANGELOG.md for releases
- Document breaking changes
- Add migration guides

## 🎯 Best Practices

### Code Quality

1. **Keep Functions Small:** <50 lines
2. **Single Responsibility:** One function, one purpose
3. **Meaningful Names:** Descriptive variable/function names
4. **DRY Principle:** Don't Repeat Yourself
5. **SOLID Principles:** Follow object-oriented design principles

### Git Workflow

1. **Commit Often:** Small, logical commits
2. **Write Good Messages:** Follow conventional commits
3. **Keep Branches Updated:** Rebase regularly
4. **Review Your Own Code:** Self-review before PR
5. **Clean History:** Squash commits if needed

### Code Review

1. **Be Respectful:** Constructive feedback
2. **Explain Reasoning:** Why changes are needed
3. **Suggest Solutions:** Don't just point out problems
4. **Approve Quickly:** Don't block unnecessarily
5. **Learn Together:** Reviews are learning opportunities

## 🆘 Getting Help

### Resources

1. **Documentation:** Check docs first
2. **GitHub Issues:** Search existing issues
3. **GitHub Discussions:** Ask questions
4. **Code Comments:** Read inline documentation
5. **Tests:** Look at test examples

### Asking Questions

When asking for help, include:

1. **Clear Description:** What are you trying to do?
2. **Steps to Reproduce:** How to recreate the issue?
3. **Error Messages:** Full error output
4. **Environment:** OS, Python version, etc.
5. **What You've Tried:** Previous attempts

### Community

- **GitHub Discussions:** General questions
- **Discord/Slack:** Real-time chat (if available)
- **Stack Overflow:** Tag with `ai-code-analyzer`

## 🎓 Learning Resources

### Python/FastAPI

- [FastAPI Documentation](https://fastapi.tiangolo.com/)
- [Python Type Hints](https://docs.python.org/3/library/typing.html)
- [Pytest Documentation](https://docs.pytest.org/)

### React/TypeScript

- [React Documentation](https://react.dev/)
- [TypeScript Handbook](https://www.typescriptlang.org/docs/)
- [TailwindCSS Documentation](https://tailwindcss.com/docs)

### AI/ML

- [PyTorch Tutorials](https://pytorch.org/tutorials/)
- [Graph Neural Networks](https://distill.pub/2021/gnn-intro/)
- [Transformers](https://huggingface.co/docs/transformers/)

### Testing

- [Property-Based Testing](https://hypothesis.readthedocs.io/)
- [React Testing Library](https://testing-library.com/react)
- [Playwright Documentation](https://playwright.dev/)

## 🗺️ Roadmap

### Current Focus

- [ ] Improve detection accuracy
- [ ] Add more language support
- [ ] Optimize memory usage
- [ ] Enhance UI/UX

### Future Plans

- [ ] IDE integrations (VS Code, IntelliJ)
- [ ] Cloud deployment option
- [ ] Custom rule definitions
- [ ] Team collaboration features
- [ ] Incremental analysis

## 📞 Contact

- **GitHub Issues:** [Report bugs or request features](https://github.com/your-org/ai-code-analyzer/issues)
- **GitHub Discussions:** [Ask questions](https://github.com/your-org/ai-code-analyzer/discussions)
- **Email:** dev@ai-code-analyzer.com

## 📄 License

This project is licensed under the MIT License - see the [LICENSE](../../LICENSE) file for details.

---

**Ready to contribute?** Start with [Development Setup](./DEVELOPMENT_SETUP.md) and then check out [Contributing Guide](./CONTRIBUTING_GUIDE.md)!

Thank you for contributing to AI Code Analyzer! 🚀
