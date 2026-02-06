"""
Performance Benchmarking Script for AI Code Analyzer

This script measures:
1. Analysis speed for different project sizes (Requirement 9.1)
2. Accuracy metrics (precision, recall, F1-score) (Requirements 3.1-3.8)
3. False Positive Rate (FPR)
4. Detection rates for different error types

Usage:
    python scripts/performance_benchmark.py --dataset path/to/test_dataset
    python scripts/performance_benchmark.py --quick  # Quick benchmark with small dataset
    python scripts/performance_benchmark.py --full   # Full benchmark with all datasets
"""

import argparse
import json
import time
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Any, Tuple
import statistics
import sys

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))


class PerformanceBenchmark:
    """
    Performance benchmarking for AI Code Analyzer.
    
    Validates:
    - Requirement 9.1: Analysis < 30s for <100MB projects
    - Requirement 3.1: >95% accuracy for syntax/semantic errors
    - Requirement 3.2: <20% FPR for anti-patterns/code smells
    - Requirement 3.3: >90% accuracy for security vulnerabilities
    - Requirement 3.4: <30% FPR for performance issues
    - Requirement 3.8: <25% overall FPR
    """
    
    def __init__(self, output_dir: str = "benchmark_results"):
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(exist_ok=True)
        self.results = {
            'timestamp': datetime.now().isoformat(),
            'speed_benchmarks': [],
            'accuracy_benchmarks': [],
            'fpr_benchmarks': [],
            'detection_rate_benchmarks': [],
            'summary': {}
        }
    
    def benchmark_analysis_speed(
        self,
        project_path: str,
        project_size_mb: float,
        expected_max_time: float = 30.0
    ) -> Dict[str, Any]:
        """
        Benchmark analysis speed for a project.
        
        Validates Requirement 9.1: Analysis < 30s for <100MB projects
        
        Args:
            project_path: Path to test project
            project_size_mb: Size of project in MB
            expected_max_time: Maximum expected time in seconds
            
        Returns:
            Dictionary with timing results
        """
        print(f"\n{'='*60}")
        print(f"Speed Benchmark: {Path(project_path).name}")
        print(f"Project Size: {project_size_mb:.2f} MB")
        print(f"{'='*60}")
        
        # Warm-up run (not counted)
        print("Performing warm-up run...")
        try:
            self._run_analysis(project_path)
        except Exception as e:
            print(f"Warm-up failed: {e}")
        
        # Actual benchmark runs
        num_runs = 3
        times = []
        
        for i in range(num_runs):
            print(f"\nRun {i+1}/{num_runs}...")
            start_time = time.time()
            
            try:
                self._run_analysis(project_path)
                elapsed = time.time() - start_time
                times.append(elapsed)
                print(f"  Time: {elapsed:.2f}s")
            except Exception as e:
                print(f"  Error: {e}")
                times.append(float('inf'))
        
        # Calculate statistics
        valid_times = [t for t in times if t != float('inf')]
        
        if not valid_times:
            result = {
                'project': Path(project_path).name,
                'size_mb': project_size_mb,
                'status': 'FAILED',
                'error': 'All runs failed'
            }
        else:
            avg_time = statistics.mean(valid_times)
            min_time = min(valid_times)
            max_time = max(valid_times)
            
            # Check compliance with Requirement 9.1
            compliant = avg_time < expected_max_time if project_size_mb < 100 else True
            
            result = {
                'project': Path(project_path).name,
                'size_mb': project_size_mb,
                'num_runs': len(valid_times),
                'avg_time_seconds': round(avg_time, 2),
                'min_time_seconds': round(min_time, 2),
                'max_time_seconds': round(max_time, 2),
                'std_dev_seconds': round(statistics.stdev(valid_times), 2) if len(valid_times) > 1 else 0,
                'expected_max_time': expected_max_time,
                'compliant': compliant,
                'status': 'PASS' if compliant else 'FAIL'
            }
            
            print(f"\n{'='*60}")
            print(f"Results:")
            print(f"  Average Time: {avg_time:.2f}s")
            print(f"  Min Time: {min_time:.2f}s")
            print(f"  Max Time: {max_time:.2f}s")
            print(f"  Requirement 9.1: {'✓ PASS' if compliant else '✗ FAIL'}")
            print(f"{'='*60}")
        
        self.results['speed_benchmarks'].append(result)
        return result
    
    def benchmark_accuracy(
        self,
        test_dataset: List[Dict[str, Any]],
        error_type: str,
        expected_accuracy: float
    ) -> Dict[str, Any]:
        """
        Benchmark detection accuracy for specific error type.
        
        Validates Requirements 3.1, 3.3
        
        Args:
            test_dataset: List of test cases with ground truth
            error_type: Type of error being tested
            expected_accuracy: Expected minimum accuracy (0-1)
            
        Returns:
            Dictionary with accuracy metrics
        """
        print(f"\n{'='*60}")
        print(f"Accuracy Benchmark: {error_type}")
        print(f"Test Cases: {len(test_dataset)}")
        print(f"{'='*60}")
        
        true_positives = 0
        false_positives = 0
        true_negatives = 0
        false_negatives = 0
        
        for i, test_case in enumerate(test_dataset):
            if (i + 1) % 10 == 0:
                print(f"Processing {i+1}/{len(test_dataset)}...")
            
            code = test_case['code']
            ground_truth = test_case['has_error']
            
            # Run detection
            detected = self._detect_error(code, error_type)
            
            # Update confusion matrix
            if ground_truth and detected:
                true_positives += 1
            elif not ground_truth and detected:
                false_positives += 1
            elif not ground_truth and not detected:
                true_negatives += 1
            elif ground_truth and not detected:
                false_negatives += 1
        
        # Calculate metrics
        precision = true_positives / (true_positives + false_positives) if (true_positives + false_positives) > 0 else 0
        recall = true_positives / (true_positives + false_negatives) if (true_positives + false_negatives) > 0 else 0
        f1_score = 2 * (precision * recall) / (precision + recall) if (precision + recall) > 0 else 0
        accuracy = (true_positives + true_negatives) / len(test_dataset)
        
        # Check compliance
        compliant = accuracy >= expected_accuracy
        
        result = {
            'error_type': error_type,
            'test_cases': len(test_dataset),
            'true_positives': true_positives,
            'false_positives': false_positives,
            'true_negatives': true_negatives,
            'false_negatives': false_negatives,
            'precision': round(precision, 4),
            'recall': round(recall, 4),
            'f1_score': round(f1_score, 4),
            'accuracy': round(accuracy, 4),
            'expected_accuracy': expected_accuracy,
            'compliant': compliant,
            'status': 'PASS' if compliant else 'FAIL'
        }
        
        print(f"\n{'='*60}")
        print(f"Results:")
        print(f"  Accuracy:  {accuracy:.2%}")
        print(f"  Precision: {precision:.2%}")
        print(f"  Recall:    {recall:.2%}")
        print(f"  F1 Score:  {f1_score:.4f}")
        print(f"  Expected:  {expected_accuracy:.2%}")
        print(f"  Status:    {'✓ PASS' if compliant else '✗ FAIL'}")
        print(f"{'='*60}")
        
        self.results['accuracy_benchmarks'].append(result)
        return result
    
    def benchmark_false_positive_rate(
        self,
        clean_dataset: List[Dict[str, Any]],
        error_type: str,
        expected_max_fpr: float
    ) -> Dict[str, Any]:
        """
        Benchmark False Positive Rate for specific error type.
        
        Validates Requirements 3.2, 3.4, 3.8
        
        Args:
            clean_dataset: List of clean code samples (no errors)
            error_type: Type of error being tested
            expected_max_fpr: Maximum acceptable FPR (0-1)
            
        Returns:
            Dictionary with FPR metrics
        """
        print(f"\n{'='*60}")
        print(f"FPR Benchmark: {error_type}")
        print(f"Clean Samples: {len(clean_dataset)}")
        print(f"{'='*60}")
        
        false_positives = 0
        
        for i, test_case in enumerate(clean_dataset):
            if (i + 1) % 10 == 0:
                print(f"Processing {i+1}/{len(clean_dataset)}...")
            
            code = test_case['code']
            
            # Run detection on clean code
            detected = self._detect_error(code, error_type)
            
            if detected:
                false_positives += 1
        
        # Calculate FPR
        fpr = false_positives / len(clean_dataset) if len(clean_dataset) > 0 else 0
        
        # Check compliance
        compliant = fpr <= expected_max_fpr
        
        result = {
            'error_type': error_type,
            'clean_samples': len(clean_dataset),
            'false_positives': false_positives,
            'fpr': round(fpr, 4),
            'fpr_percent': round(fpr * 100, 2),
            'expected_max_fpr': expected_max_fpr,
            'expected_max_fpr_percent': round(expected_max_fpr * 100, 2),
            'compliant': compliant,
            'status': 'PASS' if compliant else 'FAIL'
        }
        
        print(f"\n{'='*60}")
        print(f"Results:")
        print(f"  False Positives: {false_positives}/{len(clean_dataset)}")
        print(f"  FPR: {fpr:.2%}")
        print(f"  Expected Max: {expected_max_fpr:.2%}")
        print(f"  Status: {'✓ PASS' if compliant else '✗ FAIL'}")
        print(f"{'='*60}")
        
        self.results['fpr_benchmarks'].append(result)
        return result
    
    def benchmark_detection_rates(
        self,
        test_datasets: Dict[str, List[Dict[str, Any]]]
    ) -> Dict[str, Any]:
        """
        Benchmark detection rates across all error types.
        
        Args:
            test_datasets: Dictionary mapping error types to test datasets
            
        Returns:
            Dictionary with detection rate metrics
        """
        print(f"\n{'='*60}")
        print(f"Detection Rate Benchmark")
        print(f"Error Types: {len(test_datasets)}")
        print(f"{'='*60}")
        
        detection_rates = {}
        
        for error_type, dataset in test_datasets.items():
            print(f"\nTesting {error_type}...")
            
            detected_count = 0
            total_count = len(dataset)
            
            for test_case in dataset:
                if test_case.get('has_error', False):
                    code = test_case['code']
                    if self._detect_error(code, error_type):
                        detected_count += 1
            
            detection_rate = detected_count / total_count if total_count > 0 else 0
            
            detection_rates[error_type] = {
                'detected': detected_count,
                'total': total_count,
                'rate': round(detection_rate, 4),
                'rate_percent': round(detection_rate * 100, 2)
            }
            
            print(f"  Detection Rate: {detection_rate:.2%} ({detected_count}/{total_count})")
        
        result = {
            'error_types': detection_rates,
            'overall_detection_rate': round(
                statistics.mean([r['rate'] for r in detection_rates.values()]),
                4
            )
        }
        
        print(f"\n{'='*60}")
        print(f"Overall Detection Rate: {result['overall_detection_rate']:.2%}")
        print(f"{'='*60}")
        
        self.results['detection_rate_benchmarks'].append(result)
        return result
    
    def generate_summary(self) -> Dict[str, Any]:
        """
        Generate summary of all benchmarks.
        
        Returns:
            Dictionary with summary statistics
        """
        print(f"\n{'='*60}")
        print(f"BENCHMARK SUMMARY")
        print(f"{'='*60}")
        
        summary = {
            'timestamp': self.results['timestamp'],
            'total_benchmarks': (
                len(self.results['speed_benchmarks']) +
                len(self.results['accuracy_benchmarks']) +
                len(self.results['fpr_benchmarks'])
            ),
            'speed_compliance': {},
            'accuracy_compliance': {},
            'fpr_compliance': {},
            'overall_status': 'PASS'
        }
        
        # Speed compliance
        if self.results['speed_benchmarks']:
            speed_pass = sum(1 for b in self.results['speed_benchmarks'] if b.get('status') == 'PASS')
            speed_total = len(self.results['speed_benchmarks'])
            summary['speed_compliance'] = {
                'passed': speed_pass,
                'total': speed_total,
                'pass_rate': round(speed_pass / speed_total, 4) if speed_total > 0 else 0
            }
            print(f"\nSpeed Benchmarks: {speed_pass}/{speed_total} passed")
        
        # Accuracy compliance
        if self.results['accuracy_benchmarks']:
            acc_pass = sum(1 for b in self.results['accuracy_benchmarks'] if b.get('status') == 'PASS')
            acc_total = len(self.results['accuracy_benchmarks'])
            summary['accuracy_compliance'] = {
                'passed': acc_pass,
                'total': acc_total,
                'pass_rate': round(acc_pass / acc_total, 4) if acc_total > 0 else 0,
                'avg_accuracy': round(
                    statistics.mean([b['accuracy'] for b in self.results['accuracy_benchmarks']]),
                    4
                )
            }
            print(f"Accuracy Benchmarks: {acc_pass}/{acc_total} passed")
            print(f"  Average Accuracy: {summary['accuracy_compliance']['avg_accuracy']:.2%}")
        
        # FPR compliance
        if self.results['fpr_benchmarks']:
            fpr_pass = sum(1 for b in self.results['fpr_benchmarks'] if b.get('status') == 'PASS')
            fpr_total = len(self.results['fpr_benchmarks'])
            summary['fpr_compliance'] = {
                'passed': fpr_pass,
                'total': fpr_total,
                'pass_rate': round(fpr_pass / fpr_total, 4) if fpr_total > 0 else 0,
                'avg_fpr': round(
                    statistics.mean([b['fpr'] for b in self.results['fpr_benchmarks']]),
                    4
                )
            }
            print(f"FPR Benchmarks: {fpr_pass}/{fpr_total} passed")
            print(f"  Average FPR: {summary['fpr_compliance']['avg_fpr']:.2%}")
        
        # Overall status
        all_passed = (
            summary['speed_compliance'].get('pass_rate', 1) == 1 and
            summary['accuracy_compliance'].get('pass_rate', 1) == 1 and
            summary['fpr_compliance'].get('pass_rate', 1) == 1
        )
        summary['overall_status'] = 'PASS' if all_passed else 'FAIL'
        
        print(f"\n{'='*60}")
        print(f"OVERALL STATUS: {summary['overall_status']}")
        print(f"{'='*60}")
        
        self.results['summary'] = summary
        return summary
    
    def save_results(self, filename: str = None):
        """Save benchmark results to JSON file."""
        if filename is None:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"benchmark_results_{timestamp}.json"
        
        output_path = self.output_dir / filename
        
        with open(output_path, 'w') as f:
            json.dump(self.results, f, indent=2)
        
        print(f"\nResults saved to: {output_path}")
        return output_path
    
    def _run_analysis(self, project_path: str):
        """
        Run analysis on a project (mock implementation).
        
        In real implementation, this would call the actual analyzer.
        """
        # Mock implementation - simulate analysis
        time.sleep(0.1)  # Simulate processing time
        
        # In real implementation:
        # from src.core.project_loader import ProjectLoader
        # from src.detectors.hybrid_detector import HybridErrorDetector
        # 
        # loader = ProjectLoader()
        # project = loader.load_folder_project(project_path)
        # detector = HybridErrorDetector()
        # errors = detector.detect_all(project)
        # return errors
    
    def _detect_error(self, code: str, error_type: str) -> bool:
        """
        Detect error in code (mock implementation).
        
        In real implementation, this would call the actual detector.
        """
        # Mock implementation - simulate detection
        # In real implementation:
        # from src.detectors.hybrid_detector import HybridErrorDetector
        # 
        # detector = HybridErrorDetector()
        # errors = detector.detect(code, error_type)
        # return len(errors) > 0
        
        # For now, return False (no detection)
        return False


def create_test_datasets() -> Dict[str, Any]:
    """
    Create test datasets for benchmarking.
    
    Returns:
        Dictionary with test datasets
    """
    datasets = {
        'speed_projects': [
            {
                'path': 'test_data/small_project',
                'size_mb': 5.0,
                'expected_time': 30.0
            },
            {
                'path': 'test_data/medium_project',
                'size_mb': 50.0,
                'expected_time': 30.0
            },
            {
                'path': 'test_data/large_project',
                'size_mb': 95.0,
                'expected_time': 30.0
            }
        ],
        'accuracy_tests': {
            'syntax_errors': [
                {'code': 'def foo(\n    pass', 'has_error': True},
                {'code': 'def foo():\n    pass', 'has_error': False},
                # Add more test cases
            ],
            'semantic_errors': [
                {'code': 'x = undefined_var', 'has_error': True},
                {'code': 'x = 5', 'has_error': False},
                # Add more test cases
            ],
            'security_vulnerabilities': [
                {'code': 'password = "hardcoded123"', 'has_error': True},
                {'code': 'password = os.getenv("PASSWORD")', 'has_error': False},
                # Add more test cases
            ]
        },
        'fpr_tests': {
            'anti_patterns': [
                {'code': 'def clean_function():\n    return True'},
                {'code': 'class CleanClass:\n    pass'},
                # Add more clean code samples
            ],
            'performance_issues': [
                {'code': 'result = [x for x in range(10)]'},
                {'code': 'def efficient_algo(n):\n    return n * 2'},
                # Add more clean code samples
            ]
        }
    }
    
    return datasets


def run_quick_benchmark():
    """Run quick benchmark with minimal test data."""
    print("Running Quick Benchmark...")
    print("="*60)
    
    benchmark = PerformanceBenchmark()
    
    # Speed benchmark (mock)
    print("\n1. Speed Benchmarks")
    benchmark.benchmark_analysis_speed(
        project_path="test_data/small_project",
        project_size_mb=5.0,
        expected_max_time=30.0
    )
    
    # Accuracy benchmark (mock)
    print("\n2. Accuracy Benchmarks")
    test_dataset = [
        {'code': 'def foo():\n    pass', 'has_error': False},
        {'code': 'def bar(\n    pass', 'has_error': True},
    ]
    benchmark.benchmark_accuracy(
        test_dataset=test_dataset,
        error_type='syntax_errors',
        expected_accuracy=0.95
    )
    
    # FPR benchmark (mock)
    print("\n3. FPR Benchmarks")
    clean_dataset = [
        {'code': 'def clean():\n    return True'},
        {'code': 'x = 5'},
    ]
    benchmark.benchmark_false_positive_rate(
        clean_dataset=clean_dataset,
        error_type='anti_patterns',
        expected_max_fpr=0.20
    )
    
    # Generate summary
    benchmark.generate_summary()
    
    # Save results
    benchmark.save_results()
    
    return benchmark


def run_full_benchmark(dataset_path: str = None):
    """Run full benchmark with complete test datasets."""
    print("Running Full Benchmark...")
    print("="*60)
    
    benchmark = PerformanceBenchmark()
    
    # Load or create test datasets
    if dataset_path:
        print(f"Loading datasets from: {dataset_path}")
        # Load datasets from file
        # datasets = load_datasets(dataset_path)
    else:
        print("Using built-in test datasets")
        datasets = create_test_datasets()
    
    # 1. Speed Benchmarks (Requirement 9.1)
    print("\n" + "="*60)
    print("1. SPEED BENCHMARKS (Requirement 9.1)")
    print("="*60)
    
    for project in datasets['speed_projects']:
        benchmark.benchmark_analysis_speed(
            project_path=project['path'],
            project_size_mb=project['size_mb'],
            expected_max_time=project['expected_time']
        )
    
    # 2. Accuracy Benchmarks (Requirements 3.1, 3.3)
    print("\n" + "="*60)
    print("2. ACCURACY BENCHMARKS (Requirements 3.1, 3.3)")
    print("="*60)
    
    accuracy_requirements = {
        'syntax_errors': 0.95,      # Requirement 3.1
        'semantic_errors': 0.95,    # Requirement 3.1
        'security_vulnerabilities': 0.90  # Requirement 3.3
    }
    
    for error_type, expected_acc in accuracy_requirements.items():
        if error_type in datasets['accuracy_tests']:
            benchmark.benchmark_accuracy(
                test_dataset=datasets['accuracy_tests'][error_type],
                error_type=error_type,
                expected_accuracy=expected_acc
            )
    
    # 3. FPR Benchmarks (Requirements 3.2, 3.4, 3.8)
    print("\n" + "="*60)
    print("3. FALSE POSITIVE RATE BENCHMARKS (Requirements 3.2, 3.4, 3.8)")
    print("="*60)
    
    fpr_requirements = {
        'anti_patterns': 0.20,        # Requirement 3.2
        'performance_issues': 0.30    # Requirement 3.4
    }
    
    for error_type, expected_fpr in fpr_requirements.items():
        if error_type in datasets['fpr_tests']:
            benchmark.benchmark_false_positive_rate(
                clean_dataset=datasets['fpr_tests'][error_type],
                error_type=error_type,
                expected_max_fpr=expected_fpr
            )
    
    # 4. Detection Rate Benchmarks
    print("\n" + "="*60)
    print("4. DETECTION RATE BENCHMARKS")
    print("="*60)
    
    benchmark.benchmark_detection_rates(datasets['accuracy_tests'])
    
    # Generate summary
    benchmark.generate_summary()
    
    # Save results
    benchmark.save_results()
    
    return benchmark


def main():
    """Main entry point."""
    parser = argparse.ArgumentParser(
        description='Performance Benchmarking for AI Code Analyzer'
    )
    parser.add_argument(
        '--quick',
        action='store_true',
        help='Run quick benchmark with minimal test data'
    )
    parser.add_argument(
        '--full',
        action='store_true',
        help='Run full benchmark with complete test datasets'
    )
    parser.add_argument(
        '--dataset',
        type=str,
        help='Path to test dataset directory'
    )
    parser.add_argument(
        '--output',
        type=str,
        default='benchmark_results',
        help='Output directory for results'
    )
    
    args = parser.parse_args()
    
    if args.quick:
        run_quick_benchmark()
    elif args.full or args.dataset:
        run_full_benchmark(dataset_path=args.dataset)
    else:
        # Default: run quick benchmark
        print("No mode specified. Running quick benchmark...")
        print("Use --quick or --full for specific modes")
        print()
        run_quick_benchmark()


if __name__ == '__main__':
    main()
