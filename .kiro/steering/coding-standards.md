# Coding Standards

## Python (Backend)

### Style Guide
- Follow PEP 8 style guide
- Use Black formatter with default settings (88 character line length)
- Use Pylint for static analysis (minimum score: 8.0/10)
- Use type hints for all function signatures and class attributes

### Naming Conventions
```python
# Modules and packages
my_module.py
my_package/

# Classes
class ProjectLoader:
class CodeAnalyzerNetwork:

# Functions and methods
def load_project():
def parse_file():

# Constants
MAX_PROJECT_SIZE = 1024
DEFAULT_CONFIDENCE_THRESHOLD = 0.5

# Private methods/attributes
def _internal_method():
self._private_attribute = value
```

### Code Organization
```python
# Import order (enforced by isort)
# 1. Standard library
import os
from typing import List, Optional

# 2. Third-party
import torch
from fastapi import FastAPI

# 3. Local application
from src.models.project import ProjectStructure
from src.core.parser import CodeParser
```

### Type Hints
```python
# Always use type hints
def analyze_project(
    project_path: str,
    confidence_threshold: float = 0.5
) -> AnalysisReport:
    """Analyze a project and return report."""
    pass

# Use Optional for nullable values
def get_error_by_id(error_id: str) -> Optional[DetectedError]:
    pass

# Use List, Dict for collections
def get_all_errors() -> List[DetectedError]:
    pass
```

### Docstrings
```python
def detect_errors(ast: AST, code: str, language: str) -> List[DetectedError]:
    """
    Detect errors in code using hybrid approach.
    
    Args:
        ast: Abstract syntax tree of the code
        code: Source code as string
        language: Programming language identifier
        
    Returns:
        List of detected errors with confidence scores
        
    Raises:
        ValueError: If language is not supported
        ParsingError: If AST is invalid
    """
    pass
```

### Error Handling
```python
# Use specific exceptions
class ProjectTooLargeError(Exception):
    """Raised when project exceeds size limit."""
    pass

# Always log errors
try:
    result = process_file(file_path)
except FileNotFoundError as e:
    logger.error(f"File not found: {file_path}", exc_info=True)
    raise
except Exception as e:
    logger.exception(f"Unexpected error processing {file_path}")
    raise ProcessingError(f"Failed to process file: {e}") from e
```

### Class Structure
```python
class ErrorDetector:
    """Detect errors in code."""
    
    # Class constants
    DEFAULT_THRESHOLD = 0.5
    
    def __init__(self, model: CodeAnalyzerNetwork):
        """Initialize detector with model."""
        self.model = model
        self._cache: Dict[str, List[DetectedError]] = {}
        
    def detect(self, code: str) -> List[DetectedError]:
        """Public method."""
        return self._detect_internal(code)
        
    def _detect_internal(self, code: str) -> List[DetectedError]:
        """Private helper method."""
        pass
```

## TypeScript/React (Frontend)

### Style Guide
- Use ESLint with Airbnb config
- Use Prettier for formatting (2 spaces, single quotes, no semicolons)
- Use TypeScript strict mode
- Prefer functional components with hooks over class components

### Naming Conventions
```typescript
// Components (PascalCase)
const Dashboard = () => {}
const ErrorList = () => {}

// Hooks (camelCase with 'use' prefix)
const useAnalysisReport = () => {}
const useProjectList = () => {}

// Utilities (camelCase)
const formatDate = () => {}
const calculateMetrics = () => {}

// Types/Interfaces (PascalCase)
interface ProjectStructure {}
type ErrorSeverity = 'critical' | 'high' | 'medium' | 'low'

// Constants (UPPER_SNAKE_CASE)
const MAX_FILE_SIZE = 1024
const API_BASE_URL = '/api/v1'
```

### Component Structure
```typescript
// Imports
import { useState, useEffect } from 'react'
import { useParams } from 'react-router-dom'
import { Card } from '@/components/ui/Card'
import { useAnalysisReport } from '@/hooks/useAnalysisReport'
import type { AnalysisReport } from '@/types'

// Types
interface DashboardProps {
  projectId: string
  onAnalysisComplete?: (report: AnalysisReport) => void
}

// Component
export const Dashboard = ({ projectId, onAnalysisComplete }: DashboardProps) => {
  // Hooks
  const [isLoading, setIsLoading] = useState(false)
  const { data: report } = useAnalysisReport(projectId)
  
  // Effects
  useEffect(() => {
    if (report) {
      onAnalysisComplete?.(report)
    }
  }, [report, onAnalysisComplete])
  
  // Handlers
  const handleRefresh = () => {
    setIsLoading(true)
    // ...
  }
  
  // Render
  return (
    <div className="dashboard">
      {/* Component JSX */}
    </div>
  )
}
```

### Type Definitions
```typescript
// Use interfaces for objects
interface Project {
  id: string
  name: string
  createdAt: Date
}

// Use type for unions, primitives
type Status = 'pending' | 'analyzing' | 'completed' | 'failed'
type ErrorCallback = (error: Error) => void

// Avoid 'any', use 'unknown' if needed
const parseData = (data: unknown): Project => {
  // Type guard
  if (isProject(data)) {
    return data
  }
  throw new Error('Invalid project data')
}
```

### React Best Practices
```typescript
// Use functional components
const MyComponent = () => {
  return <div>Content</div>
}

// Destructure props
const ErrorCard = ({ error, onDismiss }: ErrorCardProps) => {
  // ...
}

// Use optional chaining
const errorCount = report?.errors?.length ?? 0

// Memoize expensive computations
const sortedErrors = useMemo(
  () => errors.sort((a, b) => b.confidence - a.confidence),
  [errors]
)

// Memoize callbacks passed to children
const handleClick = useCallback(() => {
  console.log('clicked')
}, [])
```

### TailwindCSS Conventions
```typescript
// Use semantic class grouping
<div className="
  flex items-center justify-between
  px-4 py-2
  bg-white rounded-lg shadow-sm
  hover:shadow-md transition-shadow
">
  Content
</div>

// Extract repeated patterns to components
const Card = ({ children, className = '' }) => (
  <div className={`bg-white rounded-lg shadow-sm p-6 ${className}`}>
    {children}
  </div>
)
```

## General Principles

### Code Quality
- Keep functions small and focused (max 50 lines)
- Avoid deep nesting (max 3 levels)
- Use meaningful variable names (no single letters except loop counters)
- Write self-documenting code, add comments only for complex logic
- Follow DRY principle - extract repeated code into functions

### Performance
- Avoid premature optimization
- Profile before optimizing
- Cache expensive computations
- Use lazy loading for large datasets
- Implement pagination for lists

### Security
- Never commit secrets or API keys
- Validate all user inputs
- Sanitize data before database queries
- Use parameterized queries to prevent SQL injection
- Encrypt sensitive data at rest and in transit

### Testing
- Write tests alongside code, not after
- Aim for >80% code coverage
- Test edge cases and error conditions
- Use descriptive test names
- Keep tests independent and isolated

### Git Commit Messages
```
feat: add error detection for Python syntax
fix: resolve memory leak in AST parser
docs: update API documentation for /analyze endpoint
refactor: extract error classification logic
test: add unit tests for severity classifier
chore: update dependencies
```

### Code Review Checklist
- [ ] Code follows style guide
- [ ] All functions have type hints/types
- [ ] Tests are included and passing
- [ ] No console.log or print statements
- [ ] Error handling is appropriate
- [ ] Documentation is updated
- [ ] No security vulnerabilities
- [ ] Performance is acceptable
