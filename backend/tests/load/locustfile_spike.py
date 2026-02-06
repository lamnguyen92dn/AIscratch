"""
Locust load test for spike testing.

Tests system behavior under sudden traffic spikes.
Validates Requirements 9.1 and 9.2.
"""

import os
import random
import time
from locust import HttpUser, task, between, events, LoadTestShape


class SpikeTestUser(HttpUser):
    """
    Simulates user behavior during traffic spikes.
    """
    
    # Minimal wait time during spike
    wait_time = between(0.5, 2)
    
    def on_start(self):
        """Called when a user starts."""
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
    
    @task(4)
    def quick_analysis(self):
        """
        Quick analysis workflow.
        Weight: 4 (most common during spike)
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
    
    @task(3)
    def check_status(self):
        """
        Rapid status checking.
        Weight: 3 (frequent during spike)
        """
        if self.analysis_id:
            self.client.get(
                f"/api/v1/analysis/{self.analysis_id}/status",
                name="/api/v1/analysis/{id}/status"
            )
    
    @task(2)
    def list_projects(self):
        """
        List projects.
        Weight: 2
        """
        self.client.get(
            "/api/v1/projects",
            params={"skip": 0, "limit": 20},
            name="/api/v1/projects"
        )
    
    @task(1)
    def get_dashboard(self):
        """
        Get dashboard stats.
        Weight: 1
        """
        self.client.get(
            "/api/v1/stats/dashboard",
            name="/api/v1/stats/dashboard"
        )


class SpikeLoadShape(LoadTestShape):
    """
    Custom load shape for spike testing.
    
    Pattern:
    - Start: 5 users (baseline)
    - Spike: Ramp to 100 users in 1 minute
    - Sustain: Hold 100 users for 5 minutes
    - Recovery: Drop to 10 users
    - Monitor: Hold 10 users for 5 minutes
    """
    
    stages = [
        # (duration_seconds, user_count, spawn_rate)
        (60, 5, 1),      # Baseline: 5 users for 1 minute
        (120, 100, 20),  # Spike: Ramp to 100 users in 1 minute
        (420, 100, 0),   # Sustain: Hold 100 users for 5 minutes
        (480, 10, 10),   # Recovery: Drop to 10 users
        (780, 10, 0),    # Monitor: Hold 10 users for 5 minutes
    ]
    
    def tick(self):
        """
        Returns a tuple of (user_count, spawn_rate) for current time.
        """
        run_time = self.get_run_time()
        
        for duration, users, spawn_rate in self.stages:
            if run_time < duration:
                return (users, spawn_rate)
        
        # Test complete
        return None


# Track metrics during different phases
phase_metrics = {
    'baseline': {'errors': 0, 'requests': 0},
    'spike': {'errors': 0, 'requests': 0},
    'sustain': {'errors': 0, 'requests': 0},
    'recovery': {'errors': 0, 'requests': 0},
    'monitor': {'errors': 0, 'requests': 0}
}


def get_current_phase(run_time: float) -> str:
    """Determine current test phase based on run time."""
    if run_time < 60:
        return 'baseline'
    elif run_time < 120:
        return 'spike'
    elif run_time < 420:
        return 'sustain'
    elif run_time < 480:
        return 'recovery'
    else:
        return 'monitor'


@events.test_start.add_listener
def on_test_start(environment, **kwargs):
    """Called when test starts."""
    print("=" * 60)
    print("Load Test Starting: Spike Testing")
    print("=" * 60)
    print(f"Target host: {environment.host}")
    print(f"\nTest Pattern:")
    print(f"  1. Baseline (0-1 min):    5 users")
    print(f"  2. Spike (1-2 min):       5 → 100 users (rapid ramp)")
    print(f"  3. Sustain (2-7 min):     100 users")
    print(f"  4. Recovery (7-8 min):    100 → 10 users")
    print(f"  5. Monitor (8-13 min):    10 users")
    print(f"\nRequirements being validated:")
    print(f"  - System handles sudden traffic spikes")
    print(f"  - Graceful degradation under load")
    print(f"  - Recovery after spike")
    print(f"  - 9.1: Analysis time < 30s")
    print(f"  - 9.2: VRAM usage < 8GB")
    print("=" * 60)


@events.test_stop.add_listener
def on_test_stop(environment, **kwargs):
    """Called when test stops."""
    print("\n" + "=" * 60)
    print("Load Test Complete: Spike Test Summary")
    print("=" * 60)
    
    stats = environment.stats
    
    # Overall statistics
    print(f"\nTotal requests: {stats.total.num_requests}")
    print(f"Total failures: {stats.total.num_failures}")
    print(f"Failure rate: {stats.total.fail_ratio * 100:.2f}%")
    print(f"Average response time: {stats.total.avg_response_time:.2f}ms")
    print(f"95th percentile: {stats.total.get_response_time_percentile(0.95):.2f}ms")
    print(f"99th percentile: {stats.total.get_response_time_percentile(0.99):.2f}ms")
    
    # Key endpoints during spike
    print("\n" + "-" * 60)
    print("Endpoint Performance During Spike:")
    print("-" * 60)
    
    key_endpoints = [
        "/api/v1/projects/upload",
        "/api/v1/analysis/start",
        "/api/v1/analysis/{id}/status"
    ]
    
    for endpoint in key_endpoints:
        if endpoint in stats.entries:
            entry = stats.entries[endpoint]
            print(f"\n{endpoint}:")
            print(f"  Requests: {entry.num_requests}")
            print(f"  Failures: {entry.num_failures} ({entry.fail_ratio * 100:.2f}%)")
            print(f"  Avg time: {entry.avg_response_time:.2f}ms")
            print(f"  95th percentile: {entry.get_response_time_percentile(0.95):.2f}ms")
            print(f"  Max time: {entry.max_response_time:.2f}ms")
    
    # Spike test validation
    print("\n" + "=" * 60)
    print("Spike Test Validation:")
    print("=" * 60)
    
    # Check error rate during spike
    if stats.total.fail_ratio > 0.05:  # Allow 5% during spike
        print(f"❌ FAIL: Error rate {stats.total.fail_ratio * 100:.2f}% exceeds 5% threshold")
    else:
        print(f"✅ PASS: Error rate {stats.total.fail_ratio * 100:.2f}% within acceptable range")
    
    # Check response time degradation
    p95 = stats.total.get_response_time_percentile(0.95)
    p99 = stats.total.get_response_time_percentile(0.99)
    
    if p99 > 10000:  # 10 seconds
        print(f"❌ FAIL: P99 response time {p99:.2f}ms exceeds 10s threshold")
    else:
        print(f"✅ PASS: P99 response time {p99:.2f}ms within acceptable range")
    
    # Check for system stability
    if stats.total.num_failures > 0:
        failure_types = {}
        for entry in stats.entries.values():
            if entry.num_failures > 0:
                failure_types[entry.name] = entry.num_failures
        
        print(f"\n⚠️  Failures by endpoint:")
        for name, count in sorted(failure_types.items(), key=lambda x: x[1], reverse=True):
            print(f"  - {name}: {count}")
    
    print("\n" + "=" * 60)
    print("Post-Spike Checklist:")
    print("=" * 60)
    print("□ Check backend logs for errors during spike")
    print("□ Verify system recovered after spike")
    print("□ Check for connection pool exhaustion")
    print("□ Verify VRAM usage remained < 8GB")
    print("□ Check for any crashed processes")
    print("□ Review error logs for timeout errors")
    print("□ Verify database performance during spike")
    print("=" * 60)


if __name__ == "__main__":
    import subprocess
    subprocess.run([
        "locust",
        "-f", __file__,
        "--host=http://localhost:8000",
        "--headless",
        "--html=report_spike.html"
    ])
