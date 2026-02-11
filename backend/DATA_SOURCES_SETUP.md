# Data Sources Setup Guide

This guide explains how to configure all 7 data sources for the AI Code Analyzer training dataset.

## Overview

The system supports 7 data sources:

1. ✅ **GitHub Repository Mining** - Bug fix commits from open source
2. ✅ **CVE Database** - Security vulnerabilities
3. ✅ **Static Analysis Tools** - ESLint, Pylint, Bandit results
4. ✅ **Competitive Programming** - LeetCode, Codeforces, HackerRank
5. ✅ **Academic Datasets** - Defects4J, CodeXGLUE, Devign
6. ✅ **Bug Tracking Systems** - JIRA, Bugzilla, GitHub Issues
7. ✅ **Code Review Comments** - GitHub PRs, Gerrit, Phabricator

## Configuration

### 1. GitHub Repository Mining

**Required:** GitHub Personal Access Token

**Steps:**
1. Go to https://github.com/settings/tokens
2. Click "Generate new token (classic)"
3. Select scopes:
   - `public_repo` - Access public repositories
   - `read:org` - Read organization data (optional)
4. Copy the generated token
5. Add to `.env`:
   ```bash
   GITHUB_TOKEN=ghp_your_token_here
   ```

**What it collects:**
- Bug fix commits from popular repositories
- Before/after code comparisons
- Commit messages and issue references

---

### 2. CVE Database

**Required:** None (public API)

**Configuration:**
- No configuration needed
- Automatically active

**What it collects:**
- Security vulnerability examples
- CVE descriptions and affected code
- Severity classifications

---

### 3. Static Analysis Tools

**Required:** None (uses local tools)

**Configuration:**
- Ensure tools are installed:
  ```bash
  # Python
  pip install pylint bandit
  
  # JavaScript/TypeScript
  npm install -g eslint
  ```

**What it collects:**
- Linting errors and warnings
- Code quality issues
- Security vulnerabilities detected by tools

---

### 4. Competitive Programming Platforms

**Required:** Platform credentials

#### LeetCode

**Steps:**
1. Log in to LeetCode
2. Open browser DevTools (F12)
3. Go to Application > Cookies
4. Copy the `LEETCODE_SESSION` cookie value
5. Add to `.env`:
   ```bash
   LEETCODE_SESSION=your_session_cookie_here
   ```

#### Codeforces

**Steps:**
1. Register API access at https://codeforces.com/settings/api
2. Generate API key and secret
3. Add to `.env`:
   ```bash
   CODEFORCES_API_KEY=your_api_key
   CODEFORCES_API_SECRET=your_api_secret
   ```

**What it collects:**
- Wrong submissions (common mistakes)
- Time/space complexity issues
- Algorithm implementation errors

---

### 5. Academic Datasets

**Required:** None (uses cached/downloaded datasets)

**Configuration:**
- Datasets are automatically downloaded and cached
- Cache location: `./data/academic_datasets/`

**Supported datasets:**
- **Defects4J**: Real bugs from Java projects
- **CodeXGLUE**: Code understanding benchmark
- **BigCloneBench**: Code clone detection
- **Devign**: Vulnerability detection dataset

**What it collects:**
- Research-quality bug examples
- Verified vulnerabilities
- Labeled code defects

---

### 6. Bug Tracking Systems

**Required:** System credentials

#### GitHub Issues

**Steps:**
- Uses the same `GITHUB_TOKEN` from step 1
- No additional configuration needed

#### JIRA

**Steps:**
1. Go to your JIRA instance
2. Generate API token at https://id.atlassian.com/manage-profile/security/api-tokens
3. Add to `.env`:
   ```bash
   JIRA_URL=https://your-company.atlassian.net
   JIRA_EMAIL=your-email@example.com
   JIRA_API_TOKEN=your_api_token
   ```

**What it collects:**
- Bug reports with code snippets
- Stack traces
- Error descriptions
- Fix commits

---

### 7. Code Review Comments

**Required:** GitHub token (same as step 1)

**Configuration:**
- Uses the same `GITHUB_TOKEN` from step 1
- No additional configuration needed

**What it collects:**
- Code review feedback
- Requested changes
- Rejected code patterns
- Expert comments

---

## Complete .env Configuration

Here's a complete example of `.env` with all data sources configured:

```bash
# Database
DATABASE_URL=postgresql://analyzer:analyzer_password@localhost:5432/ai_code_analyzer
REDIS_URL=redis://localhost:6379/0

# Application
DEBUG=True
SECRET_KEY=your-secret-key-here
ENCRYPTION_KEY=your-encryption-key-here

# Data Sources
GITHUB_TOKEN=ghp_your_github_token_here
LEETCODE_SESSION=your_leetcode_session_cookie
CODEFORCES_API_KEY=your_codeforces_api_key
CODEFORCES_API_SECRET=your_codeforces_api_secret
JIRA_URL=https://your-company.atlassian.net
JIRA_EMAIL=your-email@example.com
JIRA_API_TOKEN=your_jira_api_token
```

## Verifying Configuration

### Check Active Sources

```bash
curl http://localhost:8000/api/v1/datasets/sources
```

Response will show status of each source:
```json
{
  "sources": [
    {
      "name": "github",
      "status": "active",
      "description": "Mine GitHub repositories..."
    },
    {
      "name": "competitive_programming",
      "status": "inactive",
      "description": "Collect from LeetCode..."
    }
  ],
  "total": 7
}
```

### Start Data Collection

```bash
# Collect from all active sources
curl -X POST http://localhost:8000/api/v1/datasets/collect

# Collect from specific sources
curl -X POST http://localhost:8000/api/v1/datasets/collect \
  -H "Content-Type: application/json" \
  -d '{"sources": ["github", "cve", "academic_datasets"]}'
```

## Minimum Configuration

For basic functionality, you only need:

1. **GitHub Token** - Enables 3 sources:
   - GitHub Repository Mining
   - Bug Tracking (GitHub Issues)
   - Code Review Comments

2. **No configuration** - 2 sources work out of the box:
   - CVE Database
   - Static Analysis Tools
   - Academic Datasets

This gives you **5 out of 7 sources** with minimal setup.

## Troubleshooting

### GitHub API Rate Limiting

**Problem:** "API rate limit exceeded"

**Solution:**
- Authenticated requests have 5,000 requests/hour limit
- Wait for rate limit reset
- Use multiple tokens for higher limits

### LeetCode Session Expired

**Problem:** "Authentication failed"

**Solution:**
- LeetCode sessions expire after ~30 days
- Get a new session cookie from browser
- Update `.env` file

### JIRA Connection Failed

**Problem:** "Failed to connect to JIRA"

**Solution:**
- Verify JIRA URL is correct
- Check API token is valid
- Ensure email matches JIRA account

### Academic Datasets Not Found

**Problem:** "Cache not found"

**Solution:**
- Datasets will be created on first run
- Check `./data/academic_datasets/` directory
- Ensure write permissions

## Security Best Practices

1. **Never commit `.env` file** to version control
2. **Rotate tokens regularly** (every 90 days)
3. **Use read-only tokens** when possible
4. **Limit token scopes** to minimum required
5. **Store tokens securely** in production (use secrets manager)

## Data Collection Schedule

Recommended collection frequency:

- **GitHub**: Daily (new commits)
- **CVE**: Weekly (new vulnerabilities)
- **Static Analysis**: On-demand (when analyzing projects)
- **Competitive Programming**: Weekly (new submissions)
- **Academic Datasets**: Monthly (dataset updates)
- **Bug Tracking**: Daily (new issues)
- **Code Review**: Daily (new PRs)

## Next Steps

After configuration:

1. Verify sources are active: `GET /api/v1/datasets/sources`
2. Start data collection: `POST /api/v1/datasets/collect`
3. Monitor collection job: `GET /api/v1/datasets/jobs/{job_id}`
4. Check dataset statistics: `GET /api/v1/datasets/stats`
5. Validate dataset quality: `GET /api/v1/datasets/validate`

## Support

For issues or questions:
- Check logs in `./logs/app.log`
- Review API documentation at `/docs`
- See `DATA_SOURCE_IMPLEMENTATION_REVIEW.md` for implementation details
