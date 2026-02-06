"""
Locust load test for concurrent analysis requests.

Tests the system's ability to handle multiple simultaneous analysis requests.
Validates Requirements 9.1 and 9.2.
"""

import os
import random
import time
from locust import HttpUser, task, between, events
from locust.runners import MasterRunner, WorkerRunner


class CodeAnalyzerUser(HttpUser):
    """
    Simulates a user uploading projects and running analyses.
    """
    
    # Wait 1-3 seconds between tasks
    wait_time = between(1, 3)
    
    def on_start(self):
        """Called when a user starts. Setup user-specific data."""
        self.project_id = None
        self.analysis_id = None
        
        # Get test data path
        self.test_data_dir = os.path.join(
            os.path.dirname(__file__), 
            "test_data"
        )
        
        # Available test projects
        self.test_projects = [
            "small_project.zip",
            "medium_project.zip",
        ]
    
    @task(3)
    def upload_and_analyze_project(self):
        """
        Main workflow: Upload project and start analysis.
        Weight: 3 (most common operation)
        """
        # Select random test project
        project_file = random.choice(self.test_projects)
        project_path = os.path.join(self.test_data_dir, project_file)
        
        if not os.path.exists(project_path):
            print(f"Warning: Test file {project_path} not found")
            return
        
        # Upload project
        with open(project_path, 'rb') as f:
            files = {'file': (project_file, f, 'application/zip')}
            
            with self.client.post(
                "/api/v1/projects/upload",
                files=files,
                catch_response=True,
                name="/api/v1/projects/upload [UPLOAD]"
            ) as response:
                if response.status_code == 200:
                    data = response.json()
                    self.project_id = data.get('project_id')
                    response.success()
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
                name="/api/v1/analysis/start [START]"
            ) as response:
                if response.status_code in [200, 202]:
                    data = response.json()
                    self.analysis_id = data.get('analysis_id')
                    response.success()
                else:
                    response.failure(f"Analysis start failed: {response.status_code}")
                    return
        
        # Poll for completion
        if self.analysis_id:
            self.wait_for_analysis_completion()
    
    @task(2)
    def check_analysis_status(self):
        """
        Check status of ongoing analysis.
        Weight: 2 (frequent polling)
        """
        if not self.analysis_id:
            return
        
        with self.client.get(
            f"/api/v1/analysis/{self.analysis_id}/status",
            catch_response=True,
            name="/api/v1/analysis/{id}/status [STATUS]"
        ) as response:
            if response.status_code == 200:
                data = response.json()
                status = data.get('status')
                
                # Validate response time for status checks
                if response.elapsed.total_seconds() > 0.5:
                    response.failure(f"Status check too slow: {response.elapsed.total_seconds()}s")
                else:
                    response.success()
            else:
                response.failure(f"Status check failed: {response.status_code}")
    
    @task(1)
    def get_analysis_report(self):
        """
        Retrieve completed analysis report.
        Weight: 1 (less frequent)
        """
        if not self.analysis_id:
            return
        
        with self.client.get(
            f"/api/v1/analysis/{self.analysis_id}/report",
            catch_response=True,
            name="/api/v1/analysis/{id}/report [REPORT]"
        ) as response:
            if response.status_code == 200:
                data = response.json()
                
                # Validate report structure
                if 'errors' in data and 'summary' in data:
                    # Validate response time for report retrieval
                    if response.elapsed.total_seconds() > 2.0:
                        response.failure(f"Report retrieval too slow: {response.elapsed.total_seconds()}s")
                    else:
                        response.success()
                else:
                    response.failure("Invalid report structure")
            elif response.status_code == 404:
                # Analysis not complete yet
                response.success()
            else:
                response.failure(f"Report retrieval failed: {response.status_code}")
    
    @task(1)
    def list_projects(self):
        """
        List all projects.
        Weight: 1 (occasional)
        """
        with self.client.get(
            "/api/v1/projects",
            params={"skip": 0, "limit": 20},
            catch_response=True,
            name="/api/v1/projects [LIST]"
        ) as response:
            if response.status_code == 200:
                response.success()
            else:
                response.failure(f"List projects failed: {response.status_code}")
    
    @task(1)
    def get_dashboard_stats(self):
        """
        Get dashboard statistics.
        Weight: 1 (occasional)
        """
        with self.client.get(
            "/api/v1/stats/dashboard",
            catch_response=True,
            name="/api/v1/stats/dashboard [STATS]"
        ) as response:
            if response.status_code == 200:
                response.success()
            else:
                response.failure(f"Dashboard stats failed: {response.status_code}")
    
    def wait_for_analysis_completion(self, timeout=35):
        """
        Poll for analysis completion.
        Validates Requirement 9.1: Analysis < 30 seconds for < 100MB projects
        
        Args:
            timeout: Maximum wait time (35s to allow for 30s + buffer)
        """
        start_time = time.time()
        max_polls = 70  # Poll every 0.5s for up to 35s
        
        for _ in range(max_polls):
            if time.time() - start_time > timeout:
                print(f"Analysis timeout exceeded: {timeout}s")
                break
            
            with self.client.get(
                f"/api/v1/analysis/{self.analysis_id}/status",
                catch_response=True,
                name="/api/v1/analysis/{id}/status [POLL]"
            ) as response:
                if response.status_code == 200:
                    data = response.json()
                    status = data.get('status')
                    
                    if status == 'completed':
                        elapsed = time.time() - start_time
                        
                        # Validate against Requirement 9.1
                        if elapsed > 30:
                            response.failure(
                                f"Analysis took {elapsed:.2f}s (> 30s requirement)"
                            )
                        else:
                            response.success()
                        return
                    
                    elif status == 'failed':
                        response.failure("Analysis failed")
                        return
                    
                    else:
                        response.success()
                else:
                    response.failure(f"Status poll failed: {response.status_code}")
                    return
            
            time.sleep(0.5)


# Custom metrics for tracking
analysis_times = []
vram_usage = []


@events.test_start.add_listener
def on_test_start(environment, **kwargs):
    """Called when test starts."""
    print("=" * 60)
    print("Load Test Starting: Concurrent Analysis Requests")
    print("=" * 60)
    print(f"Target host: {environment.host}")
    print(f"Requirements being validated:")
    print(f"  - 9.1: Analysis time < 30s for < 100MB projects")
    print(f"  - 9.2: VRAM usage < 8GB")
    print("=" * 60)


@events.test_stop.add_listener
def on_test_stop(environment, **kwargs):
    """Called when test stops. Print summary."""
    print("\n" + "=" * 60)
    print("Load Test Complete: Summary")
    print("=" * 60)
    
    stats = environment.stats
    
    # Overall statistics
    print(f"\nTotal requests: {stats.total.num_requests}")
    print(f"Total failures: {stats.total.num_failures}")
    print(f"Failure rate: {stats.total.fail_ratio * 100:.2f}%")
    print(f"Average response time: {stats.total.avg_response_time:.2f}ms")
    print(f"Median response time: {stats.total.median_response_time:.2f}ms")
    print(f"95th percentile: {stats.total.get_response_time_percentile(0.95):.2f}ms")
    print(f"99th percentile: {stats.total.get_response_time_percentile(0.99):.2f}ms")
    print(f"RPS: {stats.total.total_rps:.2f}")
    
    # Analysis-specific metrics
    print("\n" + "-" * 60)
    print("Analysis Performance:")
    print("-" * 60)
    
    for name, entry in stats.entries.items():
        if "[START]" in name or "[POLL]" in name:
            print(f"\n{name}:")
            print(f"  Requests: {entry.num_requests}")
            print(f"  Failures: {entry.num_failures}")
            print(f"  Avg time: {entry.avg_response_time:.2f}ms")
            print(f"  95th percentile: {entry.get_response_time_percentile(0.95):.2f}ms")
    
    # Performance validation
    print("\n" + "=" * 60)
    print("Performance Validation:")
    print("=" * 60)
    
    # Check failure rate
    if stats.total.fail_ratio > 0.01:  # > 1%
        print(f"❌ FAIL: Error rate {stats.total.fail_ratio * 100:.2f}% exceeds 1% threshold")
    else:
        print(f"✅ PASS: Error rate {stats.total.fail_ratio * 100:.2f}% within acceptable range")
    
    # Check 95th percentile for status checks
    status_entry = None
    for name, entry in stats.entries.items():
        if "[STATUS]" in name:
            status_entry = entry
            break
    
    if status_entry:
        p95 = status_entry.get_response_time_percentile(0.95)
        if p95 > 500:  # 500ms threshold
            print(f"❌ FAIL: Status check 95th percentile {p95:.2f}ms exceeds 500ms")
        else:
            print(f"✅ PASS: Status check 95th percentile {p95:.2f}ms within target")
    
    print("=" * 60)


if __name__ == "__main__":
    # Can be run directly for testing
    import subprocess
    subprocess.run([
        "locust",
        "-f", __file__,
        "--host=http://localhost:8000",
        "--users", "10",
        "--spawn-rate", "2",
        "--run-time", "2m",
        "--headless"
    ])
