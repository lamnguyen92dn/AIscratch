# AI Code Analyzer API - Quick Start Guide

## Getting Started in 5 Minutes

This guide will help you get started with the AI Code Analyzer API quickly.

## Prerequisites

- Python 3.10+
- FastAPI backend running on `http://localhost:8000`
- A code project to analyze (as a ZIP file or folder)

## Step 1: Start the API Server

```bash
cd backend
uvicorn main:app --reload
```

The API will be available at `http://localhost:8000`

## Step 2: View Interactive Documentation

Open your browser and navigate to:
- **Swagger UI**: http://localhost:8000/docs
- **ReDoc**: http://localhost:8000/redoc

These provide interactive API documentation where you can test endpoints directly.

## Step 3: Upload a Project

### Using cURL

```bash
curl -X POST "http://localhost:8000/api/projects/upload?auto_delete=true" \
  -H "Content-Type: multipart/form-data" \
  -F "file=@/path/to/your/project.zip"
```

### Using Python

```python
import requests

with open("project.zip", "rb") as f:
    response = requests.post(
        "http://localhost:8000/api/projects/upload",
        files={"file": f},
        params={"auto_delete": True}
    )
    
project = response.json()
print(f"Project ID: {project['id']}")
print(f"Files: {project['files_count']}")
print(f"Languages: {', '.join(project['languages'])}")
```

### Using JavaScript

```javascript
const formData = new FormData();
formData.append('file', fileInput.files[0]);

const response = await fetch(
  'http://localhost:8000/api/projects/upload?auto_delete=true',
  {
    method: 'POST',
    body: formData
  }
);

const project = await response.json();
console.log('Project ID:', project.id);
```

## Step 4: Start Analysis

### Using cURL

```bash
curl -X POST "http://localhost:8000/api/analysis/start?project_id=proj_a1b2c3d4" \
  -H "Content-Type: application/json" \
  -d '{
    "confidence_threshold": 0.7,
    "max_analysis_time": 300
  }'
```

### Using Python

```python
response = requests.post(
    "http://localhost:8000/api/analysis/start",
    params={"project_id": project["id"]},
    json={
        "confidence_threshold": 0.7,
        "max_analysis_time": 300
    }
)

analysis = response.json()
print(f"Analysis ID: {analysis['id']}")
print(f"Status: {analysis['status']}")
```

## Step 5: Check Analysis Status

### Using Python (Polling)

```python
import time

while True:
    response = requests.get(
        f"http://localhost:8000/api/analysis/{analysis['id']}/status"
    )
    status = response.json()
    
    print(f"Status: {status['status']} - Progress: {status['progress']}%")
    
    if status['status'] in ['completed', 'failed', 'cancelled']:
        break
    
    time.sleep(5)  # Wait 5 seconds before checking again
```

### Using WebSocket (Real-time)

```javascript
const ws = new WebSocket(`ws://localhost:8000/ws/analysis/${analysisId}`);

ws.onmessage = (event) => {
  const update = JSON.parse(event.data);
  
  if (update.type === 'progress') {
    console.log(`Progress: ${update.data.progress}%`);
    console.log(`Stage: ${update.data.stage}`);
    console.log(`Current file: ${update.data.current_file}`);
  } else if (update.type === 'completed') {
    console.log('Analysis completed!');
    ws.close();
  }
};
```

## Step 6: Get the Report

### Using Python

```python
if status['status'] == 'completed':
    response = requests.get(
        f"http://localhost:8000/api/analysis/{analysis['id']}/report"
    )
    report = response.json()
    
    print(f"\n=== Analysis Report ===")
    print(f"Total Errors: {report['total_errors_found']}")
    print(f"Critical: {report['critical_count']}")
    print(f"High: {report['high_count']}")
    print(f"Medium: {report['medium_count']}")
    print(f"Low: {report['low_count']}")
    print(f"Accuracy: {report['accuracy_estimate']:.1%}")
    print(f"False Positive Rate: {report['false_positive_estimate']:.1%}")
    
    print(f"\n=== Errors ===")
    for error in report['errors'][:5]:  # Show first 5 errors
        print(f"\n{error['severity'].upper()}: {error['type']}")
        print(f"  File: {error['file_path']}:{error['line_number']}")
        print(f"  Message: {error['message']}")
        print(f"  Confidence: {error['confidence']:.2f}")
```

## Step 7: Export the Report

### Export as JSON

```python
response = requests.get(
    f"http://localhost:8000/api/reports/{analysis['id']}/export/json"
)

with open("report.json", "wb") as f:
    f.write(response.content)
```

### Export as HTML

```python
response = requests.get(
    f"http://localhost:8000/api/reports/{analysis['id']}/export/html"
)

with open("report.html", "wb") as f:
    f.write(response.content)
```

### Export as PDF

```python
response = requests.get(
    f"http://localhost:8000/api/reports/{analysis['id']}/export/pdf"
)

with open("report.pdf", "wb") as f:
    f.write(response.content)
```

## Complete Example Script

Here's a complete Python script that does everything:

```python
#!/usr/bin/env python3
"""Complete example of using the AI Code Analyzer API."""

import requests
import time
import sys

BASE_URL = "http://localhost:8000/api"

def main():
    if len(sys.argv) < 2:
        print("Usage: python analyze.py <project.zip>")
        sys.exit(1)
    
    project_file = sys.argv[1]
    
    # 1. Upload project
    print("Uploading project...")
    with open(project_file, "rb") as f:
        response = requests.post(
            f"{BASE_URL}/projects/upload",
            files={"file": f},
            params={"auto_delete": True}
        )
    
    if response.status_code != 201:
        print(f"Error uploading project: {response.text}")
        sys.exit(1)
    
    project = response.json()
    print(f"✓ Project uploaded: {project['id']}")
    print(f"  Files: {project['files_count']}")
    print(f"  Languages: {', '.join(project['languages'])}")
    
    # 2. Start analysis
    print("\nStarting analysis...")
    response = requests.post(
        f"{BASE_URL}/analysis/start",
        params={"project_id": project["id"]},
        json={
            "confidence_threshold": 0.7,
            "max_analysis_time": 300
        }
    )
    
    if response.status_code != 202:
        print(f"Error starting analysis: {response.text}")
        sys.exit(1)
    
    analysis = response.json()
    print(f"✓ Analysis started: {analysis['id']}")
    
    # 3. Poll for status
    print("\nWaiting for analysis to complete...")
    while True:
        response = requests.get(
            f"{BASE_URL}/analysis/{analysis['id']}/status"
        )
        status = response.json()
        
        print(f"  Status: {status['status']} - Progress: {status['progress']}%", end='\r')
        
        if status['status'] == 'completed':
            print("\n✓ Analysis completed!")
            break
        elif status['status'] in ['failed', 'cancelled']:
            print(f"\n✗ Analysis {status['status']}")
            if status.get('error_message'):
                print(f"  Error: {status['error_message']}")
            sys.exit(1)
        
        time.sleep(5)
    
    # 4. Get report
    print("\nFetching report...")
    response = requests.get(
        f"{BASE_URL}/analysis/{analysis['id']}/report"
    )
    
    if response.status_code != 200:
        print(f"Error fetching report: {response.text}")
        sys.exit(1)
    
    report = response.json()
    
    # 5. Display results
    print("\n" + "="*50)
    print("ANALYSIS REPORT")
    print("="*50)
    print(f"\nProject: {project['name']}")
    print(f"Duration: {report['duration_seconds']}s")
    print(f"Files Analyzed: {report['total_files_analyzed']}")
    print(f"Lines of Code: {report['total_lines_analyzed']}")
    
    print(f"\n--- Error Summary ---")
    print(f"Total Errors: {report['total_errors_found']}")
    print(f"  Critical: {report['critical_count']}")
    print(f"  High: {report['high_count']}")
    print(f"  Medium: {report['medium_count']}")
    print(f"  Low: {report['low_count']}")
    
    print(f"\n--- Quality Metrics ---")
    print(f"Accuracy Estimate: {report['accuracy_estimate']:.1%}")
    print(f"False Positive Rate: {report['false_positive_estimate']:.1%}")
    
    if report.get('errors'):
        print(f"\n--- Top Errors ---")
        for i, error in enumerate(report['errors'][:5], 1):
            print(f"\n{i}. [{error['severity'].upper()}] {error['type']}")
            print(f"   File: {error['file_path']}:{error['line_number']}")
            print(f"   Message: {error['message']}")
            print(f"   Confidence: {error['confidence']:.2f}")
    
    # 6. Export report
    print("\n\nExporting report...")
    response = requests.get(
        f"{BASE_URL}/reports/{analysis['id']}/export/json"
    )
    
    with open("report.json", "wb") as f:
        f.write(response.content)
    print("✓ Report saved to report.json")
    
    print("\n" + "="*50)
    print("Analysis complete!")
    print("="*50)

if __name__ == "__main__":
    main()
```

Save this as `analyze.py` and run:

```bash
python analyze.py project.zip
```

## Common Use Cases

### 1. Batch Analysis

Analyze multiple projects:

```python
projects = ["project1.zip", "project2.zip", "project3.zip"]

for project_file in projects:
    # Upload and analyze each project
    # ... (use code from above)
```

### 2. CI/CD Integration

Add to your CI/CD pipeline:

```yaml
# .github/workflows/code-analysis.yml
name: Code Analysis

on: [push, pull_request]

jobs:
  analyze:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v2
      
      - name: Create ZIP
        run: zip -r project.zip . -x "*.git*"
      
      - name: Analyze Code
        run: python analyze.py project.zip
      
      - name: Upload Report
        uses: actions/upload-artifact@v2
        with:
          name: analysis-report
          path: report.json
```

### 3. Custom Filtering

Filter errors by severity and confidence:

```python
report = response.json()

# Get only critical errors with high confidence
critical_errors = [
    error for error in report['errors']
    if error['severity'] == 'critical' and error['confidence'] >= 0.8
]

print(f"Found {len(critical_errors)} high-confidence critical errors")
```

## Next Steps

- Read the [full API documentation](API_DOCUMENTATION.md)
- Explore the [interactive Swagger UI](http://localhost:8000/docs)
- Check out [model training](API_DOCUMENTATION.md#training-api)
- Learn about [dataset management](API_DOCUMENTATION.md#datasets-api)

## Troubleshooting

### Connection Refused

Make sure the API server is running:
```bash
cd backend
uvicorn main:app --reload
```

### 404 Not Found

Check that you're using the correct base URL: `http://localhost:8000/api`

### Analysis Takes Too Long

Set a timeout in the analysis configuration:
```python
{
    "confidence_threshold": 0.7,
    "max_analysis_time": 300  # 5 minutes
}
```

### Out of Memory

For large projects, the analysis may require more memory. Consider:
- Reducing batch size in settings
- Enabling GPU acceleration
- Analyzing smaller portions of the project

## Support

For issues or questions:
- Check the [API Documentation](API_DOCUMENTATION.md)
- Visit the [Swagger UI](http://localhost:8000/docs)
- Open an issue on GitHub
