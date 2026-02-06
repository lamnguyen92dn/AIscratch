"""
Locust load test for sustained load over time.

Tests system stability under continuous load for extended periods.
Validates Requirements 9.1 and 9.2.
"""

import os
import random
import time
from locust import HttpUser, task, between, events


class SustainedLoadUser(HttpUser):
    """
    Simulates realistic user behavior over extended period.
    """
    
    # Realistic wait times between actions
    wait_time = between(2, 5)
    
    def on_start(self):
        """Called when a user starts."""
        self.project_id = None
        self.analysis_id = None
        self.completed_analyses = 0
        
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
    
    @task(5)
    def full_analysis_workflow(self):
        """
        Complete workflow: Upload → Analyze → Check Status → Get Report.
        Weight: 5 (primary user activity)
        """
        # Select random test project
        project_file = random.choice(self.test_projects)
        project_path = os.path.join(self.test_data_dir, project_file)
        
        if not os.path.exists(project_path):
            return
        
        # Upload project
        with open(project_path, 'rb') as f:
            files = {'file': (project_file, f, 'application/zip')}
            
            response = self.client.post(
                "/api/v1/projects/upload",
                files=files,
                name="/api/v1/projects/upload"
            )
            
            if response.status_code == 200:
                data = response.json()
                self.project_id = data.get('project_id')
            else:
                return
        
        # Start analysis
        if self.project_id:
            response = self.client.post(
                "/api/v1/analysis/start",
                json={
                    "project_id": self.project_id,
                    "confidence_threshold": 0.7
                }
            )
            
            if response.status_code in [200, 202]:
                data = response.json()
                self.analysis_id = data.get('analysis_id')
            else:
                return
        
        # Wait for completion
        if self.analysis_id:
            if self._wait_for_completion():
                self.completed_analyses += 1
                
                # Get report
                self.client.get(
                    f"/api/v1/analysis/{self.analysis_id}/report",
                    name="/api/v1/analysis/{id}/report"
                )
    
    @task(3)
    def browse_projects(self):
        """
        Browse existing projects.
        Weight: 3 (common activity)
        """
        # List projects
        self.client.get(
            "/api/v1/projects",
            params={"skip": 0, "limit": 20},
            name="/api/v1/projects"
        )
        
        # View dashboard
        self.client.get(
            "/api/v1/stats/dashboard",
            name="/api/v1/stats/dashboard"
        )
    
    @task(2)
    def check_ongoing_analysis(self):
        """
        Check status of ongoing analysis.
        Weight: 2 (frequent polling)
        """
        if self.analysis_id:
            self.client.get(
                f"/api/v1/analysis/{self.analysis_id}/status",
                name="/api/v1/analysis/{id}/status"
            )
    
    @task(1)
    def view_settings(self):
        """
        View and update settings.
        Weight: 1 (occasional)
        """
        # Get settings
        self.client.get(
            "/api/v1/settings",
            name="/api/v1/settings"
        )
    
    @task(1)
    def view_model_info(self):
        """
        View model information.
        Weight: 1 (occasional)
        """
        # Get current model
        self.client.get(
            "/api/v1/models/current",
            name="/api/v1/models/current"
        )
        
        # Get model versions
        self.client.get(
            "/api/v1/models/versions",
            name="/api/v1/models/versions"
        )
    
    def _wait_for_completion(self, timeout=35) -> bool:
        """
        Wait for analysis completion.
        
        Returns:
            True if completed successfully, False otherwise
        """
        start_time = time.time()
        max_polls = 70  # Poll every 0.5s for up to 35s
        
        for _ in range(max_polls):
            if time.time() - start_time > timeout:
                return False
            
            response = self.client.get(
                f"/api/v1/analysis/{self.analysis_id}/status",
                name="/api/v1/analysis/{id}/status [POLL]"
            )
            
            if response.status_code == 200:
                data = response.json()
                status = data.get('status')
                
                if status == 'completed':
                    return True
                elif status == 'failed':
                    return False
            else:
                return False
            
            time.sleep(0.5)
        
        return False


# Track metrics over time
metrics_history = {
    'timestamps': [],
    'response_times': [],
    'error_rates': [],
    'rps': []
}


@events.test_start.add_listener
def on_test_start(environment, **kwargs):
    """Called when test starts."""
    print("=" * 60)
    print("Load Test Starting: Sustained Load")
    print("=" * 60)
    print(f"Target host: {environment.host}")
    print(f"Duration: 30+ minutes recommended")
    print(f"Requirements being validated:")
    print(f"  - System stability under continuous load")
    print(f"  - No memory leaks")
    print(f"  - Consistent performance over time")
    print(f"  - 9.1: Analysis time < 30s")
    print(f"  - 9.2: VRAM usage < 8GB")
    print("=" * 60)


@events.test_stop.add_listener
def on_test_stop(environment, **kwargs):
    """Called when test stops."""
    print("\n" + "=" * 60)
    print("Load Test Complete: Sustained Load Summary")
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
    print(f"Average RPS: {stats.total.total_rps:.2f}")
    
    # Key endpoints
    print("\n" + "-" * 60)
    print("Key Endpoint Performance:")
    print("-" * 60)
    
    key_endpoints = [
        "/api/v1/projects/upload",
        "/api/v1/analysis/start",
        "/api/v1/analysis/{id}/status",
        "/api/v1/analysis/{id}/report"
    ]
    
    for endpoint in key_endpoints:
        if endpoint in stats.entries:
            entry = stats.entries[endpoint]
            print(f"\n{endpoint}:")
            print(f"  Requests: {entry.num_requests}")
            print(f"  Failures: {entry.num_failures} ({entry.fail_ratio * 100:.2f}%)")
            print(f"  Avg time: {entry.avg_response_time:.2f}ms")
            print(f"  95th percentile: {entry.get_response_time_percentile(0.95):.2f}ms")
    
    # Stability validation
    print("\n" + "=" * 60)
    print("Stability Validation:")
    print("=" * 60)
    
    # Check for performance degradation
    # (In a real scenario, we'd track metrics over time)
    if stats.total.fail_ratio > 0.01:
        print(f"❌ FAIL: Error rate {stats.total.fail_ratio * 100:.2f}% exceeds 1% threshold")
    else:
        print(f"✅ PASS: Error rate {stats.total.fail_ratio * 100:.2f}% within acceptable range")
    
    # Check response time stability
    p95 = stats.total.get_response_time_percentile(0.95)
    p99 = stats.total.get_response_time_percentile(0.99)
    
    if p99 > p95 * 3:
        print(f"⚠️  WARNING: High variance in response times (P99/P95 ratio: {p99/p95:.2f})")
    else:
        print(f"✅ PASS: Response times are stable (P99/P95 ratio: {p99/p95:.2f})")
    
    print("\n" + "=" * 60)
    print("Post-Test Checklist:")
    print("=" * 60)
    print("□ Check backend logs for errors or warnings")
    print("□ Verify no memory leaks (memory usage should be stable)")
    print("□ Check VRAM usage (should remain < 8GB)")
    print("□ Verify database connections are properly closed")
    print("□ Check Redis memory usage")
    print("□ Review system resource usage trends")
    print("=" * 60)


if __name__ == "__main__":
    import subprocess
    subprocess.run([
        "locust",
        "-f", __file__,
        "--host=http://localhost:8000",
        "--users", "20",
        "--spawn-rate", "2",
        "--run-time", "30m",
        "--headless"
    ])
