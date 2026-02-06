# Đề Xuất Bổ Sung: Training Model UI Enhancement

## Vấn Đề Hiện Tại

Sau khi phân tích thiết kế, tôi nhận thấy **THIẾU** các tính năng quan trọng để theo dõi toàn bộ quá trình training model từ frontend:

### ❌ Những Gì CHƯA CÓ:

1. **Real-time Training Progress Monitoring**
   - Không có WebSocket endpoint cho training progress
   - Không có UI component để hiển thị training progress real-time
   - Không có metrics live update (loss, accuracy) trong quá trình training

2. **Training Job Management**
   - Không có endpoint để start/stop training job
   - Không có UI để configure training parameters
   - Không có queue management cho training jobs

3. **Training History & Visualization**
   - Không có training history tracking
   - Không có visualization cho training curves (loss, accuracy over epochs)
   - Không có comparison giữa các training runs

4. **Dataset Management UI**
   - Không có UI để xem dataset statistics
   - Không có UI để validate dataset quality
   - Không có UI để manage data sources

5. **Model Comparison & Selection**
   - Không có UI để compare multiple model versions
   - Không có A/B testing interface
   - Không có automated model selection based on metrics

### ✅ Những Gì ĐÃ CÓ:

1. **Model Configuration Page** (Task 27)
   - Current model info
   - Training configuration form
   - Performance metrics chart
   - Version history

2. **Model Management API**
   - GET /api/models/current
   - GET /api/models/versions
   - POST /api/models/update
   - POST /api/models/rollback
   - GET /api/models/metrics

3. **Feedback System**
   - POST /api/feedback
   - GET /api/feedback/stats

---

## Đề Xuất Bổ Sung

### 1. Training Job Management API

```python
# New API Endpoints for Training

@app.post("/api/training/start")
async def start_training(config: TrainingJobConfig):
    """
    Start a new training job.
    
    Request Body:
    {
        "dataset_config": {
            "sources": ["github", "cve", "static_analysis"],
            "target_size": 100000,
            "synthetic_ratio": 3.0
        },
        "model_config": {
            "embedding_dim": 256,
            "hidden_dim": 512,
            "num_gnn_layers": 4,
            "num_transformer_layers": 6
        },
        "training_config": {
            "epochs": 50,
            "batch_size": 32,
            "learning_rate": 0.0001,
            "early_stopping_patience": 10
        }
    }
    
    Response:
    {
        "job_id": "train_job_123",
        "status": "queued",
        "estimated_duration": 7200  // seconds
    }
    """
    job_id = await training_service.start_training_job(config)
    return {"job_id": job_id, "status": "queued"}

@app.get("/api/training/jobs")
async def list_training_jobs(status: Optional[str] = None):
    """
    List all training jobs with optional status filter.
    
    Response:
    {
        "jobs": [
            {
                "job_id": "train_job_123",
                "status": "running",
                "progress": 45,
                "current_epoch": 23,
                "total_epochs": 50,
                "started_at": "2024-01-15T10:00:00Z",
                "estimated_completion": "2024-01-15T12:00:00Z",
                "metrics": {
                    "train_loss": 0.234,
                    "train_accuracy": 0.892,
                    "val_loss": 0.267,
                    "val_accuracy": 0.876
                }
            }
        ]
    }
    """
    jobs = await training_service.list_jobs(status)
    return {"jobs": jobs}

@app.get("/api/training/jobs/{job_id}")
async def get_training_job(job_id: str):
    """Get detailed information about a training job."""
    job = await training_service.get_job(job_id)
    return job

@app.post("/api/training/jobs/{job_id}/cancel")
async def cancel_training_job(job_id: str):
    """Cancel a running training job."""
    await training_service.cancel_job(job_id)
    return {"status": "cancelled"}

@app.get("/api/training/jobs/{job_id}/logs")
async def get_training_logs(job_id: str, lines: int = 100):
    """Get training logs for a job."""
    logs = await training_service.get_logs(job_id, lines)
    return {"logs": logs}

# WebSocket for Real-time Training Progress
@app.websocket("/ws/training/{job_id}")
async def training_websocket(websocket: WebSocket, job_id: str):
    """
    WebSocket for real-time training progress updates.
    
    Messages sent to client:
    {
        "type": "progress",
        "data": {
            "epoch": 23,
            "total_epochs": 50,
            "progress": 46,
            "train_loss": 0.234,
            "train_accuracy": 0.892,
            "val_loss": 0.267,
            "val_accuracy": 0.876,
            "learning_rate": 0.00008,
            "time_elapsed": 3600,
            "time_remaining": 4200
        }
    }
    
    {
        "type": "epoch_complete",
        "data": {
            "epoch": 23,
            "metrics": {...},
            "checkpoint_saved": true
        }
    }
    
    {
        "type": "training_complete",
        "data": {
            "final_metrics": {...},
            "model_path": "checkpoints/final_model.pt",
            "duration": 7200
        }
    }
    """
    await websocket.accept()
    try:
        async for update in training_service.stream_progress(job_id):
            await websocket.send_json(update)
    except Exception as e:
        logger.error(f"Training WebSocket error: {e}")
        await websocket.close()

# Dataset Management API
@app.get("/api/datasets/stats")
async def get_dataset_stats():
    """
    Get dataset statistics.
    
    Response:
    {
        "total_samples": 100000,
        "samples_by_type": {
            "syntax_error": 20000,
            "semantic_error": 30000,
            "security_vulnerability": 25000,
            "performance_issue": 15000,
            "code_smell": 10000
        },
        "samples_by_source": {
            "github": 25000,
            "cve": 15000,
            "static_analysis": 30000,
            "synthetic": 30000
        },
        "quality_score": 0.87,
        "last_updated": "2024-01-15T10:00:00Z"
    }
    """
    stats = await dataset_service.get_stats()
    return stats

@app.post("/api/datasets/collect")
async def start_dataset_collection(config: DatasetCollectionConfig):
    """Start dataset collection job."""
    job_id = await dataset_service.start_collection(config)
    return {"job_id": job_id, "status": "started"}

@app.get("/api/datasets/sources")
async def list_data_sources():
    """List available data sources and their status."""
    sources = await dataset_service.list_sources()
    return {"sources": sources}
```

### 2. Enhanced Frontend Components

#### 2.1 Training Dashboard Component

```typescript
// pages/TrainingDashboard.tsx
const TrainingDashboard = () => {
  const [activeJobs, setActiveJobs] = useState<TrainingJob[]>([])
  const [selectedJob, setSelectedJob] = useState<string | null>(null)
  
  return (
    <div className="max-w-7xl mx-auto px-4 py-8">
      <div className="flex justify-between items-center mb-6">
        <h1 className="text-3xl font-bold">Model Training</h1>
        <button 
          onClick={() => setShowNewJobModal(true)}
          className="btn-primary"
        >
          <PlayIcon /> Start New Training
        </button>
      </div>
      
      {/* Active Training Jobs */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6 mb-8">
        {activeJobs.map(job => (
          <TrainingJobCard 
            key={job.id} 
            job={job}
            onSelect={() => setSelectedJob(job.id)}
          />
        ))}
      </div>
      
      {/* Training History */}
      <Card>
        <CardHeader>
          <h2 className="text-xl font-semibold">Training History</h2>
        </CardHeader>
        <CardContent>
          <TrainingHistoryTable />
        </CardContent>
      </Card>
      
      {/* New Training Job Modal */}
      <NewTrainingJobModal 
        isOpen={showNewJobModal}
        onClose={() => setShowNewJobModal(false)}
      />
    </div>
  )
}
```

#### 2.2 Training Job Card Component

```typescript
// components/training/TrainingJobCard.tsx
const TrainingJobCard = ({ job, onSelect }: TrainingJobCardProps) => {
  const [metrics, setMetrics] = useState<TrainingMetrics | null>(null)
  
  // WebSocket connection for real-time updates
  useEffect(() => {
    const ws = new WebSocket(`ws://localhost:8000/ws/training/${job.id}`)
    
    ws.onmessage = (event) => {
      const update = JSON.parse(event.data)
      if (update.type === 'progress') {
        setMetrics(update.data)
      }
    }
    
    return () => ws.close()
  }, [job.id])
  
  return (
    <Card className="cursor-pointer hover:shadow-lg transition-shadow" onClick={onSelect}>
      <CardHeader>
        <div className="flex justify-between items-start">
          <div>
            <h3 className="text-lg font-semibold">{job.name}</h3>
            <p className="text-sm text-gray-600">Started {formatDate(job.started_at)}</p>
          </div>
          <Badge severity={getStatusColor(job.status)}>
            {job.status}
          </Badge>
        </div>
      </CardHeader>
      
      <CardContent>
        {/* Progress Bar */}
        <div className="mb-4">
          <div className="flex justify-between text-sm mb-1">
            <span>Epoch {metrics?.epoch || 0} / {job.total_epochs}</span>
            <span>{metrics?.progress || 0}%</span>
          </div>
          <ProgressBar progress={metrics?.progress || 0} />
        </div>
        
        {/* Real-time Metrics */}
        {metrics && (
          <div className="grid grid-cols-2 gap-4">
            <MetricDisplay 
              label="Train Loss" 
              value={metrics.train_loss.toFixed(4)}
              trend={calculateTrend(metrics.train_loss)}
            />
            <MetricDisplay 
              label="Train Accuracy" 
              value={`${(metrics.train_accuracy * 100).toFixed(2)}%`}
              trend={calculateTrend(metrics.train_accuracy)}
            />
            <MetricDisplay 
              label="Val Loss" 
              value={metrics.val_loss.toFixed(4)}
              trend={calculateTrend(metrics.val_loss)}
            />
            <MetricDisplay 
              label="Val Accuracy" 
              value={`${(metrics.val_accuracy * 100).toFixed(2)}%`}
              trend={calculateTrend(metrics.val_accuracy)}
            />
          </div>
        )}
        
        {/* Time Remaining */}
        {metrics?.time_remaining && (
          <div className="mt-4 text-sm text-gray-600">
            <ClockIcon className="inline mr-1" />
            Estimated time remaining: {formatDuration(metrics.time_remaining)}
          </div>
        )}
      </CardContent>
    </Card>
  )
}
```

#### 2.3 Training Details Modal

```typescript
// components/training/TrainingDetailsModal.tsx
const TrainingDetailsModal = ({ jobId, isOpen, onClose }: Props) => {
  const [job, setJob] = useState<TrainingJob | null>(null)
  const [metrics, setMetrics] = useState<TrainingMetrics[]>([])
  
  return (
    <Modal isOpen={isOpen} onClose={onClose} size="xl">
      <ModalHeader>
        <h2 className="text-2xl font-bold">Training Job Details</h2>
      </ModalHeader>
      
      <ModalContent>
        <Tabs defaultValue="overview">
          <TabsList>
            <TabsTrigger value="overview">Overview</TabsTrigger>
            <TabsTrigger value="metrics">Metrics</TabsTrigger>
            <TabsTrigger value="config">Configuration</TabsTrigger>
            <TabsTrigger value="logs">Logs</TabsTrigger>
          </TabsList>
          
          <TabsContent value="overview">
            <TrainingOverview job={job} />
          </TabsContent>
          
          <TabsContent value="metrics">
            {/* Real-time Training Curves */}
            <div className="space-y-6">
              <Card>
                <CardHeader>
                  <h3 className="text-lg font-semibold">Loss Curves</h3>
                </CardHeader>
                <CardContent>
                  <LineChart
                    data={metrics}
                    lines={[
                      { key: 'train_loss', label: 'Train Loss', color: '#3b82f6' },
                      { key: 'val_loss', label: 'Val Loss', color: '#ef4444' }
                    ]}
                    xAxis="epoch"
                  />
                </CardContent>
              </Card>
              
              <Card>
                <CardHeader>
                  <h3 className="text-lg font-semibold">Accuracy Curves</h3>
                </CardHeader>
                <CardContent>
                  <LineChart
                    data={metrics}
                    lines={[
                      { key: 'train_accuracy', label: 'Train Accuracy', color: '#3b82f6' },
                      { key: 'val_accuracy', label: 'Val Accuracy', color: '#ef4444' }
                    ]}
                    xAxis="epoch"
                  />
                </CardContent>
              </Card>
              
              <Card>
                <CardHeader>
                  <h3 className="text-lg font-semibold">Learning Rate Schedule</h3>
                </CardHeader>
                <CardContent>
                  <LineChart
                    data={metrics}
                    lines={[
                      { key: 'learning_rate', label: 'Learning Rate', color: '#10b981' }
                    ]}
                    xAxis="epoch"
                  />
                </CardContent>
              </Card>
            </div>
          </TabsContent>
          
          <TabsContent value="config">
            <TrainingConfiguration config={job?.config} />
          </TabsContent>
          
          <TabsContent value="logs">
            <TrainingLogs jobId={jobId} />
          </TabsContent>
        </Tabs>
      </ModalContent>
      
      <ModalFooter>
        {job?.status === 'running' && (
          <button 
            onClick={() => cancelTraining(jobId)}
            className="btn-danger"
          >
            Cancel Training
          </button>
        )}
        <button onClick={onClose} className="btn-secondary">
          Close
        </button>
      </ModalFooter>
    </Modal>
  )
}
```

#### 2.4 Dataset Management Component

```typescript
// components/training/DatasetManagement.tsx
const DatasetManagement = () => {
  const [stats, setStats] = useState<DatasetStats | null>(null)
  const [sources, setSources] = useState<DataSource[]>([])
  
  return (
    <div className="space-y-6">
      {/* Dataset Overview */}
      <Card>
        <CardHeader>
          <h2 className="text-xl font-semibold">Dataset Overview</h2>
        </CardHeader>
        <CardContent>
          <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
            <StatCard 
              title="Total Samples" 
              value={stats?.total_samples.toLocaleString()} 
            />
            <StatCard 
              title="Quality Score" 
              value={`${(stats?.quality_score * 100).toFixed(1)}%`} 
            />
            <StatCard 
              title="Last Updated" 
              value={formatDate(stats?.last_updated)} 
            />
          </div>
        </CardContent>
      </Card>
      
      {/* Samples by Type */}
      <Card>
        <CardHeader>
          <h2 className="text-xl font-semibold">Samples by Error Type</h2>
        </CardHeader>
        <CardContent>
          <BarChart
            data={Object.entries(stats?.samples_by_type || {}).map(([type, count]) => ({
              type,
              count
            }))}
            xKey="type"
            yKey="count"
          />
        </CardContent>
      </Card>
      
      {/* Data Sources */}
      <Card>
        <CardHeader>
          <div className="flex justify-between items-center">
            <h2 className="text-xl font-semibold">Data Sources</h2>
            <button className="btn-primary">
              <RefreshIcon /> Collect New Data
            </button>
          </div>
        </CardHeader>
        <CardContent>
          <DataSourcesTable sources={sources} />
        </CardContent>
      </Card>
    </div>
  )
}
```

#### 2.5 Model Comparison Component

```typescript
// components/training/ModelComparison.tsx
const ModelComparison = () => {
  const [selectedModels, setSelectedModels] = useState<string[]>([])
  const [comparisonData, setComparisonData] = useState<ModelMetrics[]>([])
  
  return (
    <div className="space-y-6">
      {/* Model Selection */}
      <Card>
        <CardHeader>
          <h2 className="text-xl font-semibold">Select Models to Compare</h2>
        </CardHeader>
        <CardContent>
          <ModelSelector 
            selectedModels={selectedModels}
            onSelectionChange={setSelectedModels}
          />
        </CardContent>
      </Card>
      
      {/* Comparison Table */}
      <Card>
        <CardHeader>
          <h2 className="text-xl font-semibold">Performance Comparison</h2>
        </CardHeader>
        <CardContent>
          <table className="w-full">
            <thead>
              <tr>
                <th>Metric</th>
                {selectedModels.map(model => (
                  <th key={model}>{model}</th>
                ))}
              </tr>
            </thead>
            <tbody>
              <tr>
                <td>Accuracy</td>
                {comparisonData.map(data => (
                  <td key={data.model_id}>
                    {(data.accuracy * 100).toFixed(2)}%
                  </td>
                ))}
              </tr>
              <tr>
                <td>False Positive Rate</td>
                {comparisonData.map(data => (
                  <td key={data.model_id}>
                    {(data.fpr * 100).toFixed(2)}%
                  </td>
                ))}
              </tr>
              <tr>
                <td>VRAM Usage</td>
                {comparisonData.map(data => (
                  <td key={data.model_id}>
                    {data.vram_usage_gb.toFixed(2)} GB
                  </td>
                ))}
              </tr>
              <tr>
                <td>Inference Time</td>
                {comparisonData.map(data => (
                  <td key={data.model_id}>
                    {data.inference_time_ms.toFixed(0)} ms
                  </td>
                ))}
              </tr>
            </tbody>
          </table>
        </CardContent>
      </Card>
      
      {/* Radar Chart Comparison */}
      <Card>
        <CardHeader>
          <h2 className="text-xl font-semibold">Visual Comparison</h2>
        </CardHeader>
        <CardContent>
          <RadarChart
            data={comparisonData}
            metrics={['accuracy', 'precision', 'recall', 'f1_score']}
          />
        </CardContent>
      </Card>
    </div>
  )
}
```

### 3. Enhanced Model Configuration Page

```typescript
// pages/ModelConfiguration.tsx (Enhanced)
const ModelConfiguration = () => {
  const [activeTab, setActiveTab] = useState('overview')
  
  return (
    <div className="max-w-7xl mx-auto px-4 py-8">
      <h1 className="text-3xl font-bold mb-8">Model Management</h1>
      
      <Tabs value={activeTab} onValueChange={setActiveTab}>
        <TabsList>
          <TabsTrigger value="overview">Overview</TabsTrigger>
          <TabsTrigger value="training">Training</TabsTrigger>
          <TabsTrigger value="dataset">Dataset</TabsTrigger>
          <TabsTrigger value="comparison">Comparison</TabsTrigger>
          <TabsTrigger value="history">History</TabsTrigger>
        </TabsList>
        
        <TabsContent value="overview">
          <CurrentModelOverview />
        </TabsContent>
        
        <TabsContent value="training">
          <TrainingDashboard />
        </TabsContent>
        
        <TabsContent value="dataset">
          <DatasetManagement />
        </TabsContent>
        
        <TabsContent value="comparison">
          <ModelComparison />
        </TabsContent>
        
        <TabsContent value="history">
          <TrainingHistory />
        </TabsContent>
      </Tabs>
    </div>
  )
}
```

---

## Tóm Tắt Các Tính Năng Cần Bổ Sung

### Backend API (Cần thêm):
1. ✅ POST /api/training/start - Start training job
2. ✅ GET /api/training/jobs - List training jobs
3. ✅ GET /api/training/jobs/{id} - Get job details
4. ✅ POST /api/training/jobs/{id}/cancel - Cancel job
5. ✅ GET /api/training/jobs/{id}/logs - Get training logs
6. ✅ WS /ws/training/{id} - Real-time training progress
7. ✅ GET /api/datasets/stats - Dataset statistics
8. ✅ POST /api/datasets/collect - Start data collection
9. ✅ GET /api/datasets/sources - List data sources

### Frontend Components (Cần thêm):
1. ✅ TrainingDashboard - Main training dashboard
2. ✅ TrainingJobCard - Real-time training job card
3. ✅ TrainingDetailsModal - Detailed training view with charts
4. ✅ DatasetManagement - Dataset overview and management
5. ✅ ModelComparison - Compare multiple models
6. ✅ TrainingHistory - Historical training runs
7. ✅ NewTrainingJobModal - Configure and start new training

### Visualization Components (Cần thêm):
1. ✅ LineChart - Training curves (loss, accuracy)
2. ✅ BarChart - Dataset distribution
3. ✅ RadarChart - Model comparison
4. ✅ Real-time metrics display
5. ✅ Progress indicators with ETA

---

## Kế Hoạch Triển Khai

### Phase 1: Backend API (2-3 ngày)
- Implement training job management service
- Add WebSocket support for training progress
- Create dataset management endpoints

### Phase 2: Frontend Components (3-4 ngày)
- Build TrainingDashboard and related components
- Implement real-time updates via WebSocket
- Add visualization charts

### Phase 3: Integration & Testing (2 ngày)
- Integrate frontend with backend APIs
- Test real-time updates
- Performance testing

### Phase 4: Polish & Documentation (1 ngày)
- UI/UX improvements
- Documentation
- User guide

**Tổng thời gian ước tính: 8-10 ngày**

---

## Kết Luận

Thiết kế hiện tại **CHƯA ĐẦY ĐỦ** để theo dõi toàn bộ quá trình training model. Cần bổ sung:

1. **Real-time training monitoring** với WebSocket
2. **Training job management** (start, stop, monitor)
3. **Dataset management UI**
4. **Model comparison tools**
5. **Training history & visualization**

Đề xuất này cung cấp một giải pháp toàn diện để quản lý và theo dõi quá trình training model từ frontend, giúp người dùng có thể:
- Khởi động và theo dõi training jobs
- Xem metrics real-time
- Quản lý datasets
- So sánh các model versions
- Chọn model tốt nhất dựa trên metrics

**Bạn có muốn tôi bổ sung các tính năng này vào thiết kế không?**
