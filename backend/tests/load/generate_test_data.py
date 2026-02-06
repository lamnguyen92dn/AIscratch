"""
Generate test data for load testing.

Creates ZIP files with code projects of various sizes:
- small_project.zip: < 10MB
- medium_project.zip: 10-50MB
- large_project.zip: 50-100MB
"""

import os
import zipfile
import random
import string
from pathlib import Path


def generate_python_file(size_kb: int) -> str:
    """
    Generate a Python file with approximately the specified size.
    
    Args:
        size_kb: Target size in kilobytes
        
    Returns:
        Python code as string
    """
    code_lines = [
        "#!/usr/bin/env python3",
        '"""Generated test file for load testing."""',
        "",
        "import os",
        "import sys",
        "from typing import List, Dict, Optional",
        "",
        ""
    ]
    
    # Generate functions to fill the file
    num_functions = max(1, size_kb // 2)
    
    for i in range(num_functions):
        func_name = f"function_{i}"
        code_lines.extend([
            f"def {func_name}(param1: str, param2: int) -> Dict[str, any]:",
            f'    """Generated function {i}."""',
            f"    result = {{",
            f'        "name": "{func_name}",',
            f'        "param1": param1,',
            f'        "param2": param2,',
            f'        "data": [i for i in range(param2)],',
            f"    }}",
            f"    return result",
            "",
            ""
        ])
    
    # Add a main block
    code_lines.extend([
        'if __name__ == "__main__":',
        '    print("Test file generated for load testing")',
        ""
    ])
    
    code = "\n".join(code_lines)
    
    # Pad to reach target size if needed
    current_size = len(code.encode('utf-8'))
    target_size = size_kb * 1024
    
    if current_size < target_size:
        padding_needed = target_size - current_size
        # Add comments to pad
        padding_lines = []
        while len("\n".join(padding_lines).encode('utf-8')) < padding_needed:
            padding_lines.append(
                f"# Padding comment: {''.join(random.choices(string.ascii_letters, k=70))}"
            )
        code += "\n" + "\n".join(padding_lines)
    
    return code


def generate_javascript_file(size_kb: int) -> str:
    """
    Generate a JavaScript file with approximately the specified size.
    
    Args:
        size_kb: Target size in kilobytes
        
    Returns:
        JavaScript code as string
    """
    code_lines = [
        "/**",
        " * Generated test file for load testing",
        " */",
        "",
        ""
    ]
    
    # Generate functions
    num_functions = max(1, size_kb // 2)
    
    for i in range(num_functions):
        func_name = f"function{i}"
        code_lines.extend([
            f"function {func_name}(param1, param2) {{",
            f"  const result = {{",
            f'    name: "{func_name}",',
            f"    param1: param1,",
            f"    param2: param2,",
            f"    data: Array.from({{length: param2}}, (_, i) => i)",
            f"  }};",
            f"  return result;",
            f"}}",
            "",
            ""
        ])
    
    # Add exports
    code_lines.extend([
        "module.exports = {",
    ])
    
    for i in range(num_functions):
        code_lines.append(f"  function{i},")
    
    code_lines.extend([
        "};",
        ""
    ])
    
    code = "\n".join(code_lines)
    
    # Pad to reach target size
    current_size = len(code.encode('utf-8'))
    target_size = size_kb * 1024
    
    if current_size < target_size:
        padding_needed = target_size - current_size
        padding_lines = []
        while len("\n".join(padding_lines).encode('utf-8')) < padding_needed:
            padding_lines.append(
                f"// Padding comment: {''.join(random.choices(string.ascii_letters, k=70))}"
            )
        code += "\n" + "\n".join(padding_lines)
    
    return code


def create_project_structure(base_path: Path, total_size_mb: float):
    """
    Create a project structure with files totaling approximately the target size.
    
    Args:
        base_path: Base directory for the project
        total_size_mb: Target total size in megabytes
    """
    base_path.mkdir(parents=True, exist_ok=True)
    
    # Create directory structure
    (base_path / "src").mkdir(exist_ok=True)
    (base_path / "tests").mkdir(exist_ok=True)
    (base_path / "lib").mkdir(exist_ok=True)
    
    # Calculate sizes
    total_size_kb = int(total_size_mb * 1024)
    
    # Distribute size across files
    # 60% Python, 30% JavaScript, 10% other
    python_size_kb = int(total_size_kb * 0.6)
    js_size_kb = int(total_size_kb * 0.3)
    
    # Create Python files
    num_python_files = max(5, python_size_kb // 100)
    python_file_size = python_size_kb // num_python_files
    
    for i in range(num_python_files):
        file_path = base_path / "src" / f"module_{i}.py"
        code = generate_python_file(python_file_size)
        file_path.write_text(code, encoding='utf-8')
    
    # Create JavaScript files
    num_js_files = max(3, js_size_kb // 100)
    js_file_size = js_size_kb // num_js_files
    
    for i in range(num_js_files):
        file_path = base_path / "lib" / f"module_{i}.js"
        code = generate_javascript_file(js_file_size)
        file_path.write_text(code, encoding='utf-8')
    
    # Create test files
    for i in range(3):
        file_path = base_path / "tests" / f"test_{i}.py"
        code = generate_python_file(50)  # Small test files
        file_path.write_text(code, encoding='utf-8')
    
    # Create README
    readme_path = base_path / "README.md"
    readme_path.write_text(
        f"# Test Project\n\n"
        f"Generated test project for load testing.\n"
        f"Target size: {total_size_mb}MB\n",
        encoding='utf-8'
    )
    
    # Create package.json
    package_json = base_path / "package.json"
    package_json.write_text(
        '{\n'
        '  "name": "test-project",\n'
        '  "version": "1.0.0",\n'
        '  "description": "Test project for load testing"\n'
        '}\n',
        encoding='utf-8'
    )
    
    # Create requirements.txt
    requirements = base_path / "requirements.txt"
    requirements.write_text(
        "pytest>=7.0.0\n"
        "requests>=2.28.0\n"
        "numpy>=1.24.0\n",
        encoding='utf-8'
    )


def create_zip_file(source_dir: Path, zip_path: Path):
    """
    Create a ZIP file from a directory.
    
    Args:
        source_dir: Source directory to zip
        zip_path: Output ZIP file path
    """
    with zipfile.ZipFile(zip_path, 'w', zipfile.ZIP_DEFLATED) as zipf:
        for root, dirs, files in os.walk(source_dir):
            for file in files:
                file_path = Path(root) / file
                arcname = file_path.relative_to(source_dir.parent)
                zipf.write(file_path, arcname)


def get_directory_size(path: Path) -> float:
    """
    Calculate total size of directory in MB.
    
    Args:
        path: Directory path
        
    Returns:
        Size in megabytes
    """
    total_size = 0
    for root, dirs, files in os.walk(path):
        for file in files:
            file_path = Path(root) / file
            total_size += file_path.stat().st_size
    return total_size / (1024 * 1024)


def main():
    """Generate all test data files."""
    print("=" * 60)
    print("Generating Test Data for Load Testing")
    print("=" * 60)
    
    # Create test_data directory
    test_data_dir = Path(__file__).parent / "test_data"
    test_data_dir.mkdir(exist_ok=True)
    
    # Create temporary directory for project files
    temp_dir = test_data_dir / "temp"
    temp_dir.mkdir(exist_ok=True)
    
    # Define projects to create
    projects = [
        ("small_project", 8),    # 8MB target
        ("medium_project", 30),  # 30MB target
        ("large_project", 80),   # 80MB target
    ]
    
    for project_name, target_size_mb in projects:
        print(f"\nGenerating {project_name} (target: {target_size_mb}MB)...")
        
        # Create project directory
        project_dir = temp_dir / project_name
        if project_dir.exists():
            import shutil
            shutil.rmtree(project_dir)
        
        # Create project structure
        create_project_structure(project_dir, target_size_mb)
        
        # Check actual size
        actual_size_mb = get_directory_size(project_dir)
        print(f"  Created project: {actual_size_mb:.2f}MB")
        
        # Create ZIP file
        zip_path = test_data_dir / f"{project_name}.zip"
        create_zip_file(project_dir, zip_path)
        
        # Check ZIP size
        zip_size_mb = zip_path.stat().st_size / (1024 * 1024)
        print(f"  ZIP file: {zip_size_mb:.2f}MB")
        
        # Clean up temp directory
        import shutil
        shutil.rmtree(project_dir)
    
    # Clean up temp directory
    temp_dir.rmdir()
    
    print("\n" + "=" * 60)
    print("Test Data Generation Complete")
    print("=" * 60)
    print(f"\nGenerated files in: {test_data_dir}")
    print("\nFiles created:")
    for file in sorted(test_data_dir.glob("*.zip")):
        size_mb = file.stat().st_size / (1024 * 1024)
        print(f"  - {file.name}: {size_mb:.2f}MB")
    print("\n" + "=" * 60)


if __name__ == "__main__":
    main()
