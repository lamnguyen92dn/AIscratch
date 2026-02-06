# Project Structure

## Directory Organization

```
ai-code-analyzer/
├── backend/                    # Python backend with FastAPI
│   ├── src/
│   │   ├── api/               # REST API endpoints
│   │   │   ├── routes/        # Route handlers
│   │   │   └── middleware/    # API middleware
│   │   ├── core/              # Core business logic
│   │   │   ├── project_loader.py
│   │   │   ├── code_parser.py
│   │   │   ├── error_detector.py
│   │   │   ├── severity_classifier.py
│   │   │   └── report_generator.py
│   │   ├── models/            # Data models and schemas
│   │   │   ├── project.py
│   │   │   ├── error.py
│   │   │   └── report.py
│   │   ├── ai/                # AI/ML components
│   │   │   ├── network.py     # Neural network architecture
│   │   │   ├── training.py    # Training pipeline
│   │   │   ├── inference.py   # Inference engine
│   │   │   └── optimization.py # Model optimization
│   │   ├── parsers/           # Language-specific parsers
│   │   │   ├── python_parser.py
│   │   │   ├── javascript_parser.py
│   │   │   └── ...
│   │   ├── detectors/         # Error detection modules
│   │   │   ├── rule_based/    # Compiler-based detectors
│   │   │   └── ai_based/      # AI-powered detectors
│   │   ├── storage/           # Database and cache
│   │   │   ├── database.py
│   │   │   └── cache.py
│   │   └── utils/             # Utility functions
│   ├── tests/                 # Backend tests
│   │   ├── unit/
│   │   ├── integration/
│   │   └── fixtures/
│   ├── requirements.txt       # Python dependencies
│   └── main.py               # Application entry point
│
├── frontend/                  # React frontend with TypeScript
│   ├── src/
│   │   ├── components/        # React components
│   │   │   ├── ui/           # Reusable UI components
│   │   │   ├── dashboard/    # Dashboard components
│   │   │   ├── projects/     # Project management
│   │   │   ├── reports/      # Report viewer
│   │   │   └── settings/     # Settings components
│   │   ├── pages/            # Page components
│   │   │   ├── Dashboard.tsx
│   │   │   ├── ProjectManagement.tsx
│   │   │   ├── AnalysisReport.tsx
│   │   │   ├── Settings.tsx
│   │   │   └── ModelConfiguration.tsx
│   │   ├── store/            # Redux store
│   │   │   ├── slices/       # Redux slices
│   │   │   └── store.ts
│   │   ├── api/              # API client
│   │   │   └── client.ts
│   │   ├── hooks/            # Custom React hooks
│   │   ├── types/            # TypeScript types
│   │   ├── utils/            # Utility functions
│   │   ├── App.tsx           # Main app component
│   │   └── main.tsx          # Entry point
│   ├── public/               # Static assets
│   ├── tests/                # Frontend tests
│   ├── package.json          # Node dependencies
│   ├── tsconfig.json         # TypeScript config
│   ├── vite.config.ts        # Vite config
│   └── tailwind.config.js    # TailwindCSS config
│
├── docs/                      # Documentation
│   ├── api/                  # API documentation
│   ├── architecture/         # Architecture docs
│   └── user-guide/           # User guides
│
├── scripts/                   # Utility scripts
│   ├── setup.sh              # Setup script
│   ├── train_model.py        # Model training script
│   └── migrate_db.py         # Database migration
│
├── .kiro/                     # Kiro configuration
│   ├── specs/                # Feature specifications
│   └── steering/             # Steering documents
│
├── .git/                      # Git repository
├── .gitignore                # Git ignore rules
├── README.md                 # Project README
└── docker-compose.yml        # Docker services config
```

## Key Architectural Patterns

### Backend Architecture

- **Layered Architecture**: API → Core Logic → Data Access
- **Dependency Injection**: Services injected via FastAPI dependencies
- **Hybrid Detection**: Rule-based detectors (100% accuracy) + AI-based detectors (complex patterns)
- **Modular Parsers**: Each language has dedicated parser module
- **Pipeline Pattern**: Project → Parse → Detect → Classify → Report

### Frontend Architecture

- **Component-Based**: Reusable UI components in `components/ui/`
- **Page Components**: Top-level pages in `pages/`
- **State Management**: Redux Toolkit for global state
- **API Layer**: Centralized API client with Axios
- **Type Safety**: Full TypeScript coverage

### AI/ML Architecture

- **Custom Neural Network**: Hybrid GNN + Transformer architecture
- **Memory Optimization**: Gradient checkpointing, mixed precision, model sharding
- **Training Pipeline**: Dataset validation → Augmentation → Training → Validation → Checkpointing
- **Inference Engine**: Optimized for local execution with <8GB VRAM

## File Naming Conventions

### Backend (Python)
- **Modules**: `snake_case.py` (e.g., `project_loader.py`)
- **Classes**: `PascalCase` (e.g., `ProjectLoader`)
- **Functions**: `snake_case` (e.g., `load_project`)
- **Constants**: `UPPER_SNAKE_CASE` (e.g., `MAX_PROJECT_SIZE`)

### Frontend (TypeScript/React)
- **Components**: `PascalCase.tsx` (e.g., `Dashboard.tsx`)
- **Utilities**: `camelCase.ts` (e.g., `formatDate.ts`)
- **Types**: `PascalCase` interfaces/types (e.g., `ProjectStructure`)
- **Hooks**: `use` prefix (e.g., `useAnalysisReport`)

## Code Organization Principles

1. **Separation of Concerns**: Each module has single responsibility
2. **DRY (Don't Repeat Yourself)**: Shared logic in utilities
3. **Testability**: Pure functions and dependency injection
4. **Modularity**: Easy to add new languages, detectors, or features
5. **Type Safety**: Full type coverage in TypeScript and Python type hints
