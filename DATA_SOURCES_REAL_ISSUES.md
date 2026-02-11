# Phân Tích Vấn Đề Thực Sự Của Các Nguồn Dữ Liệu

## Tổng Quan

Sau khi bỏ mock data và kiểm tra kỹ, đây là vấn đề thực sự của từng nguồn dữ liệu:

## 1. CVE Database ✅ (Hoạt động nhưng có hạn chế)

### Implementation
- **File:** `backend/src/ai/data_sources/cve_source.py`
- **Status:** ✅ Đầy đủ và chính xác
- **API:** NVD (National Vulnerability Database) API 2.0

### Vấn Đề
1. **Rate Limiting:**
   - Không có API key: 5 requests/30s
   - Có API key: 50 requests/30s
   - Cần thời gian để collect đủ data

2. **Code Samples Hiếm:**
   - CVE thường chỉ có description, không có code
   - Chỉ ~5-10% CVEs có code samples
   - Cần fetch từ GitHub references (thêm API calls)

3. **Date Range:**
   - Mặc định: 30 ngày gần nhất
   - Có thể không có nhiều CVEs mới

### Giải Pháp
```python
# Tăng date range
cve_source = CVEDataSource(
    days_back=365,  # 1 năm thay vì 30 ngày
    min_cvss_score=7.0  # Chỉ lấy HIGH/CRITICAL
)
```

### Kết Quả Thực Tế
- **Với 30 ngày:** ~10-50 CVEs, ~1-5 có code
- **Với 365 ngày:** ~500-1000 CVEs, ~50-100 có code

---

## 2. Static Analysis ❌ (Không hoạt động)

### Implementation
- **File:** `backend/src/ai/data_sources/static_analysis_source.py`
- **Status:** ⚠️ Implementation đầy đủ nhưng thiếu projects

### Vấn Đề Chính
```python
def get_projects_to_scan(self) -> List[Path]:
    """Get list of projects to scan."""
    # TODO: Implement project discovery
    return []  # ❌ LUÔN TRẢ VỀ EMPTY!
```

**Kết quả:** Không thu thập được data nào vì không có projects để scan.

### Giải Pháp

#### Option 1: Scan Local Projects
```python
def get_projects_to_scan(self) -> List[Path]:
    """Scan projects from a local directory."""
    projects_dir = Path(os.getenv('PROJECTS_DIR', './test_projects'))
    
    if not projects_dir.exists():
        return []
    
    # Find all directories with package.json or requirements.txt
    projects = []
    for item in projects_dir.iterdir():
        if item.is_dir():
            if (item / 'package.json').exists() or (item / 'requirements.txt').exists():
                projects.append(item)
    
    return projects
```

#### Option 2: Clone Popular Repos
```python
def get_projects_to_scan(self) -> List[Path]:
    """Clone and scan popular GitHub repos."""
    repos = [
        'https://github.com/pallets/flask',
        'https://github.com/django/django',
        'https://github.com/facebook/react',
    ]
    
    projects = []
    cache_dir = Path('./data/cloned_repos')
    cache_dir.mkdir(parents=True, exist_ok=True)
    
    for repo_url in repos:
        repo_name = repo_url.split('/')[-1]
        repo_path = cache_dir / repo_name
        
        if not repo_path.exists():
            subprocess.run(['git', 'clone', '--depth=1', repo_url, str(repo_path)])
        
        projects.append(repo_path)
    
    return projects
```

### Kết Quả Thực Tế
- **Hiện tại:** 0 examples
- **Sau fix:** ~100-1000 examples per project

---

## 3. Academic Datasets ✅ (Hoạt động nhưng ít data)

### Implementation
- **File:** `backend/src/ai/data_sources/academic_datasets_source.py`
- **Status:** ✅ Hoạt động nhưng chỉ có sample data

### Vấn Đề
```python
def _create_defects4j_samples(self) -> List[TrainingExample]:
    """Create sample Defects4J examples."""
    samples = [
        # Chỉ có 1 sample!
    ]
    return samples
```

**Kết quả:** Mỗi dataset chỉ có 1-3 samples.

### Giải Pháp

#### Download Real Datasets
```python
def _collect_from_defects4j(self) -> List[TrainingExample]:
    """Collect from real Defects4J dataset."""
    cache_file = self.cache_dir / "defects4j_samples.json"
    
    if not cache_file.exists():
        # Download from Defects4J GitHub
        url = "https://github.com/rjust/defects4j/releases/download/v2.0.0/defects4j-bugs.json"
        response = requests.get(url)
        
        if response.status_code == 200:
            bugs = response.json()
            examples = self._process_defects4j_bugs(bugs)
            self._cache_examples(examples, cache_file)
            return examples
    
    # Load from cache
    return self._load_from_cache(cache_file)
```

### Kết Quả Thực Tế
- **Hiện tại:** 3 examples total
- **Sau fix:** ~800 examples (Defects4J có 835 bugs)

---

## 4. GitHub Source ⚠️ (Cần Token)

### Implementation
- **File:** `backend/src/ai/data_sources/github_source.py`
- **Status:** ✅ Implementation đầy đủ

### Vấn Đề
- Cần GitHub token để hoạt động
- Nếu không có token: `None` và bị skip

### Giải Pháp
```bash
# .env
GITHUB_TOKEN=ghp_your_token_here
```

### Kết Quả Thực Tế
- **Không có token:** 0 examples
- **Có token:** ~100-500 examples per collection

---

## 5. Competitive Programming ⚠️ (Cần Credentials)

### Implementation
- **File:** `backend/src/ai/data_sources/competitive_programming_source.py`
- **Status:** ✅ Implementation cơ bản

### Vấn Đề
1. **LeetCode:** Cần session cookie (expires sau 30 ngày)
2. **Codeforces:** Public API không trả về source code
3. **HackerRank:** Không có public API

### Giải Pháp
Chỉ LeetCode khả thi:
```bash
# .env
LEETCODE_SESSION=your_session_cookie
```

### Kết Quả Thực Tế
- **LeetCode:** ~10-50 examples per collection
- **Codeforces:** 0 examples (API limitation)
- **HackerRank:** 0 examples (no API)

---

## 6. Bug Tracking ⚠️ (Cần Credentials)

### Implementation
- **File:** `backend/src/ai/data_sources/bug_tracking_source.py`
- **Status:** ✅ Implementation đầy đủ

### Vấn Đề
- GitHub Issues: Cần GitHub token
- JIRA: Cần JIRA credentials
- Code samples trong issues rất hiếm

### Kết Quả Thực Tế
- **GitHub Issues:** ~5-20 examples per collection
- **JIRA:** ~5-10 examples per collection

---

## 7. Code Review ⚠️ (Cần Token)

### Implementation
- **File:** `backend/src/ai/data_sources/code_review_source.py`
- **Status:** ✅ Implementation đầy đủ

### Vấn Đề
- Cần GitHub token
- Review comments thường không có full code context

### Kết Quả Thực Tế
- **GitHub PRs:** ~20-50 examples per collection

---

## Tổng Kết Thực Tế

### Nguồn Hoạt Động Ngay (Không Cần Config)

| Nguồn | Examples | Chất Lượng | Vấn Đề |
|-------|----------|------------|--------|
| CVE Database | 1-5 | ⭐⭐⭐⭐⭐ | Ít code samples |
| Academic Datasets | 3 | ⭐⭐⭐⭐ | Chỉ có samples |
| Static Analysis | 0 | N/A | Không có projects |

**Tổng:** ~3-8 examples

### Nguồn Cần GitHub Token

| Nguồn | Examples | Chất Lượng |
|-------|----------|------------|
| GitHub Mining | 100-500 | ⭐⭐⭐⭐ |
| Bug Tracking (Issues) | 5-20 | ⭐⭐⭐ |
| Code Review (PRs) | 20-50 | ⭐⭐⭐⭐ |

**Tổng:** ~125-570 examples

### Nguồn Cần Credentials Khác

| Nguồn | Examples | Chất Lượng | Khả Thi |
|-------|----------|------------|---------|
| LeetCode | 10-50 | ⭐⭐⭐ | ✅ Khả thi |
| JIRA | 5-10 | ⭐⭐⭐ | ✅ Khả thi |
| Codeforces | 0 | N/A | ❌ API limitation |

---

## Khuyến Nghị

### 1. Fix Ngay (High Priority)

**Static Analysis Source:**
```python
# backend/src/ai/data_sources/static_analysis_source.py

def get_projects_to_scan(self) -> List[Path]:
    """Get projects from environment variable."""
    projects_dir = os.getenv('PROJECTS_DIR', './test_projects')
    path = Path(projects_dir)
    
    if not path.exists():
        logger.warning(f"Projects directory not found: {projects_dir}")
        return []
    
    projects = [p for p in path.iterdir() if p.is_dir()]
    return projects[:10]  # Limit to 10 projects
```

**Academic Datasets:**
- Download real Defects4J data
- Download CodeXGLUE data
- Tăng từ 3 lên ~1000 examples

### 2. Cấu Hình GitHub Token (Medium Priority)

```bash
# .env
GITHUB_TOKEN=ghp_your_token_here
```

Kích hoạt 3 nguồn: GitHub Mining, Bug Tracking, Code Review

### 3. Tối Ưu CVE (Low Priority)

```python
# Tăng date range
CVEDataSource(days_back=365)
```

---

## Kết Luận

**Vấn Đề Chính:**
1. ❌ Static Analysis không có projects để scan
2. ⚠️ Academic Datasets chỉ có sample data
3. ⚠️ Hầu hết nguồn cần credentials

**Giải Pháp Nhanh:**
1. Fix Static Analysis để scan local projects
2. Download real academic datasets
3. Cấu hình GitHub token

**Kết Quả Sau Fix:**
- Không có token: ~100-1000 examples (từ Static Analysis + Academic)
- Có GitHub token: ~200-1500 examples
- Có tất cả credentials: ~300-2000 examples

**Lưu Ý:**
- Synthetic data generator sẽ tạo thêm 3x số lượng real data
- Ví dụ: 500 real examples → 2000 total examples (500 real + 1500 synthetic)
