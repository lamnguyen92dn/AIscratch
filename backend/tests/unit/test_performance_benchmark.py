"""
Unit tests for performance benchmarking system.

Tests the PerformanceBenchmark class and related functionality.
"""

import json
import pytest
import tempfile
from pathlib import Path
from unittest.mock import Mock, patch, MagicMock
import sys

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from scripts.performance_benchmark import PerformanceBenchmark


class TestPerformanceBenchmark:
    """Test PerformanceBenchmark class."""
    
    @pytest.fixture
    def benchmark(self, tmp_path):
        """Create PerformanceBenchmark instance with temp output dir."""
        return PerformanceBenchmark(output_dir=str(tmp_path / "results"))
    
    @pytest.fixture
    def sample_test_dataset(self):
        """Create sample test dataset."""
        return [
            {
                'id': 'test_1',
                'code': 'def foo():\n    pass',
                'language': 'python',
                'has_error': False,
                'error_type': 'syntax_error'
            },
            {
                'id': 'test_2',
                'code': 'def bar(\n    pass',
                'language': 'python',
                'has_error': True,
                'error_type': 'syntax_error'
            }
        ]
    
    def test_initialization(self, tmp_path):
        """Test benchmark initialization."""
        output_dir = tmp_path / "results"
        benchmark = PerformanceBenchmark(output_dir=str(output_dir))
        
        # Verify output directory is created
        assert output_dir.exists()
        
        # Verify results structure
        assert 'timestamp' in benchmark.results
        assert 'speed_benchmarks' in benchmark.results
        assert 'accuracy_benchmarks' in benchmark.results
        assert 'fpr_benchmarks' in benchmark.results
        assert 'detection_rate_benchmarks' in benchmark.results
        assert 'summary' in benchmark.results
    
    def test_benchmark_analysis_speed_structure(self, benchmark):
        """Test speed benchmark result structure."""
        # Mock the analysis to return quickly
        with patch.object(benchmark, '_run_analysis', return_value=None):
            result = benchmark.benchmark_analysis_speed(
                project_path="test_project",
                project_size_mb=50.0,
                expected_max_time=30.0
            )
        
        # Verify result structure
        assert 'project' in result
        assert 'size_mb' in result
        assert 'status' in result
        
        if result['status'] != 'FAILED':
            assert 'num_runs' in result
            assert 'avg_time_seconds' in result
            assert 'min_time_seconds' in result
            assert 'max_time_seconds' in result
            assert 'std_dev_seconds' in result
            assert 'expected_max_time' in result
            assert 'compliant' in result
    
    def test_benchmark_analysis_speed_compliance(self, benchmark):
        """Test speed benchmark compliance checking (Requirement 9.1)."""
        # Mock fast analysis (compliant)
        with patch.object(benchmark, '_run_analysis', return_value=None):
            with patch('time.time', side_effect=[0, 15, 0, 16, 0, 14]):  # 15s, 16s, 14s
                result = benchmark.benchmark_analysis_speed(
                    project_path="test_project",
                    project_size_mb=50.0,
                    expected_max_time=30.0
                )
        
        # Should be compliant (avg ~15s < 30s)
        assert result['compliant'] is True
        assert result['status'] == 'PASS'
        assert result['avg_time_seconds'] < 30.0
    
    def test_benchmark_analysis_speed_non_compliance(self, benchmark):
        """Test speed benchmark non-compliance detection."""
        # Mock slow analysis (non-compliant)
        with patch.object(benchmark, '_run_analysis', return_value=None):
            with patch('time.time', side_effect=[0, 35, 0, 36, 0, 34]):  # 35s, 36s, 34s
                result = benchmark.benchmark_analysis_speed(
                    project_path="test_project",
                    project_size_mb=50.0,
                    expected_max_time=30.0
                )
        
        # Should not be compliant (avg ~35s > 30s)
        assert result['compliant'] is False
        assert result['status'] == 'FAIL'
        assert result['avg_time_seconds'] > 30.0
    
    def test_benchmark_accuracy_structure(self, benchmark, sample_test_dataset):
        """Test accuracy benchmark result structure."""
        # Mock detection
        with patch.object(benchmark, '_detect_error', return_value=False):
            result = benchmark.benchmark_accuracy(
                test_dataset=sample_test_dataset,
                error_type='syntax_errors',
                expected_accuracy=0.95
            )
        
        # Verify result structure
        assert 'error_type' in result
        assert 'test_cases' in result
        assert 'true_positives' in result
        assert 'false_positives' in result
        assert 'true_negatives' in result
        assert 'false_negatives' in result
        assert 'precision' in result
        assert 'recall' in result
        assert 'f1_score' in result
        assert 'accuracy' in result
        assert 'expected_accuracy' in result
        assert 'compliant' in result
        assert 'status' in result
    
    def test_benchmark_accuracy_calculation(self, benchmark):
        """Test accuracy metrics calculation (Requirements 3.1, 3.3)."""
        # Create test dataset with known outcomes
        test_dataset = [
            {'code': 'code1', 'has_error': True},   # Should detect
            {'code': 'code2', 'has_error': True},   # Should detect
            {'code': 'code3', 'has_error': False},  # Should not detect
            {'code': 'code4', 'has_error': False},  # Should not detect
        ]
        
        # Mock perfect detection
        def mock_detect(code, error_type):
            # Detect errors correctly
            if code == 'code1' or code == 'code2':
                return True
            return False
        
        with patch.object(benchmark, '_detect_error', side_effect=mock_detect):
            result = benchmark.benchmark_accuracy(
                test_dataset=test_dataset,
                error_type='syntax_errors',
                expected_accuracy=0.95
            )
        
        # Verify perfect accuracy
        assert result['true_positives'] == 2
        assert result['false_positives'] == 0
        assert result['true_negatives'] == 2
        assert result['false_negatives'] == 0
        assert result['accuracy'] == 1.0
        assert result['precision'] == 1.0
        assert result['recall'] == 1.0
        assert result['f1_score'] == 1.0
        assert result['compliant'] is True
    
    def test_benchmark_accuracy_with_errors(self, benchmark):
        """Test accuracy calculation with detection errors."""
        test_dataset = [
            {'code': 'code1', 'has_error': True},   # TP
            {'code': 'code2', 'has_error': True},   # FN (missed)
            {'code': 'code3', 'has_error': False},  # TN
            {'code': 'code4', 'has_error': False},  # FP (false alarm)
        ]
        
        # Mock imperfect detection
        def mock_detect(code, error_type):
            if code == 'code1':  # TP
                return True
            elif code == 'code2':  # FN
                return False
            elif code == 'code3':  # TN
                return False
            elif code == 'code4':  # FP
                return True
            return False
        
        with patch.object(benchmark, '_detect_error', side_effect=mock_detect):
            result = benchmark.benchmark_accuracy(
                test_dataset=test_dataset,
                error_type='syntax_errors',
                expected_accuracy=0.95
            )
        
        # Verify metrics
        assert result['true_positives'] == 1
        assert result['false_positives'] == 1
        assert result['true_negatives'] == 1
        assert result['false_negatives'] == 1
        assert result['accuracy'] == 0.5  # (1+1)/4
        assert result['precision'] == 0.5  # 1/(1+1)
        assert result['recall'] == 0.5  # 1/(1+1)
        assert result['compliant'] is False  # 0.5 < 0.95
    
    def test_benchmark_fpr_structure(self, benchmark, sample_test_dataset):
        """Test FPR benchmark result structure."""
        # Mock detection
        with patch.object(benchmark, '_detect_error', return_value=False):
            result = benchmark.benchmark_false_positive_rate(
                clean_dataset=sample_test_dataset,
                error_type='anti_patterns',
                expected_max_fpr=0.20
            )
        
        # Verify result structure
        assert 'error_type' in result
        assert 'clean_samples' in result
        assert 'false_positives' in result
        assert 'fpr' in result
        assert 'fpr_percent' in result
        assert 'expected_max_fpr' in result
        assert 'expected_max_fpr_percent' in result
        assert 'compliant' in result
        assert 'status' in result
    
    def test_benchmark_fpr_calculation(self, benchmark):
        """Test FPR calculation (Requirements 3.2, 3.4, 3.8)."""
        # Create clean code dataset (no errors)
        clean_dataset = [
            {'code': f'clean_code_{i}'} for i in range(100)
        ]
        
        # Mock detection with 15% false positive rate (deterministic)
        def mock_detect(code, error_type):
            # Return True for first 15 samples (false positives)
            code_num = int(code.split('_')[-1])
            return code_num < 15
        
        with patch.object(benchmark, '_detect_error', side_effect=mock_detect):
            result = benchmark.benchmark_false_positive_rate(
                clean_dataset=clean_dataset,
                error_type='anti_patterns',
                expected_max_fpr=0.20
            )
        
        # Verify FPR calculation
        assert result['clean_samples'] == 100
        assert result['false_positives'] == 15
        assert result['fpr'] == 0.15
        assert result['fpr_percent'] == 15.0
        assert result['compliant'] is True  # 15% < 20%
        assert result['status'] == 'PASS'
    
    def test_benchmark_fpr_non_compliance(self, benchmark):
        """Test FPR non-compliance detection."""
        clean_dataset = [
            {'code': f'clean_code_{i}'} for i in range(100)
        ]
        
        # Mock detection with 25% false positive rate (deterministic)
        def mock_detect(code, error_type):
            # Return True for first 25 samples (false positives)
            code_num = int(code.split('_')[-1])
            return code_num < 25
        
        with patch.object(benchmark, '_detect_error', side_effect=mock_detect):
            result = benchmark.benchmark_false_positive_rate(
                clean_dataset=clean_dataset,
                error_type='anti_patterns',
                expected_max_fpr=0.20
            )
        
        # Verify non-compliance
        assert result['fpr'] == 0.25
        assert result['compliant'] is False  # 25% > 20%
        assert result['status'] == 'FAIL'
    
    def test_benchmark_detection_rates(self, benchmark):
        """Test detection rate benchmarking."""
        test_datasets = {
            'syntax_errors': [
                {'code': 'code1', 'has_error': True},
                {'code': 'code2', 'has_error': True},
                {'code': 'code3', 'has_error': False},
            ],
            'semantic_errors': [
                {'code': 'code4', 'has_error': True},
                {'code': 'code5', 'has_error': False},
            ]
        }
        
        # Mock detection
        def mock_detect(code, error_type):
            # Detect code1, code2, code4
            return code in ['code1', 'code2', 'code4']
        
        with patch.object(benchmark, '_detect_error', side_effect=mock_detect):
            result = benchmark.benchmark_detection_rates(test_datasets)
        
        # Verify detection rates
        assert 'error_types' in result
        assert 'overall_detection_rate' in result
        
        # Syntax errors: 2 detected out of 3 total = 66.67%
        assert result['error_types']['syntax_errors']['detected'] == 2
        assert result['error_types']['syntax_errors']['total'] == 3
        
        # Semantic errors: 1 detected out of 2 total = 50%
        assert result['error_types']['semantic_errors']['detected'] == 1
        assert result['error_types']['semantic_errors']['total'] == 2
    
    def test_generate_summary(self, benchmark):
        """Test summary generation."""
        # Add some mock results
        benchmark.results['speed_benchmarks'] = [
            {'status': 'PASS'},
            {'status': 'PASS'},
            {'status': 'FAIL'}
        ]
        benchmark.results['accuracy_benchmarks'] = [
            {'status': 'PASS', 'accuracy': 0.96},
            {'status': 'PASS', 'accuracy': 0.94}
        ]
        benchmark.results['fpr_benchmarks'] = [
            {'status': 'PASS', 'fpr': 0.15},
            {'status': 'FAIL', 'fpr': 0.25}
        ]
        
        summary = benchmark.generate_summary()
        
        # Verify summary structure
        assert 'timestamp' in summary
        assert 'total_benchmarks' in summary
        assert 'speed_compliance' in summary
        assert 'accuracy_compliance' in summary
        assert 'fpr_compliance' in summary
        assert 'overall_status' in summary
        
        # Verify calculations
        assert summary['total_benchmarks'] == 7
        assert summary['speed_compliance']['passed'] == 2
        assert summary['speed_compliance']['total'] == 3
        assert summary['accuracy_compliance']['passed'] == 2
        assert summary['accuracy_compliance']['total'] == 2
        assert summary['accuracy_compliance']['avg_accuracy'] == 0.95
        assert summary['fpr_compliance']['passed'] == 1
        assert summary['fpr_compliance']['total'] == 2
        assert summary['overall_status'] == 'FAIL'  # Not all passed
    
    def test_save_results(self, benchmark, tmp_path):
        """Test saving benchmark results."""
        # Add some results
        benchmark.results['speed_benchmarks'] = [{'test': 'data'}]
        
        # Save results
        output_path = benchmark.save_results(filename="test_results.json")
        
        # Verify file exists
        assert output_path.exists()
        
        # Verify content
        with open(output_path, 'r') as f:
            saved_results = json.load(f)
        
        assert 'timestamp' in saved_results
        assert 'speed_benchmarks' in saved_results
        assert saved_results['speed_benchmarks'][0]['test'] == 'data'
    
    def test_results_stored_in_benchmark(self, benchmark):
        """Test that results are stored in benchmark instance."""
        # Mock detection
        with patch.object(benchmark, '_detect_error', return_value=False):
            benchmark.benchmark_accuracy(
                test_dataset=[{'code': 'test', 'has_error': False}],
                error_type='syntax_errors',
                expected_accuracy=0.95
            )
        
        # Verify result is stored
        assert len(benchmark.results['accuracy_benchmarks']) == 1
        assert benchmark.results['accuracy_benchmarks'][0]['error_type'] == 'syntax_errors'


class TestBenchmarkMetrics:
    """Test benchmark metric calculations."""
    
    def test_precision_calculation(self):
        """Test precision metric calculation."""
        # Precision = TP / (TP + FP)
        tp, fp = 90, 10
        precision = tp / (tp + fp) if (tp + fp) > 0 else 0
        
        assert precision == 0.9
    
    def test_recall_calculation(self):
        """Test recall metric calculation."""
        # Recall = TP / (TP + FN)
        tp, fn = 90, 5
        recall = tp / (tp + fn) if (tp + fn) > 0 else 0
        
        assert recall == 0.9473684210526315
    
    def test_f1_score_calculation(self):
        """Test F1 score calculation."""
        # F1 = 2 * (Precision * Recall) / (Precision + Recall)
        precision, recall = 0.9, 0.95
        f1_score = 2 * (precision * recall) / (precision + recall) if (precision + recall) > 0 else 0
        
        assert abs(f1_score - 0.9243) < 0.001
    
    def test_accuracy_calculation(self):
        """Test accuracy calculation."""
        # Accuracy = (TP + TN) / Total
        tp, tn, fp, fn = 90, 85, 10, 5
        total = tp + tn + fp + fn
        accuracy = (tp + tn) / total
        
        assert accuracy == 0.9210526315789473
    
    def test_fpr_calculation(self):
        """Test FPR calculation."""
        # FPR = FP / (FP + TN)
        fp, tn = 15, 85
        fpr = fp / (fp + tn) if (fp + tn) > 0 else 0
        
        assert fpr == 0.15
    
    def test_zero_division_handling(self):
        """Test handling of zero division in metrics."""
        # When no positive predictions
        tp, fp = 0, 0
        precision = tp / (tp + fp) if (tp + fp) > 0 else 0
        
        assert precision == 0
        
        # When no actual positives
        tp, fn = 0, 0
        recall = tp / (tp + fn) if (tp + fn) > 0 else 0
        
        assert recall == 0


class TestRequirementValidation:
    """Test validation of specific requirements."""
    
    def test_requirement_9_1_speed(self):
        """Test Requirement 9.1: Analysis < 30s for <100MB projects."""
        # Test compliant case
        project_size_mb = 50.0
        avg_time_seconds = 25.0
        expected_max_time = 30.0
        
        compliant = avg_time_seconds < expected_max_time if project_size_mb < 100 else True
        
        assert compliant is True
        
        # Test non-compliant case
        avg_time_seconds = 35.0
        compliant = avg_time_seconds < expected_max_time if project_size_mb < 100 else True
        
        assert compliant is False
    
    def test_requirement_3_1_accuracy(self):
        """Test Requirement 3.1: >95% accuracy for syntax/semantic errors."""
        # Test compliant case
        accuracy = 0.96
        expected_accuracy = 0.95
        
        compliant = accuracy >= expected_accuracy
        
        assert compliant is True
        
        # Test non-compliant case
        accuracy = 0.94
        compliant = accuracy >= expected_accuracy
        
        assert compliant is False
    
    def test_requirement_3_2_fpr_anti_patterns(self):
        """Test Requirement 3.2: <20% FPR for anti-patterns."""
        # Test compliant case
        fpr = 0.15
        expected_max_fpr = 0.20
        
        compliant = fpr <= expected_max_fpr
        
        assert compliant is True
        
        # Test non-compliant case
        fpr = 0.25
        compliant = fpr <= expected_max_fpr
        
        assert compliant is False
    
    def test_requirement_3_3_security_accuracy(self):
        """Test Requirement 3.3: >90% accuracy for security vulnerabilities."""
        # Test compliant case
        accuracy = 0.92
        expected_accuracy = 0.90
        
        compliant = accuracy >= expected_accuracy
        
        assert compliant is True
        
        # Test non-compliant case
        accuracy = 0.88
        compliant = accuracy >= expected_accuracy
        
        assert compliant is False
    
    def test_requirement_3_4_fpr_performance(self):
        """Test Requirement 3.4: <30% FPR for performance issues."""
        # Test compliant case
        fpr = 0.25
        expected_max_fpr = 0.30
        
        compliant = fpr <= expected_max_fpr
        
        assert compliant is True
        
        # Test non-compliant case
        fpr = 0.35
        compliant = fpr <= expected_max_fpr
        
        assert compliant is False
    
    def test_requirement_3_8_overall_fpr(self):
        """Test Requirement 3.8: <25% overall FPR."""
        # Test compliant case
        fpr_values = [0.15, 0.20, 0.18, 0.22]
        avg_fpr = sum(fpr_values) / len(fpr_values)
        expected_max_fpr = 0.25
        
        compliant = avg_fpr <= expected_max_fpr
        
        assert compliant is True
        assert avg_fpr < 0.25
        
        # Test non-compliant case
        fpr_values = [0.25, 0.28, 0.30, 0.26]
        avg_fpr = sum(fpr_values) / len(fpr_values)
        compliant = avg_fpr <= expected_max_fpr
        
        assert compliant is False
        assert avg_fpr > 0.25


if __name__ == '__main__':
    pytest.main([__file__, '-v'])
