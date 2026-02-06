# Testing Strategy

## Testing Philosophy

- Write tests first (TDD) or alongside implementation
- Aim for >80% code coverage
- Test behavior, not implementation
- Keep tests fast, isolated, and deterministic
- Use property-based testing for core logic

## Backend Testing (Python)

### Test Structure
```
backend/tests/
├── unit/                    # Unit tests
│   ├── test_project_loader.py
│   ├── test_code_parser.py
│   └── test_error_detector.py
├── integration/             # Integration tests
│   ├── test_api_endpoints.py
│   └── test_analysis_pipeline.py
├── fixtures/                # Test data
│   ├── sample_projects/
│   └── mock_data.py
└── conftest.py             # Pytest configuration
```

### Unit Tests
```python
import pytest
from src.core.project_loader import ProjectLoader
from src.models.project import ProjectStructure

class TestProjectLoader:
    """Test ProjectLoader functionality."""
    
    @pytest.fixture
    def loader(self):
        """Create ProjectLoader instance."""
        return ProjectLoader()
    
    def test_load_zip_project_success(self, loader, tmp_path):
        """Test loading valid ZIP project."""
        # Arrange
        zip_path = tmp_path / "project.zip"
        create_test_zip(zip_path)
        
        # Act
        project = loader.load_zip_project(str(zip_path))
        
        # Assert
        assert isinstance(project, ProjectStructure)
        assert len(project.files) > 0
        assert project.size_mb < 1024
    
    def test_load_zip_project_too_large(self, loader):
        """Test loading oversized project raises error."""
        # Arrange
        large_zip = create_large_zip(size_gb=2)
        
        # Act & Assert
        with pytest.raises(ProjectTooLargeError):
            loader.load_zip_project(large_zip)
    
    @pytest.mark.parametrize("file_ext,expected", [
        (".py", True),
        (".js", True),
        (".txt", False),
        (".md", False),
    ])
    def test_filter_code_files(self, loader, file_ext, expected):
        """Test code file filtering."""
        files = [f"test{file_ext}"]
        result = loader.filter_code_files(files)
        assert (len(result) > 0) == expected
```

### Integration Tests
```python
from fastapi.testclient import TestClient
from src.main import app

client = TestClient(app)

def test_analyze_project_endpoint():
    """Test full analysis pipeline via API."""
    # Upload project
    with open("tests/fixtures/sample_project.zip", "rb") as f:
        response = client.post(
            "/api/v1/projects/upload",
            files={"file": ("project.zip", f, "application/zip")}
        )
    
    assert response.status_code == 200
    project_id = response.json()["project_id"]
    
    # Start analysis
    response = client.post(f"/api/v1/projects/{project_id}/analyze")
    assert response.status_code == 202
    
    # Get results
    response = client.get(f"/api/v1/projects/{project_id}/report")
    assert response.status_code == 200
    
    report = response.json()
    assert "errors" in report
    assert "metrics" in report
```

### Property-Based Tests
```python
from hypothesis import given, strategies as st
from src.core.severity_classifier import SeverityClassifier

class TestSeverityClassifier:
    """Property-based tests for severity classification."""
    
    @given(
        cyclomatic_complexity=st.integers(min_value=1, max_value=100),
        function_length=st.integers(min_value=1, max_value=500)
    )
    def test_complexity_severity_properties(
        self, 
        cyclomatic_complexity, 
        function_length
    ):
        """Test severity classification properties."""
        classifier = SeverityClassifier()
        
        error = create_mock_error(
            cyclomatic_complexity=cyclomatic_complexity,
            function_length=function_length
        )
        
        severity = classifier.classify_severity(error)
        
        # Property: High complexity should be at least Medium severity
        if cyclomatic_complexity > 15:
            assert severity in ['medium', 'high', 'critical']
        
        # Property: Very long functions should be at least Medium
        if function_length > 50:
            assert severity in ['medium', 'high', 'critical']
```

### Mocking
```python
from unittest.mock import Mock, patch, MagicMock

def test_error_detector_with_mock_model():
    """Test error detector with mocked AI model."""
    # Create mock model
    mock_model = Mock()
    mock_model.predict.return_value = [
        {'type': 'syntax_error', 'confidence': 0.95}
    ]
    
    # Test with mock
    detector = ErrorDetector(mock_model)
    errors = detector.detect("invalid code")
    
    assert len(errors) == 1
    assert errors[0].confidence == 0.95
    mock_model.predict.assert_called_once()

@patch('src.core.parser.CodeParser.parse_file')
def test_analysis_with_patched_parser(mock_parse):
    """Test analysis with patched parser."""
    mock_parse.return_value = create_mock_ast()
    
    analyzer = CodeAnalyzer()
    result = analyzer.analyze("test.py")
    
    assert result is not None
    mock_parse.assert_called_with("test.py")
```

### Test Fixtures
```python
# conftest.py
import pytest
from src.models.project import ProjectStructure

@pytest.fixture
def sample_project():
    """Create sample project for testing."""
    return ProjectStructure(
        name="test-project",
        files=[
            CodeFile(path="main.py", language="python", content="print('hello')"),
            CodeFile(path="utils.js", language="javascript", content="console.log('hi')")
        ],
        languages={"python", "javascript"},
        size_mb=0.1,
        metadata={}
    )

@pytest.fixture
def mock_database(monkeypatch):
    """Mock database connection."""
    mock_db = MagicMock()
    monkeypatch.setattr("src.storage.database.get_db", lambda: mock_db)
    return mock_db
```

## Frontend Testing (TypeScript/React)

### Test Structure
```
frontend/tests/
├── unit/                    # Unit tests
│   ├── components/
│   ├── hooks/
│   └── utils/
├── integration/             # Integration tests
│   └── pages/
└── e2e/                    # End-to-end tests
    └── scenarios/
```

### Component Tests (Vitest + React Testing Library)
```typescript
import { render, screen, fireEvent, waitFor } from '@testing-library/react'
import { describe, it, expect, vi } from 'vitest'
import { Dashboard } from '@/pages/Dashboard'
import { useAnalysisReport } from '@/hooks/useAnalysisReport'

// Mock hooks
vi.mock('@/hooks/useAnalysisReport')

describe('Dashboard', () => {
  it('renders project statistics', () => {
    // Arrange
    const mockReport = {
      totalProjects: 10,
      totalErrors: 42,
      accuracy: 95.5,
      fpr: 18.2
    }
    
    vi.mocked(useAnalysisReport).mockReturnValue({
      data: mockReport,
      isLoading: false,
      error: null
    })
    
    // Act
    render(<Dashboard />)
    
    // Assert
    expect(screen.getByText('10')).toBeInTheDocument()
    expect(screen.getByText('42')).toBeInTheDocument()
    expect(screen.getByText('95.5%')).toBeInTheDocument()
  })
  
  it('handles refresh button click', async () => {
    // Arrange
    const mockRefresh = vi.fn()
    render(<Dashboard onRefresh={mockRefresh} />)
    
    // Act
    const refreshButton = screen.getByRole('button', { name: /refresh/i })
    fireEvent.click(refreshButton)
    
    // Assert
    await waitFor(() => {
      expect(mockRefresh).toHaveBeenCalledTimes(1)
    })
  })
  
  it('displays loading state', () => {
    // Arrange
    vi.mocked(useAnalysisReport).mockReturnValue({
      data: null,
      isLoading: true,
      error: null
    })
    
    // Act
    render(<Dashboard />)
    
    // Assert
    expect(screen.getByTestId('loading-spinner')).toBeInTheDocument()
  })
})
```

### Hook Tests
```typescript
import { renderHook, waitFor } from '@testing-library/react'
import { describe, it, expect, vi } from 'vitest'
import { useAnalysisReport } from '@/hooks/useAnalysisReport'
import * as api from '@/api/client'

vi.mock('@/api/client')

describe('useAnalysisReport', () => {
  it('fetches report data successfully', async () => {
    // Arrange
    const mockReport = { id: '123', errors: [] }
    vi.mocked(api.getAnalysisReport).mockResolvedValue(mockReport)
    
    // Act
    const { result } = renderHook(() => useAnalysisReport('123'))
    
    // Assert
    await waitFor(() => {
      expect(result.current.data).toEqual(mockReport)
      expect(result.current.isLoading).toBe(false)
    })
  })
  
  it('handles error state', async () => {
    // Arrange
    const error = new Error('Network error')
    vi.mocked(api.getAnalysisReport).mockRejectedValue(error)
    
    // Act
    const { result } = renderHook(() => useAnalysisReport('123'))
    
    // Assert
    await waitFor(() => {
      expect(result.current.error).toEqual(error)
      expect(result.current.isLoading).toBe(false)
    })
  })
})
```

### Utility Tests
```typescript
import { describe, it, expect } from 'vitest'
import { formatDate, calculateMetrics } from '@/utils'

describe('formatDate', () => {
  it('formats date correctly', () => {
    const date = new Date('2024-01-15T10:30:00Z')
    expect(formatDate(date)).toBe('Jan 15, 2024')
  })
  
  it('handles invalid date', () => {
    expect(formatDate(null)).toBe('Invalid date')
  })
})

describe('calculateMetrics', () => {
  it('calculates error density', () => {
    const metrics = calculateMetrics({
      totalErrors: 10,
      totalLines: 1000
    })
    
    expect(metrics.errorDensity).toBe(10) // errors per 1000 lines
  })
})
```

## Test Coverage

### Coverage Requirements
- Overall: >80%
- Critical paths: >95%
- New code: 100%

### Running Coverage
```bash
# Backend
cd backend
pytest --cov=src --cov-report=html --cov-report=term

# Frontend
cd frontend
npm run test:coverage
```

### Coverage Reports
- HTML reports generated in `coverage/` directory
- View in browser: `open coverage/index.html`
- CI/CD fails if coverage drops below threshold

## Continuous Integration

### Pre-commit Hooks
```yaml
# .pre-commit-config.yaml
repos:
  - repo: local
    hooks:
      - id: pytest
        name: pytest
        entry: pytest
        language: system
        pass_filenames: false
        always_run: true
        
      - id: vitest
        name: vitest
        entry: npm run test
        language: system
        pass_filenames: false
        always_run: true
```

### CI Pipeline
```yaml
# .github/workflows/test.yml
name: Tests

on: [push, pull_request]

jobs:
  backend-tests:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v3
      - name: Set up Python
        uses: actions/setup-python@v4
        with:
          python-version: '3.10'
      - name: Install dependencies
        run: |
          cd backend
          pip install -r requirements.txt
      - name: Run tests
        run: |
          cd backend
          pytest --cov=src --cov-report=xml
      - name: Upload coverage
        uses: codecov/codecov-action@v3
        
  frontend-tests:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v3
      - name: Set up Node
        uses: actions/setup-node@v3
        with:
          node-version: '18'
      - name: Install dependencies
        run: |
          cd frontend
          npm ci
      - name: Run tests
        run: |
          cd frontend
          npm run test:coverage
```

## Best Practices

### Test Naming
- Use descriptive names: `test_load_zip_project_success`
- Follow pattern: `test_<what>_<condition>_<expected>`
- Group related tests in classes

### Test Data
- Use fixtures for reusable test data
- Keep test data minimal and focused
- Don't use production data in tests

### Assertions
- One logical assertion per test
- Use specific assertions: `assertEqual`, `assertRaises`
- Include helpful error messages

### Test Independence
- Tests should not depend on each other
- Clean up after tests (use fixtures/teardown)
- Use fresh data for each test

### Performance
- Keep unit tests fast (<100ms each)
- Use mocks to avoid slow operations
- Run slow tests separately (mark with `@pytest.mark.slow`)
