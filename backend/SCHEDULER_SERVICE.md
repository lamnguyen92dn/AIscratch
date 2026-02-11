# Scheduler Service - Continuous Data Updates

## Overview

The Scheduler Service provides automated, continuous data collection for the AI Code Analyzer training dataset. It uses APScheduler to run background jobs on configurable schedules.

## Features

- ✅ **Automated Data Collection** - Schedule data collection from multiple sources
- ✅ **Flexible Scheduling** - Use cron expressions for custom schedules
- ✅ **Job Management** - Create, pause, resume, and delete scheduled jobs
- ✅ **Manual Triggers** - Trigger jobs to run immediately outside of schedule
- ✅ **Job History** - Track last run time and status for each job
- ✅ **Default Schedules** - Pre-configured schedules for common update patterns

## Default Schedules

The service comes with 4 pre-configured schedules:

### 1. GitHub Daily Update
- **Schedule**: `0 2 * * *` (2 AM daily)
- **Sources**: `["github"]`
- **Status**: Enabled by default
- **Purpose**: Collect new bug fix commits from GitHub repositories

### 2. CVE Daily Update
- **Schedule**: `0 3 * * *` (3 AM daily)
- **Sources**: `["cve"]`
- **Status**: Enabled by default
- **Purpose**: Collect new vulnerability samples from CVE database

### 3. Static Analysis Weekly Scan
- **Schedule**: `0 4 * * 0` (4 AM every Sunday)
- **Sources**: `["static_analysis"]`
- **Status**: Enabled by default
- **Purpose**: Run static analysis tools on open source projects

### 4. Full Collection Monthly
- **Schedule**: `0 5 1 * *` (5 AM on 1st of month)
- **Sources**: `null` (all sources)
- **Status**: Disabled by default (resource intensive)
- **Purpose**: Full dataset collection from all sources

## API Endpoints

### List All Schedules
```http
GET /api/v1/schedules
```

Response:
```json
[
  {
    "job_id": "github_daily_update",
    "name": "GitHub Daily Update",
    "enabled": true,
    "next_run_time": "2024-02-10T02:00:00Z",
    "last_run_time": "2024-02-09T02:00:00Z",
    "last_run_status": "success"
  }
]
```

### Get Schedule Status
```http
GET /api/v1/schedules/{job_id}
```

Response:
```json
{
  "job_id": "github_daily_update",
  "name": "GitHub Daily Update",
  "enabled": true,
  "next_run_time": "2024-02-10T02:00:00Z",
  "last_run_time": "2024-02-09T02:00:00Z",
  "last_run_status": "success"
}
```

### Create Schedule
```http
POST /api/v1/schedules
Content-Type: application/json

{
  "job_id": "custom_update",
  "name": "Custom Update Job",
  "enabled": true,
  "cron_expression": "0 6 * * *",
  "sources": ["github", "cve"]
}
```

Response: `201 Created` with JobStatus

### Delete Schedule
```http
DELETE /api/v1/schedules/{job_id}
```

Response: `204 No Content`

### Pause Schedule
```http
POST /api/v1/schedules/{job_id}/pause
```

Response: JobStatus with `enabled: false`

### Resume Schedule
```http
POST /api/v1/schedules/{job_id}/resume
```

Response: JobStatus with `enabled: true`

### Trigger Job Now
```http
POST /api/v1/schedules/{job_id}/trigger
```

Response:
```json
{
  "job_id": "github_daily_update",
  "message": "Job triggered successfully"
}
```

## Cron Expression Format

Cron expressions use the standard 5-field format:

```
* * * * *
│ │ │ │ │
│ │ │ │ └─── Day of week (0-6, Sunday=0)
│ │ │ └───── Month (1-12)
│ │ └─────── Day of month (1-31)
│ └───────── Hour (0-23)
└─────────── Minute (0-59)
```

### Examples

- `0 2 * * *` - Every day at 2:00 AM
- `0 */6 * * *` - Every 6 hours
- `0 0 * * 0` - Every Sunday at midnight
- `0 0 1 * *` - First day of every month at midnight
- `*/30 * * * *` - Every 30 minutes

## Usage Examples

### Python Code

```python
from src.core.scheduler_service import SchedulerService, ScheduleConfig
from src.core.dataset_service import DatasetService

# Initialize services
dataset_service = DatasetService()
scheduler_service = SchedulerService(dataset_service)

# Start scheduler
scheduler_service.start()

# Add custom schedule
schedule = ScheduleConfig(
    job_id="hourly_github_update",
    name="Hourly GitHub Update",
    enabled=True,
    cron_expression="0 * * * *",  # Every hour
    sources=["github"]
)
scheduler_service.add_schedule(schedule)

# List all schedules
schedules = scheduler_service.list_schedules()
for schedule in schedules:
    print(f"{schedule.name}: next run at {schedule.next_run_time}")

# Trigger job manually
scheduler_service.trigger_job_now("github_daily_update")

# Pause a schedule
scheduler_service.pause_schedule("github_daily_update")

# Resume a schedule
scheduler_service.resume_schedule("github_daily_update")

# Shutdown scheduler (on application exit)
scheduler_service.shutdown(wait=True)
```

### cURL Examples

```bash
# List all schedules
curl http://localhost:8000/api/v1/schedules

# Get specific schedule
curl http://localhost:8000/api/v1/schedules/github_daily_update

# Create new schedule
curl -X POST http://localhost:8000/api/v1/schedules \
  -H "Content-Type: application/json" \
  -d '{
    "job_id": "custom_update",
    "name": "Custom Update",
    "enabled": true,
    "cron_expression": "0 6 * * *",
    "sources": ["github"]
  }'

# Trigger job now
curl -X POST http://localhost:8000/api/v1/schedules/github_daily_update/trigger

# Pause schedule
curl -X POST http://localhost:8000/api/v1/schedules/github_daily_update/pause

# Resume schedule
curl -X POST http://localhost:8000/api/v1/schedules/github_daily_update/resume

# Delete schedule
curl -X DELETE http://localhost:8000/api/v1/schedules/custom_update
```

## Configuration

### Environment Variables

```bash
# GitHub API token for data collection
GITHUB_TOKEN=your_github_token_here

# Scheduler timezone (default: UTC)
SCHEDULER_TIMEZONE=UTC

# Maximum concurrent jobs (default: 3)
SCHEDULER_MAX_WORKERS=3
```

### Scheduler Settings

The scheduler can be configured in `scheduler_service.py`:

```python
job_defaults = {
    'coalesce': True,  # Combine missed runs
    'max_instances': 1,  # Only one instance per job
    'misfire_grace_time': 3600  # 1 hour grace period
}
```

## Monitoring

### Job History

The scheduler tracks execution history for each job:

```python
scheduler_service.job_history
# {
#     'github_daily_update': {
#         'last_run_time': '2024-02-09T02:00:00Z',
#         'last_run_status': 'success',
#         'collection_job_id': 'job_123abc',
#         'sources': ['github']
#     }
# }
```

### Logs

The scheduler logs all important events:

```
INFO - Scheduler service started with default jobs
INFO - Added scheduled job: GitHub Daily Update (cron: 0 2 * * *)
INFO - Starting scheduled data collection: github_daily_update
INFO - Scheduled data collection completed: github_daily_update (collection job: job_123abc)
```

## Error Handling

### Job Execution Failures

If a scheduled job fails, the error is logged and recorded in job history:

```python
{
    'last_run_time': '2024-02-09T02:00:00Z',
    'last_run_status': 'failed',
    'error': 'GitHub API rate limit exceeded',
    'sources': ['github']
}
```

The scheduler will continue running and retry on the next scheduled time.

### Misfire Handling

If a job misses its scheduled time (e.g., server was down):
- **Coalesce**: Multiple missed runs are combined into one
- **Grace Period**: 1 hour grace period to catch up
- **Max Instances**: Only one instance runs at a time

## Best Practices

1. **Schedule During Off-Peak Hours**
   - Run resource-intensive jobs at night (2-5 AM)
   - Avoid peak usage times

2. **Stagger Job Times**
   - Don't schedule all jobs at the same time
   - Space out jobs by 1 hour intervals

3. **Monitor Job History**
   - Check `last_run_status` regularly
   - Investigate failed jobs promptly

4. **Use Appropriate Frequencies**
   - Daily: GitHub, CVE (fast-changing sources)
   - Weekly: Static analysis (slower-changing)
   - Monthly: Full collection (resource-intensive)

5. **Test Before Enabling**
   - Create jobs as disabled initially
   - Test with manual trigger first
   - Enable after confirming success

## Troubleshooting

### Job Not Running

1. Check if scheduler is started:
   ```python
   scheduler_service.scheduler.running  # Should be True
   ```

2. Check if job is enabled:
   ```python
   status = scheduler_service.get_schedule_status(job_id)
   print(status.enabled)  # Should be True
   ```

3. Check next run time:
   ```python
   print(status.next_run_time)  # Should be in the future
   ```

### Job Failing

1. Check job history:
   ```python
   history = scheduler_service.job_history.get(job_id)
   print(history.get('error'))
   ```

2. Check logs for detailed error messages

3. Test data collection manually:
   ```python
   dataset_service.start_data_collection(sources=['github'])
   ```

### Invalid Cron Expression

If you get an error creating a schedule, verify your cron expression:

```python
from apscheduler.triggers.cron import CronTrigger

# Test cron expression
try:
    trigger = CronTrigger.from_crontab("0 2 * * *")
    print("Valid cron expression")
except Exception as e:
    print(f"Invalid: {e}")
```

## Integration with Frontend

The scheduler can be managed from the frontend UI:

1. **View Schedules** - Display all scheduled jobs with status
2. **Create Schedule** - Form to create custom schedules
3. **Manage Jobs** - Pause, resume, delete, trigger buttons
4. **Job History** - Show last run time and status

See `TRAINING_UI_ENHANCEMENT.md` for frontend integration details.

## Future Enhancements

- [ ] Persistent job store (database instead of memory)
- [ ] Email notifications on job failure
- [ ] Slack/Discord webhook integration
- [ ] Job execution metrics and analytics
- [ ] Dynamic schedule adjustment based on data quality
- [ ] Retry logic with exponential backoff
- [ ] Job dependencies and chaining
- [ ] Resource usage monitoring per job

## References

- [APScheduler Documentation](https://apscheduler.readthedocs.io/)
- [Cron Expression Guide](https://crontab.guru/)
- [FastAPI Background Tasks](https://fastapi.tiangolo.com/tutorial/background-tasks/)
