# Error Scenario Tests

## Overview

This document describes the comprehensive error scenario tests implemented for the AI Code Analyzer system.

## Test Coverage

### Backend Tests (`test_error_scenarios.py`)

#### 1. Network Failure Scenarios
- **Database connection failure**: Tests handling when database is unavailable
- **Cache connection failure**: Tests graceful degradation when cache fails
- **File system failure**: Tests handling of disk I/O errors
- **Model inference failure**: Tests handling of AI model errors (CUDA OOM, etc.)

#### 2. Invalid Input Scenarios
- **Empty file upload**: Tests rejection of empty files
- **Corrupted ZIP files**: Tests handling of malformed archives
- **Missing file parameter**: Tests validation of required parameters
- **Invalid project ID formats**: Tests sanitization of IDs (path traversal, XSS, SQL injection)
- **Invalid confidence thresholds**: Tests range validation (must be 0-1)
- **Invalid analysis time**: Tests numeric validation
- **Malformed JSON**: Tests JSON parsing error handling
- **Missing required fields**: Tests field validation
- **Invalid export formats**: Tests format validation
- **Invalid query parameters**: Tests pagination and sorting validation

#### 3. Memory Constraint Scenarios
- **Oversized project upload**: Tests file size limits (>1GB)
- **Out of memory during analysis**: Tests OOM error handling
- **Large file upload handling**: Tests handling of large but valid files
- **Insufficient VRAM**: Tests CPU fallback when GPU memory is low

#### 4. Timeout Scenarios
- **Slow file processing**: Tests timeout handling during upload
- **Analysis timeout**: Tests max analysis time enforcement
- **Long-running requests**: Tests request timeout handling

#### 5. Concurrent Request Scenarios
- **Concurrent health checks**: Tests multiple simultaneous requests
- **Concurrent settings reads**: Tests read concurrency
- **Concurrent settings updates**: Tests write concurrency and last-write-wins
- **Concurrent project list requests**: Tests database query concurrency
- **Race condition prevention**: Tests atomic operations

#### 6. Error Message Quality
- **Consistent error format**: Tests all errors have `detail` field
- **Validation error details**: Tests helpful validation messages
- **Not found messages**: Tests clear 404 messages
- **Method not allowed**: Tests 405 error messages

#### 7. Graceful Degradation
- **Cache unavailable fallback**: Tests system works without cache
- **GPU unavailable CPU fallback**: Tests CPU-only mode
- **Partial service degradation**: Tests core services remain available

#### 8. Resource Cleanup
- **Cleanup on upload failure**: Tests temporary file deletion
- **Cleanup on analysis failure**: Tests resource release

#### 9. Security Error Handling
- **Path traversal prevention**: Tests `../` attack prevention
- **SQL injection prevention**: Tests parameterized queries
- **XSS prevention**: Tests input sanitization

#### 10. Edge Cases
- **Empty project name**: Tests empty string handling
- **Very long project name**: Tests length limits
- **Unicode in project name**: Tests international character support
- **Zero confidence threshold**: Tests boundary value
- **Maximum confidence threshold**: Tests boundary value

### Frontend Tests (`error-scenarios.test.tsx`)

#### 1. Network Failure Scenarios
- **API connection timeout**: Tests timeout error display
- **Network disconnection**: Tests offline error handling
- **500 Internal Server Error**: Tests server error display
- **503 Service Unavailable**: Tests retry messaging
- **404 Not Found**: Tests not found error display
- **401 Unauthorized**: Tests authentication error handling
- **429 Rate Limit Exceeded**: Tests rate limit messaging
- **Retry with exponential backoff**: Tests automatic retry logic
- **Partial API response**: Tests incomplete data handling
- **Malformed JSON response**: Tests JSON parsing errors

#### 2. Invalid Input Scenarios
- **File upload size validation**: Tests client-side size limits
- **File type validation**: Tests ZIP file requirement
- **Confidence threshold range validation**: Tests 0-1 range
- **Empty form submission**: Tests required field validation
- **Input sanitization**: Tests XSS prevention
- **Special characters in search**: Tests special character handling
- **Numeric input validation**: Tests number-only fields

#### 3. Memory Constraint Scenarios
- **Large dataset rendering**: Tests virtualization/pagination
- **Memory-intensive chart rendering**: Tests data sampling
- **Resource cleanup on unmount**: Tests memory leak prevention
- **Image loading failures**: Tests fallback images

#### 4. Timeout Scenarios
- **Loading state during slow requests**: Tests loading indicators
- **Request cancellation on unmount**: Tests AbortController usage
- **Analysis timeout handling**: Tests timeout messaging

#### 5. Concurrent Request Scenarios
- **Multiple simultaneous API calls**: Tests parallel requests
- **Duplicate request prevention**: Tests request deduplication
- **Race condition handling**: Tests last-response-wins

#### 6. Error Message Quality
- **User-friendly error messages**: Tests non-technical messages
- **Actionable error messages**: Tests suggested actions
- **Development mode details**: Tests detailed errors in dev mode

#### 7. Graceful Degradation
- **localStorage unavailable**: Tests fallback when storage fails
- **Missing optional features**: Tests WebSocket fallback
- **Chart rendering failures**: Tests fallback displays

#### 8. Resource Cleanup
- **Request cancellation on navigation**: Tests cleanup
- **Interval and timer cleanup**: Tests clearInterval/clearTimeout
- **Event listener removal**: Tests removeEventListener

## Running the Tests

### Backend Tests

```bash
# Run all error scenario tests
cd backend
python -m pytest tests/integration/test_error_scenarios.py -v

# Run specific test class
python -m pytest tests/integration/test_error_scenarios.py::TestNetworkFailures -v

# Run specific test
python -m pytest tests/integration/test_error_scenarios.py::TestInvalidInputs::test_upload_empty_file -v
```

### Frontend Tests

```bash
# Run all error scenario tests
cd frontend
npm test src/tests/integration/error-scenarios.test.tsx

# Run with coverage
npm test -- --coverage src/tests/integration/error-scenarios.test.tsx

# Run in watch mode
npm test -- --watch src/tests/integration/error-scenarios.test.tsx
```

## Test Requirements

### Backend
- Python 3.10+
- pytest
- FastAPI TestClient
- unittest.mock for mocking
- tempfile for test fixtures

### Frontend
- Vitest
- React Testing Library
- Mock axios for API calls
- React Query for state management

## Error Handling Best Practices

### Backend
1. **Always return appropriate HTTP status codes**
   - 400 for client errors
   - 404 for not found
   - 422 for validation errors
   - 500 for server errors

2. **Provide consistent error response format**
   ```json
   {
     "detail": "Error message"
   }
   ```

3. **Log all errors with context**
   ```python
   logger.error(f"Failed to process file: {filename}", exc_info=True)
   ```

4. **Clean up resources in finally blocks**
   ```python
   try:
       process_file(path)
   finally:
       cleanup_temp_files()
   ```

### Frontend
1. **Display user-friendly error messages**
   - Avoid technical jargon
   - Suggest corrective actions
   - Provide support contact info

2. **Handle loading and error states**
   ```typescript
   if (isLoading) return <LoadingSpinner />
   if (error) return <ErrorMessage error={error} />
   return <DataDisplay data={data} />
   ```

3. **Cancel requests on unmount**
   ```typescript
   useEffect(() => {
     const controller = new AbortController()
     fetchData({ signal: controller.signal })
     return () => controller.abort()
   }, [])
   ```

4. **Implement retry logic for transient failures**
   ```typescript
   const queryClient = new QueryClient({
     defaultOptions: {
       queries: {
         retry: 3,
         retryDelay: (attemptIndex) => Math.min(1000 * 2 ** attemptIndex, 30000),
       },
     },
   })
   ```

## Known Limitations

1. **Database dependency**: Some backend tests require psycopg2 and a test database. These tests use mocking to avoid this dependency where possible.

2. **WebSocket testing**: Real-time features require additional setup for WebSocket testing.

3. **File upload testing**: Large file uploads are simulated rather than using actual large files for performance.

4. **Concurrent testing**: Thread pool size is limited to avoid overwhelming the test environment.

## Future Improvements

1. **Add chaos engineering tests**: Randomly inject failures to test resilience
2. **Add performance degradation tests**: Test behavior under high load
3. **Add network latency simulation**: Test with various network conditions
4. **Add browser compatibility tests**: Test error handling across browsers
5. **Add accessibility tests**: Ensure error messages are accessible
6. **Add internationalization tests**: Test error messages in multiple languages

## Validation Checklist

- [x] Network failures handled gracefully
- [x] Invalid inputs rejected with clear messages
- [x] Memory constraints enforced
- [x] Timeouts handled appropriately
- [x] Concurrent requests handled safely
- [x] Error messages are user-friendly
- [x] System degrades gracefully
- [x] Resources cleaned up properly
- [x] Security vulnerabilities prevented
- [x] Edge cases covered

## Related Documentation

- [API Conventions](../../../.kiro/steering/api-conventions.md)
- [Testing Strategy](../../../.kiro/steering/testing.md)
- [Error Handling Guide](../../../docs/error-handling.md)
