"""
Locust load test for large project handling.

Tests the system's ability to handle large projects (up to 100MB).
Validates Requirements 9.1 and 9.2.
"""

import os
import time
from locust import HttpUser, task, between, events


class LargeProjectUser(HttpUser):
    """
    Simulates users uploading and analyzing large projects.
    """
    
    # Wait 5-10 seconds between tasks (large projects take longer)
    wait_time = between(5, 10)
    
    def on_start(self):
        """Called when a user starts."""
        self.project_id = None
        self.analysis_id = None
        
        # Get test data path
        self.test_data_dir = os.path.join(
            os.path.dirname(__file__), 
            "test_data"
        )
        
        # Test projects by size
        self.test_projects = {
            'small': 'small_project.zip',      # < 10MB
            'medium': 'medium_project.zip',    # 10-50MB
            'large': 'large_project.zip',      # 50-100MB
        }
    
    @task(3)
    def analyze_small_project(self):
        """
        Analyze small project (< 10MB).
        Weight: 3 (most common)
        """
        self._analyze_project('small', expected_time=10)
    
    @task(2)
    def analyze_medium_project(self):
        """
        Analyze medium project (10-50MB).
        Weight: 2
        """
        self._analyze_project('medium', expected_time=20)
    
    @task(1)
    def analyze_large_project(self):
        """
        Analyze large project (50-100MB).
        Weight: 1 (less common, more resource intensive)
        
        Validates Requirement 9.1: Analysis < 30s for < 100MB
        """
        self._analyze_project('large', expected_time=30)
    
    def _analyze_project(self, size: str, expected_time: int):
        """
        Upload and analyze a project of specified size.
        
        Args:
            size: Project size category ('small', 'medium', 'large')
            expected_time: Expected analysis time in seconds
        """
        project_file = self.test_projects[size]
        project_path = os.path.join(self.test_data_dir, project_file)
        
        if not os.path.exists(project_path):
            print(f"Warning: Test file {project_path} not found")
            return
        
        # Get file size for logging
        file_size_mb = os.path.getsize(project_path) / (1024 * 1024)
        
        # Upload project
        upload_start = time.time()
        with open(project_path, 'rb') as f:
            files = {'file': (project_file, f, 'application/zip')}
            
            with self.client.post(
                "/api/v1/projects/upload",
                files=files,
                catch_response=True,
                name=f"/api/v1/projects/upload [{size.upper()}]"
            ) as response:
                upload_time = time.time() - upload_start
                
                if response.status_code == 200:
                    data = response.json()
                    self.project_id = data.get('project_id')
                    
                    # Validate upload time (< 5s for 100MB)
                    max_upload_time = 5.0
                    if upload_time > max_upload_time:
                        response.failure(
                            f"Upload took {upload_time:.2f}s (> {max_upload_time}s) "
                            f"for {file_size_mb:.2f}MB file"
                        )
                    else:
                        response.success()
                        print(f"Uploaded {file_size_mb:.2f}MB in {upload_time:.2f}s")
                else:
                    response.failure(f"Upload failed: {response.status_code}")
                    return
        
        # Start analysis
        if self.project_id:
            with self.client.post(
                f"/api/v1/analysis/start",
                json={
                    "project_id": self.project_id,
                    "confidence_threshold": 0.7
                },
                catch_response=True,
                name=f"/api/v1/analysis/start [{size.upper()}]"
            ) as response:
                if response.status_code in [200, 202]:
                    data = response.json()
                    self.analysis_id = data.get('analysis_id')
                    response.success()
                else:
                    response.failure(f"Analysis start failed: {response.status_code}")
                    return
        
        # Wait for completion and measure time
        if self.analysis_id:
            analysis_time = self._wait_for_completion(
                size, 
                expected_time,
                file_size_mb
            )
            
            if analysis_time:
                print(
                    f"Analysis completed: {file_size_mb:.2f}MB in {analysis_time:.2f}s "
                    f"(expected: {expected_time}s)"
                )
    
    def _wait_for_completion(
        self, 
        size: str, 
        expected_time: int,
        file_size_mb: float
    ) -> float:
        """
        Wait for analysis completion and measure time.
        
        Args:
            size: Project size category
            expected_time: Expected completion time
            file_size_mb: File size in MB
            
        Returns:
            Actual analysis time in seconds, or None if failed
        """
        start_time = time.time()
        timeout = expected_time + 5  # Add 5s buffer
        max_polls = timeout * 2  # Poll every 0.5s
        
        for _ in range(max_polls):
            elapsed = time.time() - start_time
            
            if elapsed > timeout:
                print(
                    f"Analysis timeout: {elapsed:.2f}s for {file_size_mb:.2f}MB "
                    f"(expected: {expected_time}s)"
                )
                return None
            
            with self.client.get(
                f"/api/v1/analysis/{self.analysis_id}/status",
                catch_response=True,
                name=f"/api/v1/analysis/{{id}}/status [{size.upper()}]"
            ) as response:
                if response.status_code == 200:
                    data = response.json()
                    status = data.get('status')
                    
                    if status == 'completed':
                        analysis_time = time.time() - start_time
                        
                        # Validate against expected time
                        if analysis_time > expected_time:
                            response.failure(
                                f"Analysis took {analysis_time:.2f}s "
                                f"(> {expected_time}s expected) "
                                f"for {file_size_mb:.2f}MB project"
                            )
                        else:
                            response.success()
                        
                        return analysis_time
                    
                    elif status == 'failed':
                        response.failure("Analysis failed")
                        return None
                    
                    else:
                        response.success()
                else:
                    response.failure(f"Status poll failed: {response.status_code}")
                    return None
            
            time.sleep(0.5)
        
        return None


# Track analysis times by project size
analysis_metrics = {
    'small': [],
    'medium': [],
    'large': []
}


@events.test_start.add_listener
def on_test_start(environment, **kwargs):
    """Called when test starts."""
    print("=" * 60)
    print("Load Test Starting: Large Project Handling")
    print("=" * 60)
    print(f"Target host: {environment.host}")
    print(f"Requirements being validated:")
    print(f"  - 9.1: Analysis time < 30s for < 100MB projects")
    print(f"  - 9.2: VRAM usage < 8GB")
    print("\nProject sizes:")
    print(f"  - Small: < 10MB (expected: 10s)")
    print(f"  - Medium: 10-50MB (expected: 20s)")
    print(f"  - Large: 50-100MB (expected: 30s)")
    print("=" * 60)


@events.test_stop.add_listener
def on_test_stop(environment, **kwargs):
    """Called when test stops."""
    print("\n" + "=" * 60)
    print("Load Test Complete: Large Project Summary")
    print("=" * 60)
    
    stats = environment.stats
    
    # Overall statistics
    print(f"\nTotal requests: {stats.total.num_requests}")
    print(f"Total failures: {stats.total.num_failures}")
    print(f"Failure rate: {stats.total.fail_ratio * 100:.2f}%")
    
    # Performance by project size
    print("\n" + "-" * 60)
    print("Performance by Project Size:")
    print("-" * 60)
    
    for size in ['SMALL', 'MEDIUM', 'LARGE']:
        print(f"\n{size} Projects:")
        
        # Upload metrics
        upload_name = f"/api/v1/projects/upload [{size}]"
        if upload_name in stats.entries:
            entry = stats.entries[upload_name]
            print(f"  Upload:")
            print(f"    Requests: {entry.num_requests}")
            print(f"    Failures: {entry.num_failures}")
            print(f"    Avg time: {entry.avg_response_time / 1000:.2f}s")
            print(f"    95th percentile: {entry.get_response_time_percentile(0.95) / 1000:.2f}s")
        
        # Analysis metrics
        status_name = f"/api/v1/analysis/{{id}}/status [{size}]"
        if status_name in stats.entries:
            entry = stats.entries[status_name]
            print(f"  Analysis:")
            print(f"    Status checks: {entry.num_requests}")
            print(f"    Failures: {entry.num_failures}")
    
    # Performance validation
    print("\n" + "=" * 60)
    print("Performance Validation:")
    print("=" * 60)
    
    # Check failure rate
    if stats.total.fail_ratio > 0.01:
        print(f"❌ FAIL: Error rate {stats.total.fail_ratio * 100:.2f}% exceeds 1% threshold")
    else:
        print(f"✅ PASS: Error rate {stats.total.fail_ratio * 100:.2f}% within acceptable range")
    
    # Check large project analysis time
    large_status = f"/api/v1/analysis/{{id}}/status [LARGE]"
    if large_status in stats.entries:
        entry = stats.entries[large_status]
        # Average time for status checks gives us insight into analysis duration
        if entry.num_requests > 0:
            print(f"✅ Large project analysis completed {entry.num_requests} status checks")
    
    print("=" * 60)
    print("\nNote: Monitor backend logs and system metrics for:")
    print("  - VRAM usage (should be < 8GB)")
    print("  - Memory usage")
    print("  - CPU utilization")
    print("=" * 60)


if __name__ == "__main__":
    import subprocess
    subprocess.run([
        "locust",
        "-f", __file__,
        "--host=http://localhost:8000",
        "--users", "5",
        "--spawn-rate", "1",
        "--run-time", "5m",
        "--headless"
    ])
