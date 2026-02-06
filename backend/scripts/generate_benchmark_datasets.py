"""
Generate Test Datasets for Performance Benchmarking

This script creates test datasets with known errors for benchmarking:
1. Syntax errors
2. Semantic errors
3. Security vulnerabilities
4. Performance issues
5. Anti-patterns and code smells
6. Clean code samples (for FPR testing)

Usage:
    python scripts/generate_benchmark_datasets.py --output test_datasets
    python scripts/generate_benchmark_datasets.py --size large
"""

import argparse
import json
import random
from pathlib import Path
from typing import Dict, List, Any
from datetime import datetime


class BenchmarkDatasetGenerator:
    """Generate test datasets for performance benchmarking."""
    
    def __init__(self, output_dir: str = "test_datasets"):
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(exist_ok=True, parents=True)
        
        # Create subdirectories
        (self.output_dir / "projects").mkdir(exist_ok=True)
        (self.output_dir / "accuracy_tests").mkdir(exist_ok=True)
        (self.output_dir / "fpr_tests").mkdir(exist_ok=True)
    
    def generate_syntax_error_dataset(self, size: int = 100) -> List[Dict[str, Any]]:
        """
        Generate dataset for syntax error detection.
        
        Target: >95% accuracy (Requirement 3.1)
        """
        print(f"Generating {size} syntax error test cases...")
        
        dataset = []
        
        # Positive cases (with syntax errors)
        syntax_errors = [
            # Python syntax errors
            "def foo(\n    pass",  # Missing closing parenthesis
            "if x == 5\n    print('hi')",  # Missing colon
            "for i in range(10\n    print(i)",  # Missing closing parenthesis
            "def bar():\nreturn 5",  # Incorrect indentation
            "x = [1, 2, 3\nprint(x)",  # Missing closing bracket
            "def baz()\n    pass",  # Missing colon
            "class Foo\n    pass",  # Missing colon
            "import sys\nfrom os import",  # Incomplete import
            "x = {'a': 1, 'b': 2\nprint(x)",  # Missing closing brace
            "lambda x: x +",  # Incomplete lambda
        ]
        
        for i, code in enumerate(syntax_errors * (size // (2 * len(syntax_errors)) + 1)):
            if len(dataset) >= size // 2:
                break
            dataset.append({
                'id': f'syntax_error_{i+1}',
                'code': code,
                'language': 'python',
                'has_error': True,
                'error_type': 'syntax_error',
                'description': 'Code with syntax error'
            })
        
        # Negative cases (valid syntax)
        valid_code = [
            "def foo():\n    pass",
            "if x == 5:\n    print('hi')",
            "for i in range(10):\n    print(i)",
            "def bar():\n    return 5",
            "x = [1, 2, 3]\nprint(x)",
            "def baz():\n    pass",
            "class Foo:\n    pass",
            "import sys\nfrom os import path",
            "x = {'a': 1, 'b': 2}\nprint(x)",
            "lambda x: x + 1",
        ]
        
        for i, code in enumerate(valid_code * (size // (2 * len(valid_code)) + 1)):
            if len(dataset) >= size:
                break
            dataset.append({
                'id': f'syntax_valid_{i+1}',
                'code': code,
                'language': 'python',
                'has_error': False,
                'error_type': 'syntax_error',
                'description': 'Valid code without syntax error'
            })
        
        return dataset[:size]
    
    def generate_semantic_error_dataset(self, size: int = 100) -> List[Dict[str, Any]]:
        """
        Generate dataset for semantic error detection.
        
        Target: >95% accuracy (Requirement 3.1)
        """
        print(f"Generating {size} semantic error test cases...")
        
        dataset = []
        
        # Positive cases (with semantic errors)
        semantic_errors = [
            "x = undefined_variable",
            "result = foo()\n# foo is not defined",
            "def bar():\n    return unknown_var",
            "class MyClass:\n    def method(self):\n        return self.undefined_attr",
            "import nonexistent_module",
            "from math import nonexistent_function",
            "x = 5\ndel x\nprint(x)",
            "def func():\n    local_var = 10\nprint(local_var)",
            "x = [1, 2, 3]\nprint(x[10])",  # Index out of range
            "d = {'a': 1}\nprint(d['b'])",  # Key error
        ]
        
        for i, code in enumerate(semantic_errors * (size // (2 * len(semantic_errors)) + 1)):
            if len(dataset) >= size // 2:
                break
            dataset.append({
                'id': f'semantic_error_{i+1}',
                'code': code,
                'language': 'python',
                'has_error': True,
                'error_type': 'semantic_error',
                'description': 'Code with semantic error'
            })
        
        # Negative cases (semantically valid)
        valid_code = [
            "x = 5",
            "def foo():\n    return 42\nresult = foo()",
            "def bar():\n    x = 10\n    return x",
            "class MyClass:\n    def __init__(self):\n        self.attr = 5\n    def method(self):\n        return self.attr",
            "import math",
            "from math import sqrt",
            "x = 5\nprint(x)",
            "def func():\n    local_var = 10\n    print(local_var)",
            "x = [1, 2, 3]\nprint(x[0])",
            "d = {'a': 1}\nprint(d['a'])",
        ]
        
        for i, code in enumerate(valid_code * (size // (2 * len(valid_code)) + 1)):
            if len(dataset) >= size:
                break
            dataset.append({
                'id': f'semantic_valid_{i+1}',
                'code': code,
                'language': 'python',
                'has_error': False,
                'error_type': 'semantic_error',
                'description': 'Semantically valid code'
            })
        
        return dataset[:size]
    
    def generate_security_vulnerability_dataset(self, size: int = 100) -> List[Dict[str, Any]]:
        """
        Generate dataset for security vulnerability detection.
        
        Target: >90% accuracy (Requirement 3.3)
        """
        print(f"Generating {size} security vulnerability test cases...")
        
        dataset = []
        
        # Positive cases (with security vulnerabilities)
        vulnerabilities = [
            'password = "hardcoded123"',
            'api_key = "sk-1234567890abcdef"',
            'SECRET_KEY = "my-secret-key"',
            'query = "SELECT * FROM users WHERE id = " + user_input',  # SQL injection
            'os.system("rm -rf " + user_input)',  # Command injection
            'eval(user_input)',  # Code injection
            'exec(user_input)',  # Code injection
            'pickle.loads(untrusted_data)',  # Deserialization
            'yaml.load(untrusted_data)',  # Unsafe YAML load
            'html = "<div>" + user_input + "</div>"',  # XSS
        ]
        
        for i, code in enumerate(vulnerabilities * (size // (2 * len(vulnerabilities)) + 1)):
            if len(dataset) >= size // 2:
                break
            dataset.append({
                'id': f'security_vuln_{i+1}',
                'code': code,
                'language': 'python',
                'has_error': True,
                'error_type': 'security_vulnerability',
                'description': 'Code with security vulnerability'
            })
        
        # Negative cases (secure code)
        secure_code = [
            'password = os.getenv("PASSWORD")',
            'api_key = os.getenv("API_KEY")',
            'SECRET_KEY = config.get("SECRET_KEY")',
            'query = "SELECT * FROM users WHERE id = ?"\ncursor.execute(query, (user_input,))',
            'subprocess.run(["rm", "-rf", sanitized_path], check=True)',
            'result = safe_eval(user_input, allowed_names)',
            'result = ast.literal_eval(user_input)',
            'data = pickle.loads(signed_data) if verify_signature(signed_data) else None',
            'data = yaml.safe_load(trusted_data)',
            'html = escape(user_input)',
        ]
        
        for i, code in enumerate(secure_code * (size // (2 * len(secure_code)) + 1)):
            if len(dataset) >= size:
                break
            dataset.append({
                'id': f'security_secure_{i+1}',
                'code': code,
                'language': 'python',
                'has_error': False,
                'error_type': 'security_vulnerability',
                'description': 'Secure code'
            })
        
        return dataset[:size]
    
    def generate_performance_issue_dataset(self, size: int = 100) -> List[Dict[str, Any]]:
        """
        Generate dataset for performance issue detection.
        
        Target: <30% FPR (Requirement 3.4)
        """
        print(f"Generating {size} performance issue test cases...")
        
        dataset = []
        
        # Positive cases (with performance issues)
        performance_issues = [
            "for i in range(n):\n    for j in range(n):\n        for k in range(n):\n            result += i * j * k",  # O(n³)
            "result = []\nfor i in range(n):\n    result.append(i)\n    result = sorted(result)",  # Repeated sorting
            "for i in range(len(items)):\n    if items[i] in large_list:\n        process(items[i])",  # O(n²) lookup
            "while True:\n    data.append(generate_data())\n    # No break condition",  # Infinite loop
            "def fibonacci(n):\n    if n <= 1:\n        return n\n    return fibonacci(n-1) + fibonacci(n-2)",  # Exponential recursion
            "result = ''\nfor item in items:\n    result += str(item)",  # String concatenation in loop
            "for i in range(1000000):\n    x = [0] * 1000000",  # Memory allocation in loop
            "import time\nfor i in range(n):\n    time.sleep(0.1)",  # Sleep in loop
            "data = []\nfor i in range(n):\n    data.insert(0, i)",  # Inefficient list insert
            "for key in dict.keys():\n    if key in dict:\n        process(dict[key])",  # Redundant lookup
        ]
        
        for i, code in enumerate(performance_issues * (size // (2 * len(performance_issues)) + 1)):
            if len(dataset) >= size // 2:
                break
            dataset.append({
                'id': f'perf_issue_{i+1}',
                'code': code,
                'language': 'python',
                'has_error': True,
                'error_type': 'performance_issue',
                'description': 'Code with performance issue'
            })
        
        # Negative cases (efficient code)
        efficient_code = [
            "result = sum(i * j for i in range(n) for j in range(n))",
            "result = [i for i in range(n)]\nresult.sort()",
            "large_set = set(large_list)\nfor item in items:\n    if item in large_set:\n        process(item)",
            "for i, item in enumerate(items):\n    if should_break(item):\n        break\n    process(item)",
            "@lru_cache(maxsize=None)\ndef fibonacci(n):\n    if n <= 1:\n        return n\n    return fibonacci(n-1) + fibonacci(n-2)",
            "result = ''.join(str(item) for item in items)",
            "data = [0] * 1000000\nfor i in range(1000):\n    data[i] = i",
            "results = [process(i) for i in range(n)]",
            "data = [i for i in range(n)]\ndata.reverse()",
            "for key, value in dict.items():\n    process(value)",
        ]
        
        for i, code in enumerate(efficient_code * (size // (2 * len(efficient_code)) + 1)):
            if len(dataset) >= size:
                break
            dataset.append({
                'id': f'perf_efficient_{i+1}',
                'code': code,
                'language': 'python',
                'has_error': False,
                'error_type': 'performance_issue',
                'description': 'Efficient code'
            })
        
        return dataset[:size]
    
    def generate_anti_pattern_dataset(self, size: int = 100) -> List[Dict[str, Any]]:
        """
        Generate dataset for anti-pattern detection.
        
        Target: <20% FPR (Requirement 3.2)
        """
        print(f"Generating {size} anti-pattern test cases...")
        
        dataset = []
        
        # Positive cases (with anti-patterns)
        anti_patterns = [
            "def function():\n    global x\n    x = 5",  # Global variable abuse
            "class MyClass:\n    pass\n\ndef method(self):\n    pass\nMyClass.method = method",  # Monkey patching
            "try:\n    risky_operation()\nexcept:\n    pass",  # Bare except
            "if x == True:\n    do_something()",  # Comparing to True
            "result = None\nif condition:\n    result = value1\nelse:\n    result = value2",  # Unnecessary None init
            "def func(x=[]):\n    x.append(1)\n    return x",  # Mutable default argument
            "for i in range(len(items)):\n    print(items[i])",  # Not using enumerate
            "if type(x) == int:\n    process(x)",  # Using type() instead of isinstance()
            "x = 5\ny = 5\nif x == 5 and y == 5:\n    pass",  # Repeated literal
            "class MyClass:\n    def __init__(self):\n        self.x = 5\n        self.y = 10\n        self.z = 15\n        # ... 20 more attributes",  # God object
        ]
        
        for i, code in enumerate(anti_patterns * (size // (2 * len(anti_patterns)) + 1)):
            if len(dataset) >= size // 2:
                break
            dataset.append({
                'id': f'anti_pattern_{i+1}',
                'code': code,
                'language': 'python',
                'has_error': True,
                'error_type': 'anti_pattern',
                'description': 'Code with anti-pattern'
            })
        
        # Negative cases (clean code)
        clean_code = [
            "def function(x):\n    return x * 2",
            "class MyClass:\n    def method(self):\n        return self.value",
            "try:\n    risky_operation()\nexcept ValueError as e:\n    handle_error(e)",
            "if x:\n    do_something()",
            "result = value1 if condition else value2",
            "def func(x=None):\n    if x is None:\n        x = []\n    x.append(1)\n    return x",
            "for item in items:\n    print(item)",
            "if isinstance(x, int):\n    process(x)",
            "CONSTANT = 5\nif x == CONSTANT and y == CONSTANT:\n    pass",
            "class MyClass:\n    def __init__(self, x, y):\n        self.x = x\n        self.y = y",
        ]
        
        for i, code in enumerate(clean_code * (size // (2 * len(clean_code)) + 1)):
            if len(dataset) >= size:
                break
            dataset.append({
                'id': f'anti_pattern_clean_{i+1}',
                'code': code,
                'language': 'python',
                'has_error': False,
                'error_type': 'anti_pattern',
                'description': 'Clean code without anti-patterns'
            })
        
        return dataset[:size]
    
    def generate_clean_code_dataset(self, size: int = 200) -> List[Dict[str, Any]]:
        """
        Generate dataset of clean code for FPR testing.
        
        Used to validate overall FPR < 25% (Requirement 3.8)
        """
        print(f"Generating {size} clean code samples...")
        
        clean_samples = [
            "def add(a, b):\n    return a + b",
            "class Calculator:\n    def multiply(self, x, y):\n        return x * y",
            "result = [x * 2 for x in range(10)]",
            "with open('file.txt', 'r') as f:\n    data = f.read()",
            "import json\ndata = json.loads(json_string)",
            "def process_data(items):\n    return [item.strip() for item in items if item]",
            "class User:\n    def __init__(self, name, email):\n        self.name = name\n        self.email = email",
            "def validate_input(value):\n    if not isinstance(value, str):\n        raise ValueError('Expected string')\n    return value.strip()",
            "numbers = [1, 2, 3, 4, 5]\ntotal = sum(numbers)",
            "def fibonacci_generator(n):\n    a, b = 0, 1\n    for _ in range(n):\n        yield a\n        a, b = b, a + b",
        ]
        
        dataset = []
        for i, code in enumerate(clean_samples * (size // len(clean_samples) + 1)):
            if len(dataset) >= size:
                break
            dataset.append({
                'id': f'clean_code_{i+1}',
                'code': code,
                'language': 'python',
                'has_error': False,
                'error_type': 'none',
                'description': 'Clean code for FPR testing'
            })
        
        return dataset[:size]
    
    def generate_test_projects(self, sizes: List[tuple] = None):
        """
        Generate test projects of various sizes for speed benchmarking.
        
        Validates Requirement 9.1: Analysis < 30s for <100MB projects
        """
        if sizes is None:
            sizes = [
                ('small', 5, 10),      # 5 MB, 10 files
                ('medium', 50, 100),   # 50 MB, 100 files
                ('large', 95, 500),    # 95 MB, 500 files
            ]
        
        print(f"Generating {len(sizes)} test projects...")
        
        projects = []
        
        for name, size_mb, num_files in sizes:
            print(f"  Creating {name} project ({size_mb} MB, {num_files} files)...")
            
            project_dir = self.output_dir / "projects" / name
            project_dir.mkdir(exist_ok=True, parents=True)
            
            # Calculate approximate size per file
            size_per_file_kb = (size_mb * 1024) // num_files
            
            # Generate files
            for i in range(num_files):
                file_path = project_dir / f"module_{i}.py"
                
                # Generate code to fill the file
                lines = []
                lines.append(f"# Module {i}")
                lines.append(f"# Generated for benchmarking")
                lines.append("")
                
                # Add functions to reach target size
                num_functions = max(1, size_per_file_kb // 2)
                for j in range(num_functions):
                    lines.append(f"def function_{j}(x):")
                    lines.append(f"    '''Function {j} in module {i}'''")
                    lines.append(f"    result = x * {j}")
                    lines.append(f"    return result")
                    lines.append("")
                
                file_path.write_text('\n'.join(lines))
            
            # Create project metadata
            metadata = {
                'name': name,
                'size_mb': size_mb,
                'num_files': num_files,
                'path': str(project_dir),
                'created': datetime.now().isoformat()
            }
            
            projects.append(metadata)
            
            # Save metadata
            metadata_path = project_dir / "metadata.json"
            with open(metadata_path, 'w') as f:
                json.dump(metadata, f, indent=2)
        
        return projects
    
    def generate_all_datasets(self, size: str = 'medium'):
        """
        Generate all test datasets.
        
        Args:
            size: 'small', 'medium', or 'large'
        """
        size_map = {
            'small': 50,
            'medium': 100,
            'large': 500
        }
        
        dataset_size = size_map.get(size, 100)
        
        print(f"\n{'='*60}")
        print(f"Generating Benchmark Datasets (size: {size})")
        print(f"{'='*60}\n")
        
        # Generate accuracy test datasets
        print("1. Accuracy Test Datasets")
        print("-" * 60)
        
        syntax_dataset = self.generate_syntax_error_dataset(dataset_size)
        self._save_dataset(syntax_dataset, "accuracy_tests/syntax_errors.json")
        
        semantic_dataset = self.generate_semantic_error_dataset(dataset_size)
        self._save_dataset(semantic_dataset, "accuracy_tests/semantic_errors.json")
        
        security_dataset = self.generate_security_vulnerability_dataset(dataset_size)
        self._save_dataset(security_dataset, "accuracy_tests/security_vulnerabilities.json")
        
        # Generate FPR test datasets
        print("\n2. FPR Test Datasets")
        print("-" * 60)
        
        performance_dataset = self.generate_performance_issue_dataset(dataset_size)
        self._save_dataset(performance_dataset, "fpr_tests/performance_issues.json")
        
        anti_pattern_dataset = self.generate_anti_pattern_dataset(dataset_size)
        self._save_dataset(anti_pattern_dataset, "fpr_tests/anti_patterns.json")
        
        clean_dataset = self.generate_clean_code_dataset(dataset_size * 2)
        self._save_dataset(clean_dataset, "fpr_tests/clean_code.json")
        
        # Generate test projects
        print("\n3. Test Projects (Speed Benchmarking)")
        print("-" * 60)
        
        projects = self.generate_test_projects()
        self._save_dataset(projects, "projects/metadata.json")
        
        # Generate summary
        summary = {
            'generated': datetime.now().isoformat(),
            'size': size,
            'datasets': {
                'syntax_errors': len(syntax_dataset),
                'semantic_errors': len(semantic_dataset),
                'security_vulnerabilities': len(security_dataset),
                'performance_issues': len(performance_dataset),
                'anti_patterns': len(anti_pattern_dataset),
                'clean_code': len(clean_dataset)
            },
            'projects': len(projects),
            'total_test_cases': (
                len(syntax_dataset) +
                len(semantic_dataset) +
                len(security_dataset) +
                len(performance_dataset) +
                len(anti_pattern_dataset) +
                len(clean_dataset)
            )
        }
        
        self._save_dataset(summary, "summary.json")
        
        print(f"\n{'='*60}")
        print(f"Dataset Generation Complete!")
        print(f"{'='*60}")
        print(f"Total test cases: {summary['total_test_cases']}")
        print(f"Output directory: {self.output_dir}")
        print(f"{'='*60}\n")
        
        return summary
    
    def _save_dataset(self, dataset: Any, filename: str):
        """Save dataset to JSON file."""
        output_path = self.output_dir / filename
        output_path.parent.mkdir(exist_ok=True, parents=True)
        
        with open(output_path, 'w') as f:
            json.dump(dataset, f, indent=2)
        
        print(f"  Saved: {filename}")


def main():
    """Main entry point."""
    parser = argparse.ArgumentParser(
        description='Generate test datasets for performance benchmarking'
    )
    parser.add_argument(
        '--output',
        type=str,
        default='test_datasets',
        help='Output directory for datasets'
    )
    parser.add_argument(
        '--size',
        type=str,
        choices=['small', 'medium', 'large'],
        default='medium',
        help='Size of datasets to generate'
    )
    
    args = parser.parse_args()
    
    generator = BenchmarkDatasetGenerator(output_dir=args.output)
    generator.generate_all_datasets(size=args.size)


if __name__ == '__main__':
    main()
