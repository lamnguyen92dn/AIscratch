# Academic Datasets Validation Fix

## Vấn đề (Problem)

Khi thu thập dữ liệu từ Academic Datasets, gặp lỗi validation:
```
ERROR: 2 validation errors for GroundTruthError
location: Field required [type=missing]
description: Field required [type=missing]
```

## Nguyên nhân (Root Cause)

Model `GroundTruthError` trong `src/models/training.py` yêu cầu:
- `location: CodeLocation` (bắt buộc)
- `description: str` (bắt buộc)

Nhưng code trong `academic_datasets_source.py` đang sử dụng:
- `line_number: int` (không tồn tại trong model)
- `column_number: int` (không tồn tại trong model)
- `message: str` (không tồn tại trong model)

## Giải pháp (Solution)

### 1. Import CodeLocation
```python
from src.models.error import ErrorType, Severity, CodeLocation
```

### 2. Thay đổi cấu trúc GroundTruthError

**Trước (Before):**
```python
GroundTruthError(
    type=ErrorType.LOGIC_ERROR,
    severity=Severity.HIGH,
    line_number=11,
    column_number=8,
    message="IndexOutOfBoundsException: end index not validated",
    confidence=1.0,
    verified_by=['defects4j', 'test_suite']
)
```

**Sau (After):**
```python
GroundTruthError(
    type=ErrorType.LOGIC_ERROR,
    severity=Severity.HIGH,
    location=CodeLocation(
        file_path="TimeSeries.java",
        line_start=11,
        line_end=11,
        column_start=8,
        column_end=50
    ),
    description="IndexOutOfBoundsException: end index not validated",
    confidence=1.0,
    verified_by=['defects4j', 'test_suite']
)
```

## Các thay đổi (Changes Made)

### Defects4J Samples (3 samples)
1. **Chart Project**: Fixed IndexOutOfBoundsException error
2. **Lang Project**: Fixed number parsing logic error
3. **Math Project**: Fixed recursive call parameter order error

### CodeXGLUE Samples (3 samples)
1. **Python**: Fixed missing null check in data processing
2. **JavaScript**: Fixed empty array check in findMax
3. **Java**: Fixed off-by-one error in binary search

### Devign Samples (4 samples)
1. **Buffer Overflow 1**: Fixed copy_string vulnerability
2. **Buffer Overflow 2**: Fixed read_data vulnerability
3. **Command Injection**: Fixed process_input vulnerability
4. **Null Pointer**: Fixed allocate_array missing null check

## Tổng kết (Summary)

- ✅ Đã sửa tất cả 10 samples trong Academic Datasets
- ✅ Tất cả GroundTruthError đều có đầy đủ `location` và `description`
- ✅ Không còn lỗi validation
- ✅ Code đã pass diagnostics check

## Kết quả mong đợi (Expected Results)

Khi chạy "Collect New Data" từ frontend:
- Academic Datasets sẽ thu thập được 10 samples
- Không còn lỗi validation
- Dữ liệu sẽ được hiển thị trong frontend
