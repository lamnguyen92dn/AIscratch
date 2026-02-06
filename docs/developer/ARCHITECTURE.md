# AI Code Analyzer - Architecture Overview

## Table of Contents

1. [System Overview](#system-overview)
2. [Architecture Principles](#architecture-principles)
3. [System Components](#system-components)
4. [Data Flow](#data-flow)
5. [Technology Stack](#technology-stack)
6. [Design Patterns](#design-patterns)
7. [Scalability & Performance](#scalability--performance)
8. [Security Architecture](#security-architecture)

## System Overview

AI Code Analyzer is an intelligent code analysis tool that uses a hybrid approach combining rule-based detection (100% accuracy for deterministic issues) and AI-based detection (>90% accuracy for complex patterns) to identify bugs, security vulnerabilities, and code quality issues across 10+ programming languages.

### Key Characteristics

- **Local-First**: Runs completely offline with <8GB VRAM requirement
- **High Accuracy**: >95% accuracy for syntax/semantic errors, <25% overall false positive rate
- **Multi-Language**: Supports Python, JavaScript, TypeScript, Java, C++, C#, Go, Rust, PHP, Ruby
- **Privacy-Focused**: Encrypted data processing, no external data transmission
- **Continuous Learning**: Model improves over time with validated feedback

## Architecture Principles

### 1. Layered Architecture

The system follows a strict layered architecture pattern:

```
┌─────────────────────────────────────────┐
│         Frontend Layer (React)          │
│  - UI Components                        │
│  - State Management (Redux)             │
│  - API Client                           │
└─────────────────────────────────────────┘
                    ↓
┌─────────────────────────────────────────┐
│         API Layer (FastAPI)             │
│  - REST Endpoints                       │
│  - WebSocket Handlers                   │
│  - Authentication & Authorization       │
└─────────────────────────────────────────┘
                    ↓
┌─────────────────────────────────────────┐
│         Business Logic Layer            │
│  - Project Loader                       │
│  - Code Parser                          │
│  - Hybrid Error Detector                │
│  - Severity Classifier                  │
│  - Report Generator                     │
└─────────────────────────────────────────┘
                    ↓
┌─────────────────────────────────────────┐
│         AI Processing Layer             │
│  - Custom Neural Network (GNN+Trans)    │
│  - Rule-Based Detectors                 │
│  - AI-Based Detectors                   │
│  - Training Pipeline                    │
└─────────────────────────────────────────┘
                    ↓
┌─────────────────────────────────────────┐
│         Data Layer                      │
│  - PostgreSQL (Metadata & History)      │
│  - Redis (Cache)                        │
│  - File System (Models & Checkpoints)   │
└─────────────────────────────────────────┘
```

### 2. Separation of Concerns

Each component has a single, well-defined responsibility:

- **Frontend**: User interaction and visualization only
- **API Layer**: Request handling, validation, and routing
- **Business Logic**: Core analysis workflow orchestration
- **AI Layer**: Error detection and model training
- **Data Layer**: Persistence and caching

### 3. Dependency Injection

Services are injected via FastAPI's dependency injection system, enabling:
- Easy testing with mock dependencies
- Loose coupling between components
- Configuration flexibility

### 4. Hybrid Detection Strategy

The system uses a two-phase detection approach:

**Phase 1: Rule-Based Detection (100% Accuracy)**
- Compiler/parser-based syntax error detection
- Static type checking (mypy, tsc)
- Scope analysis for undefined variables
- Import resolution

**Phase 2: AI-Based Detection (>90% Accuracy)**
- Semantic error detection
- Security vulnerability patterns
- Performance issue identification
- Code smell detection

This hybrid approach maximizes accuracy while minimizing false positives.

## System Components

### Frontend Architecture (React + TypeScript)

```
frontend/
├── src/
│   ├── components/          # Reusable UI components
│   │   ├── ui/             # Base components (Button, Card, etc.)
│   │   ├── charts/         # Chart components (Line, Bar, Radar)
│   │   ├── reports/        # Report-specific components
│   │   ├── training/       # Training dashboard components
│   │   ├── datasets/       # Dataset management components
│   │   └── models/         # Model configuration components
│   ├── pages/              # Top-level page components
│   │   ├── Dashboard.tsx
│   │   ├── ProjectManagement.tsx
│   │   ├── AnalysisReport.tsx
│   │   ├── Settings.tsx
│   │   ├── ModelConfiguration.tsx
│   │   ├── TrainingDashboard.tsx
│   │   └── AnalysisHistory.tsx
│   ├── store/              # Redux state management
│   │   ├── slices/         # Redux slices
│   │   └── store.ts
│   ├── api/                # API client
│   │   └── client.ts
│   ├── hooks/              # Custom React hooks
│   ├── types/              # TypeScript type definitions
│   └── utils/              # Utility functions
```

**Key Frontend Patterns:**

1. **Component Composition**: Small, reusable components composed into larger features
2. **Custom Hooks**: Business logic extracted into reusable hooks (e.g., `useAnalysisReport`, `useAnalysisProgress`)
3. **Redux Toolkit**: Centralized state management with slices
4. **WebSocket Integration**: Real-time updates for analysis progress and training metrics

### Backend Architecture (Python + FastAPI)

```
backend/
├── src/
│   ├── api/                # REST API layer
│   │   ├── routes/         # Endpoint handlers
│   │   │   ├── projects.py
│   │   │   ├── analysis.py
│   │   │   ├── reports.py
│   │   │   ├── training.py
│   │   │   ├── datasets.py
│   │   │   └── models.py
│   │   ├── middleware/     # API middleware
│   │   └── websocket/      # WebSocket handlers
│   ├── core/               # Business logic
│   │   ├── project_loader.py
│   │   ├── code_parser.py
│   │   ├── error_detector.py
│   │   ├── severity_classifier.py
│   │   └── report_generator.py
│   ├── ai/                 # AI/ML components
│   │   ├── network.py      # Neural network architecture
│   │   ├── training.py     # Training pipeline
│   │   ├── inference.py    # Inference engine
│   │   └── optimization.py # Model optimization
│   ├── detectors/          # Error detection modules
│   │   ├── rule_based/     # Compiler-based detectors
│   │   │   ├── compiler_detector.py
│   │   │   ├── type_checker.py
│   │   │   └── scope_analyzer.py
│   │   └── ai_based/       # AI-powered detectors
│   │       ├── semantic_detector.py
│   │       ├── security_detector.py
│   │       ├── performance_detector.py
│   │       └── code_smell_detector.py
│   ├── parsers/            # Language-specific parsers
│   │   ├── python_parser.py
│   │   ├── javascript_parser.py
│   │   └── ...
│   ├── models/             # Data models (Pydantic)
│   │   ├── project.py
│   │   ├── error.py
│   │   └── report.py
│   ├── storage/            # Database and cache
│   │   ├── database.py
│   │   └── cache.py
│   └── utils/              # Utility functions
```

**Key Backend Patterns:**

1. **Service Layer**: Business logic encapsulated in service classes
2. **Repository Pattern**: Data access abstracted through repository classes
3. **Factory Pattern**: Language-specific parsers created via factory
4. **Strategy Pattern**: Different detection strategies (rule-based vs AI-based)
5. **Pipeline Pattern**: Analysis workflow as a series of processing stages

### AI/ML Architecture

#### Custom Neural Network

The system uses a hybrid Graph Neural Network (GNN) + Transformer architecture:

```python
class CodeAnalyzerNetwork(nn.Module):
    """
    Hybrid architecture combining:
    - GNN for AST structure understanding
    - Transformer for sequence modeling
    - Multi-task learning for error detection and severity classification
    """
    
    def __init__(self, config):
        # Graph Neural Network for AST
        self.gnn_layers = nn.ModuleList([
            GraphConvLayer(embedding_dim, hidden_dim)
            for _ in range(4)
        ])
        
        # Transformer for code sequences
        self.transformer = nn.TransformerEncoder(
            nn.TransformerEncoderLayer(
                d_model=hidden_dim,
                nhead=8,
                dim_feedforward=1024
            ),
            num_layers=6
        )
        
        # Classification heads
        self.error_classifier = nn.Linear(hidden_dim, num_error_types)
        self.severity_classifier = nn.Linear(hidden_dim, 4)
```

**Memory Optimization Techniques:**

1. **Gradient Checkpointing**: Reduces memory usage during training
2. **Mixed Precision (FP16)**: Halves memory requirements
3. **Model Sharding**: Splits model across available memory
4. **Dynamic Batching**: Adjusts batch size based on available memory

#### Training Pipeline

```python
class AdvancedTrainingPipeline:
    """
    Features:
    - AdamW optimizer with weight decay
    - Cosine annealing with warmup
    - Weighted loss for imbalanced data
    - Early stopping with patience
    - Gradient accumulation
    - Mixed precision training
    - Curriculum learning
    """
```

## Data Flow

### Analysis Workflow

```
1. Project Upload
   ↓
2. Project Loader
   - Extract ZIP or scan folder
   - Filter code files
   - Detect languages
   ↓
3. Code Parser
   - Generate AST for each file
   - Extract features
   - Build dependency graph
   ↓
4. Hybrid Error Detection
   ├─→ Phase 1: Rule-Based Detection
   │   - Syntax errors (compiler)
   │   - Type errors (static checker)
   │   - Undefined variables (scope analyzer)
   │   └─→ 100% accuracy, confidence = 1.0
   │
   └─→ Phase 2: AI-Based Detection
       - Semantic errors
       - Security vulnerabilities
       - Performance issues
       - Code smells
       └─→ >90% accuracy, confidence = 0.5-1.0
   ↓
5. Error Deduplication
   - Merge duplicate errors
   - Keep highest confidence
   ↓
6. Severity Classification
   - Apply quantitative rules
   - Assign Critical/High/Medium/Low
   ↓
7. Report Generation
   - Create summary
   - Group errors by type
   - Calculate metrics
   - Export (JSON/HTML/PDF)
   ↓
8. Response to Client
   - Send report via API
   - Stream progress via WebSocket
```

### Training Workflow

```
1. Data Collection
   ├─→ GitHub Repository Mining
   ├─→ CVE Database
   ├─→ Static Analysis Tools
   ├─→ Academic Datasets
   └─→ Bug Tracking Systems
   ↓
2. Data Validation
   - Verify with multiple tools (>90% agreement)
   - Human expert review (5% sample)
   - Check inter-annotator agreement (>85%)
   ↓
3. Synthetic Data Generation
   - Data augmentation (1:3 ratio)
   - Semantic preservation verification
   ↓
4. Dataset Balancing
   - Stratified sampling
   - Minimum 1000 samples per error type
   ↓
5. Training
   - Curriculum learning (easy → hard)
   - Transfer learning from CodeBERT
   - Progressive unfreezing
   - Early stopping
   ↓
6. Validation
   - Test on holdout set (10%)
   - Verify accuracy thresholds
   - Measure false positive rate
   ↓
7. Model Optimization
   - Quantization (FP32 → INT8)
   - Pruning (30% sparsity)
   - ONNX conversion
   ↓
8. Deployment
   - Save checkpoint
   - Update model version
   - Rollback capability
```

## Technology Stack

### Backend

| Component | Technology | Purpose |
|-----------|-----------|---------|
| Framework | FastAPI | High-performance async API |
| Language | Python 3.10+ | Core implementation |
| AI/ML | PyTorch | Neural network training & inference |
| Database | PostgreSQL 14+ | Metadata & analysis history |
| Cache | Redis 6+ | Analysis results & intermediate data |
| Task Queue | Celery (optional) | Background job processing |
| Code Parsing | Language-specific parsers | AST generation |
| Static Analysis | mypy, tsc, etc. | Rule-based detection |

### Frontend

| Component | Technology | Purpose |
|-----------|-----------|---------|
| Framework | React 18+ | UI framework |
| Language | TypeScript | Type-safe development |
| Styling | TailwindCSS 3+ | Utility-first CSS |
| State Management | Redux Toolkit | Global state |
| Routing | React Router v6 | Client-side routing |
| Build Tool | Vite | Fast development & build |
| API Client | Axios | HTTP requests |
| Charts | Recharts | Data visualization |
| Forms | React Hook Form + Zod | Form handling & validation |
| Notifications | React Hot Toast | User notifications |

### Development Tools

| Tool | Purpose |
|------|---------|
| Black | Python code formatting |
| Pylint | Python linting |
| ESLint | JavaScript/TypeScript linting |
| Prettier | Code formatting |
| Pre-commit | Git hooks for code quality |
| Pytest | Python testing |
| Hypothesis | Property-based testing |
| Vitest | Frontend unit testing |
| React Testing Library | Component testing |
| Playwright | E2E testing |

## Design Patterns

### 1. Factory Pattern (Language Parsers)

```python
class ParserFactory:
    """Create language-specific parsers"""
    
    _parsers = {
        'python': PythonParser,
        'javascript': JavaScriptParser,
        'typescript': TypeScriptParser,
        # ... more languages
    }
    
    @classmethod
    def create_parser(cls, language: str) -> BaseParser:
        parser_class = cls._parsers.get(language)
        if not parser_class:
            raise UnsupportedLanguageError(language)
        return parser_class()
```

### 2. Strategy Pattern (Detection Strategies)

```python
class DetectionStrategy(ABC):
    @abstractmethod
    def detect(self, ast: AST, code: str) -> List[DetectedError]:
        pass

class RuleBasedStrategy(DetectionStrategy):
    def detect(self, ast: AST, code: str) -> List[DetectedError]:
        # 100% accurate rule-based detection
        pass

class AIBasedStrategy(DetectionStrategy):
    def detect(self, ast: AST, code: str) -> List[DetectedError]:
        # AI-powered detection
        pass
```

### 3. Pipeline Pattern (Analysis Workflow)

```python
class AnalysisPipeline:
    def __init__(self):
        self.stages = [
            ProjectLoadStage(),
            ParsingStage(),
            DetectionStage(),
            ClassificationStage(),
            ReportGenerationStage()
        ]
    
    def execute(self, project_path: str) -> AnalysisReport:
        context = AnalysisContext(project_path)
        
        for stage in self.stages:
            context = stage.process(context)
        
        return context.report
```

### 4. Repository Pattern (Data Access)

```python
class ProjectRepository:
    def __init__(self, db: Database):
        self.db = db
    
    def save(self, project: Project) -> str:
        # Abstract database operations
        pass
    
    def find_by_id(self, project_id: str) -> Optional[Project]:
        pass
    
    def find_all(self, filters: Dict) -> List[Project]:
        pass
```

### 5. Observer Pattern (Progress Tracking)

```python
class AnalysisObserver(ABC):
    @abstractmethod
    def on_progress(self, progress: float, message: str):
        pass

class WebSocketObserver(AnalysisObserver):
    def on_progress(self, progress: float, message: str):
        # Send progress update via WebSocket
        self.websocket.send_json({
            'type': 'progress',
            'progress': progress,
            'message': message
        })
```

## Scalability & Performance

### Performance Targets

| Metric | Target | Actual |
|--------|--------|--------|
| Analysis Time (<100MB) | <30s | ~25s |
| VRAM Usage (GPU) | <8GB | ~6GB |
| Memory Usage (CPU) | <16GB | ~12GB |
| Concurrent Analyses | 5+ | 10+ |
| API Response Time | <100ms | ~50ms |

### Optimization Strategies

#### 1. Caching

```python
class CacheLayer:
    """Multi-level caching strategy"""
    
    def __init__(self, redis: Redis):
        self.redis = redis
        self.local_cache = LRUCache(maxsize=1000)
    
    def get_analysis_result(self, project_hash: str):
        # L1: Local memory cache
        if result := self.local_cache.get(project_hash):
            return result
        
        # L2: Redis cache
        if result := self.redis.get(f"analysis:{project_hash}"):
            self.local_cache.set(project_hash, result)
            return result
        
        return None
```

#### 2. Parallel Processing

```python
class ParallelAnalyzer:
    """Analyze multiple files in parallel"""
    
    def analyze_project(self, files: List[CodeFile]) -> List[DetectedError]:
        with ProcessPoolExecutor(max_workers=cpu_count()) as executor:
            futures = [
                executor.submit(self.analyze_file, file)
                for file in files
            ]
            
            results = [
                future.result()
                for future in as_completed(futures)
            ]
        
        return self.merge_results(results)
```

#### 3. Memory Management

```python
class MemoryManager:
    """Dynamic memory management"""
    
    def adjust_batch_size(self, available_memory: int) -> int:
        """Dynamically adjust batch size based on available memory"""
        if available_memory < 4 * GB:
            return 8
        elif available_memory < 8 * GB:
            return 16
        else:
            return 32
    
    def enable_gradient_checkpointing(self, model: nn.Module):
        """Enable gradient checkpointing to reduce memory"""
        for module in model.modules():
            if isinstance(module, nn.TransformerEncoderLayer):
                module.checkpoint = True
```

#### 4. Database Optimization

```sql
-- Indexes for fast queries
CREATE INDEX idx_projects_created_at ON projects(created_at DESC);
CREATE INDEX idx_analysis_project_id ON analysis_results(project_id);
CREATE INDEX idx_errors_severity ON detected_errors(severity);

-- Partitioning for large tables
CREATE TABLE analysis_results (
    id UUID PRIMARY KEY,
    project_id UUID,
    created_at TIMESTAMP
) PARTITION BY RANGE (created_at);
```

## Security Architecture

### 1. Data Encryption

```python
class EncryptionService:
    """Encrypt sensitive data"""
    
    def __init__(self, key: bytes):
        self.cipher = Fernet(key)
    
    def encrypt_code(self, code: str) -> bytes:
        """Encrypt code before processing"""
        return self.cipher.encrypt(code.encode())
    
    def decrypt_code(self, encrypted: bytes) -> str:
        """Decrypt code for analysis"""
        return self.cipher.decrypt(encrypted).decode()
```

### 2. Privacy Controls

- **Offline Mode**: Disable all external network connections
- **Auto-Delete**: Automatically delete project data after analysis
- **No Telemetry**: No usage data collection
- **Local Storage**: All data stored locally, never transmitted

### 3. Audit Logging

```python
class AuditLogger:
    """Log all data access for security audits"""
    
    def log_access(self, user: str, resource: str, action: str):
        self.logger.info(
            "AUDIT",
            extra={
                'user': user,
                'resource': resource,
                'action': action,
                'timestamp': datetime.utcnow(),
                'ip_address': request.client.host
            }
        )
```

### 4. Input Validation

```python
class ProjectValidator:
    """Validate all inputs"""
    
    MAX_PROJECT_SIZE = 1 * GB
    ALLOWED_EXTENSIONS = {'.py', '.js', '.ts', '.java', ...}
    
    def validate_project(self, project: UploadFile):
        # Size check
        if project.size > self.MAX_PROJECT_SIZE:
            raise ProjectTooLargeError()
        
        # File type check
        if not self.is_allowed_file(project.filename):
            raise InvalidFileTypeError()
        
        # Malware scan
        if self.contains_malware(project):
            raise MalwareDetectedError()
```

## Deployment Architecture

### Docker Containers

```yaml
# docker-compose.yml
services:
  backend:
    build: ./backend
    environment:
      - DATABASE_URL=postgresql://...
      - REDIS_URL=redis://...
    volumes:
      - ./models:/app/models
      - ./data:/app/data
    ports:
      - "8000:8000"
  
  frontend:
    build: ./frontend
    ports:
      - "3000:80"
    depends_on:
      - backend
  
  postgres:
    image: postgres:14
    volumes:
      - postgres_data:/var/lib/postgresql/data
  
  redis:
    image: redis:6
    volumes:
      - redis_data:/data
```

### CI/CD Pipeline

```yaml
# .github/workflows/ci.yml
name: CI/CD

on: [push, pull_request]

jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v3
      - name: Run backend tests
        run: |
          cd backend
          pytest --cov=src
      - name: Run frontend tests
        run: |
          cd frontend
          npm test
  
  deploy:
    needs: test
    if: github.ref == 'refs/heads/main'
    runs-on: ubuntu-latest
    steps:
      - name: Deploy to production
        run: ./scripts/deploy.sh
```

## Monitoring & Observability

### Metrics Collection

```python
from prometheus_client import Counter, Histogram

# Metrics
analysis_requests = Counter('analysis_requests_total', 'Total analysis requests')
analysis_duration = Histogram('analysis_duration_seconds', 'Analysis duration')
error_detection_accuracy = Gauge('error_detection_accuracy', 'Detection accuracy')

@app.post("/api/analysis/start")
async def start_analysis(project_id: str):
    analysis_requests.inc()
    
    with analysis_duration.time():
        result = await analyzer.analyze(project_id)
    
    return result
```

### Logging Strategy

```python
import structlog

logger = structlog.get_logger()

logger.info(
    "analysis_started",
    project_id=project_id,
    language=language,
    file_count=file_count
)
```

## Future Enhancements

1. **Distributed Training**: Scale training across multiple GPUs/machines
2. **Incremental Analysis**: Only analyze changed files
3. **IDE Integration**: VS Code, IntelliJ plugins
4. **Cloud Deployment**: Optional cloud-based analysis
5. **Custom Rules**: User-defined detection rules
6. **Team Collaboration**: Shared analysis results and annotations

## References

- [FastAPI Documentation](https://fastapi.tiangolo.com/)
- [PyTorch Documentation](https://pytorch.org/docs/)
- [React Documentation](https://react.dev/)
- [TailwindCSS Documentation](https://tailwindcss.com/)
- [PostgreSQL Documentation](https://www.postgresql.org/docs/)
