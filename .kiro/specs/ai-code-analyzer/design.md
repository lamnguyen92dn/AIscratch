# Tài Liệu Thiết Kế - Hệ Thống AI Code Analyzer

## Tổng Quan

Hệ thống AI Code Analyzer là một công cụ phân tích code thông minh được xây dựng từ đầu, sử dụng custom neural network architecture để phát hiện lỗi tiềm ẩn trong code với độ chính xác cao và tỷ lệ dương tính giả thấp. Hệ thống được tối ưu hóa để chạy trên local với VRAM < 8GB và hỗ trợ nhiều ngôn ngữ lập trình.

## Kiến Trúc Hệ Thống

```mermaid
graph TB
    subgraph "Frontend Layer (React + TailwindCSS)"
        UI[Web Interface] --> Dashboard
        UI --> ProjectMgmt[Project Management]
        UI --> ReportView[Report Viewer]
        UI --> Settings
        UI --> ModelConfig[Model Configuration]
    end
    
    subgraph "API Layer"
        API[REST API] --> Auth[Authentication]
        API --> Upload[Upload Handler]
        API --> Analysis[Analysis Controller]
        API --> Report[Report Controller]
    end
    
    subgraph "Input Layer"
        A[Project Loader] --> B[Code Parser]
        B --> C[AST Generator]
    end
    
    subgraph "AI Processing Layer"
        C --> D[Feature Extractor]
        D --> E[Custom Neural Network]
        E --> F[Error Detector]
        F --> G[Severity Classifier]
    end
    
    subgraph "Output Layer"
        G --> H[Report Generator]
        H --> I[Export Service]
    end
    
    subgraph "Learning Layer"
        K[Dataset Manager] --> L[Training Pipeline]
        L --> M[Model Optimizer]
        M --> E
        N[Feedback Collector] --> K
    end
    
    subgraph "Storage Layer"
        O[Model Storage]
        P[Cache Storage]
        Q[Config Storage]
        R[Analysis History DB]
    end
    
    UI --> API
    API --> A
    H --> API
    E -.-> O
    D -.-> P
    G -.-> Q
    H -.-> R
```

### Kiến Trúc Phân Tầng

1. **Frontend Layer (React + TailwindCSS)**: Giao diện người dùng chuyên nghiệp
2. **API Layer**: RESTful API endpoints cho frontend
3. **Input Layer**: Xử lý đầu vào và parsing code
4. **AI Processing Layer**: Core AI logic và phát hiện lỗi
5. **Output Layer**: Tạo báo cáo và export
6. **Learning Layer**: Training và cập nhật model
7. **Storage Layer**: Lưu trữ model, cache, config và history

## Các Thành Phần và Giao Diện

### 0. Frontend Architecture (React + TailwindCSS)

**Chức năng**: Giao diện người dùng chuyên nghiệp với React và TailwindCSS

```typescript
// Frontend Stack
interface FrontendStack {
  framework: 'React 18+',
  styling: 'TailwindCSS 3+',
  stateManagement: 'Redux Toolkit',
  routing: 'React Router v6',
  apiClient: 'Axios',
  charts: 'Recharts',
  notifications: 'React Hot Toast',
  forms: 'React Hook Form + Zod'
}

// Main Application Structure
const App = () => {
  return (
    <Router>
      <Layout>
        <Routes>
          <Route path="/" element={<Dashboard />} />
          <Route path="/projects" element={<ProjectManagement />} />
          <Route path="/analysis/:id" element={<AnalysisReport />} />
          <Route path="/settings" element={<Settings />} />
          <Route path="/model-config" element={<ModelConfiguration />} />
          <Route path="/training" element={<TrainingDashboard />} />
          <Route path="/history" element={<AnalysisHistory />} />
        </Routes>
      </Layout>
    </Router>
  )
}
```

**Core UI Components**:

1. **Dashboard Component**:
```typescript
const Dashboard = () => {
  return (
    <div className="min-h-screen bg-gray-50">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
        {/* Stats Overview */}
        <div className="grid grid-cols-1 md:grid-cols-4 gap-6 mb-8">
          <StatCard title="Total Projects" value={totalProjects} icon={FolderIcon} />
          <StatCard title="Errors Found" value={totalErrors} icon={AlertIcon} />
          <StatCard title="Avg Accuracy" value={`${accuracy}%`} icon={CheckIcon} />
          <StatCard title="FPR" value={`${fpr}%`} icon={ChartIcon} />
        </div>
        
        {/* Quick Actions */}
        <QuickActions />
        
        {/* Recent Analysis */}
        <RecentAnalysisList />
        
        {/* Charts */}
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6 mt-8">
          <ErrorTrendChart />
          <LanguageDistributionChart />
        </div>
      </div>
    </div>
  )
}
```

2. **Project Management Component**:
```typescript
const ProjectManagement = () => {
  const [projects, setProjects] = useState<Project[]>([])
  const [uploadModalOpen, setUploadModalOpen] = useState(false)
  
  return (
    <div className="max-w-7xl mx-auto px-4 py-8">
      {/* Header with Actions */}
      <div className="flex justify-between items-center mb-6">
        <h1 className="text-3xl font-bold text-gray-900">Projects</h1>
        <div className="flex gap-3">
          <button 
            onClick={() => setUploadModalOpen(true)}
            className="bg-blue-600 hover:bg-blue-700 text-white px-4 py-2 rounded-lg flex items-center gap-2"
          >
            <UploadIcon /> Upload Project
          </button>
          <button className="border border-gray-300 px-4 py-2 rounded-lg">
            <FolderIcon /> Select Folder
          </button>
        </div>
      </div>
      
      {/* Filters and Search */}
      <ProjectFilters />
      
      {/* Projects Grid */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
        {projects.map(project => (
          <ProjectCard key={project.id} project={project} />
        ))}
      </div>
      
      {/* Upload Modal */}
      <UploadModal 
        isOpen={uploadModalOpen} 
        onClose={() => setUploadModalOpen(false)} 
      />
    </div>
  )
}
```

3. **Analysis Report Component**:
```typescript
const AnalysisReport = () => {
  const { id } = useParams()
  const { data: report, isLoading } = useAnalysisReport(id)
  
  return (
    <div className="max-w-7xl mx-auto px-4 py-8">
      {/* Report Header */}
      <div className="bg-white rounded-lg shadow-sm p-6 mb-6">
        <div className="flex justify-between items-start">
          <div>
            <h1 className="text-2xl font-bold mb-2">{report.projectName}</h1>
            <div className="flex gap-4 text-sm text-gray-600">
              <span>Analyzed: {formatDate(report.timestamp)}</span>
              <span>Duration: {report.duration}s</span>
              <span>Files: {report.totalFiles}</span>
            </div>
          </div>
          <div className="flex gap-2">
            <button className="btn-secondary">
              <DownloadIcon /> Export PDF
            </button>
            <button className="btn-secondary">
              <ShareIcon /> Share
            </button>
          </div>
        </div>
      </div>
      
      {/* Summary Cards */}
      <div className="grid grid-cols-1 md:grid-cols-4 gap-4 mb-6">
        <SeverityCard severity="critical" count={report.criticalCount} />
        <SeverityCard severity="high" count={report.highCount} />
        <SeverityCard severity="medium" count={report.mediumCount} />
        <SeverityCard severity="low" count={report.lowCount} />
      </div>
      
      {/* Tabs */}
      <Tabs defaultValue="errors">
        <TabsList>
          <TabsTrigger value="errors">Errors ({report.errors.length})</TabsTrigger>
          <TabsTrigger value="metrics">Quality Metrics</TabsTrigger>
          <TabsTrigger value="files">File Analysis</TabsTrigger>
          <TabsTrigger value="timeline">Timeline</TabsTrigger>
        </TabsList>
        
        <TabsContent value="errors">
          <ErrorList errors={report.errors} />
        </TabsContent>
        
        <TabsContent value="metrics">
          <QualityMetrics metrics={report.metrics} />
        </TabsContent>
        
        <TabsContent value="files">
          <FileAnalysis files={report.fileAnalysis} />
        </TabsContent>
        
        <TabsContent value="timeline">
          <AnalysisTimeline events={report.timeline} />
        </TabsContent>
      </Tabs>
    </div>
  )
}
```

4. **Settings Component**:
```typescript
const Settings = () => {
  return (
    <div className="max-w-4xl mx-auto px-4 py-8">
      <h1 className="text-3xl font-bold mb-8">Settings</h1>
      
      <div className="space-y-6">
        {/* General Settings */}
        <SettingsSection title="General">
          <SettingItem 
            label="Default Language"
            description="Primary programming language for analysis"
          >
            <Select options={languages} />
          </SettingItem>
          
          <SettingItem 
            label="Auto-delete Projects"
            description="Automatically delete project data after analysis"
          >
            <Toggle />
          </SettingItem>
        </SettingsSection>
        
        {/* Analysis Settings */}
        <SettingsSection title="Analysis">
          <SettingItem 
            label="Confidence Threshold"
            description="Minimum confidence score to report errors"
          >
            <Slider min={0} max={1} step={0.1} />
          </SettingItem>
          
          <SettingItem 
            label="Max Analysis Time"
            description="Maximum time for analysis (seconds)"
          >
            <Input type="number" />
          </SettingItem>
        </SettingsSection>
        
        {/* Performance Settings */}
        <SettingsSection title="Performance">
          <SettingItem 
            label="Use GPU"
            description="Enable GPU acceleration if available"
          >
            <Toggle />
          </SettingItem>
          
          <SettingItem 
            label="Max VRAM Usage"
            description="Maximum VRAM to use (GB)"
          >
            <Input type="number" max={8} />
          </SettingItem>
        </SettingsSection>
        
        {/* Privacy Settings */}
        <SettingsSection title="Privacy & Security">
          <SettingItem 
            label="Offline Mode"
            description="Run completely offline without external connections"
          >
            <Toggle />
          </SettingItem>
          
          <SettingItem 
            label="Encrypt Data"
            description="Encrypt all code data during processing"
          >
            <Toggle defaultChecked />
          </SettingItem>
        </SettingsSection>
      </div>
    </div>
  )
}
```

5. **Model Configuration Component**:
```typescript
const ModelConfiguration = () => {
  return (
    <div className="max-w-6xl mx-auto px-4 py-8">
      <h1 className="text-3xl font-bold mb-8">Model Configuration</h1>
      
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Model Info */}
        <div className="lg:col-span-2 space-y-6">
          <Card>
            <CardHeader>
              <h2 className="text-xl font-semibold">Current Model</h2>
            </CardHeader>
            <CardContent>
              <ModelInfo model={currentModel} />
              <div className="mt-4 flex gap-3">
                <button className="btn-primary">Update Model</button>
                <button className="btn-secondary">Rollback</button>
              </div>
            </CardContent>
          </Card>
          
          <Card>
            <CardHeader>
              <h2 className="text-xl font-semibold">Training Configuration</h2>
            </CardHeader>
            <CardContent>
              <TrainingConfigForm />
            </CardContent>
          </Card>
          
          <Card>
            <CardHeader>
              <h2 className="text-xl font-semibold">Performance Metrics</h2>
            </CardHeader>
            <CardContent>
              <PerformanceMetricsChart />
            </CardContent>
          </Card>
        </div>
        
        {/* Model History */}
        <div>
          <Card>
            <CardHeader>
              <h2 className="text-xl font-semibold">Version History</h2>
            </CardHeader>
            <CardContent>
              <ModelVersionList versions={modelVersions} />
            </CardContent>
          </Card>
        </div>
      </div>
    </div>
  )
}
```

6. **Analysis History Component**:
```typescript
const AnalysisHistory = () => {
  const [history, setHistory] = useState<AnalysisRecord[]>([])
  const [filters, setFilters] = useState<HistoryFilters>({})
  
  return (
    <div className="max-w-7xl mx-auto px-4 py-8">
      <div className="flex justify-between items-center mb-6">
        <h1 className="text-3xl font-bold">Analysis History</h1>
        <button className="btn-secondary">
          <FilterIcon /> Filters
        </button>
      </div>
      
      {/* Timeline View */}
      <div className="bg-white rounded-lg shadow-sm p-6">
        <div className="space-y-4">
          {history.map(record => (
            <HistoryItem key={record.id} record={record} />
          ))}
        </div>
      </div>
      
      {/* Pagination */}
      <Pagination />
    </div>
  )
}
```

7. **Training Dashboard Component** (NEW):
```typescript
const TrainingDashboard = () => {
  const [activeJobs, setActiveJobs] = useState<TrainingJob[]>([])
  const [selectedJob, setSelectedJob] = useState<string | null>(null)
  const [showNewJobModal, setShowNewJobModal] = useState(false)
  
  return (
    <div className="max-w-7xl mx-auto px-4 py-8">
      <div className="flex justify-between items-center mb-6">
        <h1 className="text-3xl font-bold">Model Training</h1>
        <button 
          onClick={() => setShowNewJobModal(true)}
          className="bg-blue-600 hover:bg-blue-700 text-white px-4 py-2 rounded-lg flex items-center gap-2"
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
      
      {/* Training Details Modal */}
      {selectedJob && (
        <TrainingDetailsModal
          jobId={selectedJob}
          isOpen={!!selectedJob}
          onClose={() => setSelectedJob(null)}
        />
      )}
    </div>
  )
}
```

8. **Training Job Card Component** (NEW):
```typescript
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

9. **Training Details Modal Component** (NEW):
```typescript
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

10. **Dataset Management Component** (NEW):
```typescript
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

11. **Model Comparison Component** (NEW):
```typescript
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

**Shared UI Components Library**:

```typescript
// components/ui/Button.tsx
export const Button = ({ variant = 'primary', children, ...props }) => {
  const baseStyles = "px-4 py-2 rounded-lg font-medium transition-colors"
  const variants = {
    primary: "bg-blue-600 hover:bg-blue-700 text-white",
    secondary: "bg-gray-200 hover:bg-gray-300 text-gray-900",
    danger: "bg-red-600 hover:bg-red-700 text-white"
  }
  
  return (
    <button className={`${baseStyles} ${variants[variant]}`} {...props}>
      {children}
    </button>
  )
}

// components/ui/Card.tsx
export const Card = ({ children, className = '' }) => (
  <div className={`bg-white rounded-lg shadow-sm ${className}`}>
    {children}
  </div>
)

// components/ui/Badge.tsx
export const Badge = ({ severity, children }) => {
  const colors = {
    critical: 'bg-red-100 text-red-800',
    high: 'bg-orange-100 text-orange-800',
    medium: 'bg-yellow-100 text-yellow-800',
    low: 'bg-blue-100 text-blue-800'
  }
  
  return (
    <span className={`px-2 py-1 rounded-full text-xs font-medium ${colors[severity]}`}>
      {children}
    </span>
  )
}

// components/ui/ProgressBar.tsx
export const ProgressBar = ({ progress, label }) => (
  <div className="w-full">
    <div className="flex justify-between mb-1">
      <span className="text-sm font-medium">{label}</span>
      <span className="text-sm text-gray-600">{progress}%</span>
    </div>
    <div className="w-full bg-gray-200 rounded-full h-2">
      <div 
        className="bg-blue-600 h-2 rounded-full transition-all duration-300"
        style={{ width: `${progress}%` }}
      />
    </div>
  </div>
)
```

### 1. Project Loader

**Chức năng**: Tải và xử lý dự án đầu vào

```python
class ProjectLoader:
    def load_zip_project(self, zip_path: str) -> ProjectStructure
    def load_folder_project(self, folder_path: str) -> ProjectStructure
    def validate_project_size(self, project: ProjectStructure) -> bool
    def filter_code_files(self, files: List[str]) -> List[str]
```

**Giao diện**:
- Input: ZIP file hoặc folder path
- Output: ProjectStructure object chứa metadata và file list

### 2. Code Parser

**Chức năng**: Phân tích cú pháp code và tạo AST

```python
class CodeParser:
    def __init__(self):
        self.language_parsers = {
            'python': PythonParser(),
            'javascript': JavaScriptParser(),
            'java': JavaParser(),
            # ... 10+ languages
        }
    
    def parse_file(self, file_path: str, language: str) -> AST
    def extract_features(self, ast: AST) -> FeatureVector
    def detect_language(self, file_path: str) -> str
```

**Supported Languages**:
- Python, JavaScript, TypeScript, Java, C++, C#, Go, Rust, PHP, Ruby
- Extensible architecture để thêm ngôn ngữ mới

### 3. Custom Neural Network Architecture

**Thiết kế**: Hybrid architecture kết hợp Graph Neural Network và Transformer

```python
class CodeAnalyzerNetwork(nn.Module):
    def __init__(self, config: ModelConfig):
        super().__init__()
        self.embedding_dim = 256
        self.hidden_dim = 512
        
        # Graph Neural Network cho AST structure
        self.gnn_layers = nn.ModuleList([
            GraphConvLayer(self.embedding_dim, self.hidden_dim)
            for _ in range(4)
        ])
        
        # Transformer cho sequence modeling
        self.transformer = nn.TransformerEncoder(
            nn.TransformerEncoderLayer(
                d_model=self.hidden_dim,
                nhead=8,
                dim_feedforward=1024,
                dropout=0.1
            ),
            num_layers=6
        )
        
        # Classification heads
        self.error_classifier = nn.Linear(self.hidden_dim, num_error_types)
        self.severity_classifier = nn.Linear(self.hidden_dim, 4)  # Critical, High, Medium, Low
        
    def forward(self, ast_graph, code_sequence):
        # Process AST structure
        graph_features = self.process_graph(ast_graph)
        
        # Process code sequence
        seq_features = self.transformer(code_sequence)
        
        # Combine features
        combined = self.combine_features(graph_features, seq_features)
        
        # Predictions
        error_logits = self.error_classifier(combined)
        severity_logits = self.severity_classifier(combined)
        
        return error_logits, severity_logits
```

**Memory Optimization Techniques**:
- **Gradient Checkpointing**: Giảm memory usage trong training
- **Mixed Precision**: Sử dụng FP16 để giảm VRAM
- **Model Sharding**: Chia model thành chunks nhỏ
- **Dynamic Batching**: Điều chỉnh batch size theo available memory

### 4. Error Detector (Hybrid Approach)

**Chức năng**: Phát hiện và phân loại lỗi với hybrid approach

**Thiết kế Hybrid**: Kết hợp rule-based và AI-based detection

```python
class HybridErrorDetector:
    def __init__(self, model: CodeAnalyzerNetwork):
        self.ai_model = model
        
        # Rule-based detectors cho các vấn đề có thể detect chính xác 100%
        self.rule_based_detectors = {
            'syntax_error': CompilerBasedDetector(),  # 100% accuracy
            'type_error': StaticTypeChecker(),  # 100% accuracy for typed languages
            'undefined_variable': ScopeAnalyzer(),  # 100% accuracy
            'import_error': ImportResolver()  # 100% accuracy
        }
        
        # AI-based detectors cho các vấn đề phức tạp
        self.ai_based_detectors = {
            'semantic_error': AISemanticDetector(self.ai_model),
            'security_vulnerability': AISecurityDetector(self.ai_model),
            'performance_issue': AIPerformanceDetector(self.ai_model),
            'code_smell': AICodeSmellDetector(self.ai_model),
            'logic_error': AILogicDetector(self.ai_model)
        }
        
        self.confidence_threshold = 0.5
    
    def detect_errors(self, ast: AST, code: str, language: str) -> List[DetectedError]:
        """Detect errors using hybrid approach"""
        all_errors = []
        
        # Phase 1: Rule-based detection (100% accuracy, fast)
        logger.info("Running rule-based detection...")
        for detector_name, detector in self.rule_based_detectors.items():
            try:
                errors = detector.detect(ast, code, language)
                for error in errors:
                    error.confidence = 1.0  # 100% confidence
                    error.detection_method = 'rule_based'
                all_errors.extend(errors)
            except Exception as e:
                logger.error(f"Rule-based detector {detector_name} failed: {e}")
        
        # Phase 2: AI-based detection (for complex issues)
        logger.info("Running AI-based detection...")
        for detector_name, detector in self.ai_based_detectors.items():
            try:
                errors = detector.detect(ast, code, language)
                # Filter by confidence threshold
                filtered_errors = [e for e in errors if e.confidence >= self.confidence_threshold]
                for error in filtered_errors:
                    error.detection_method = 'ai_based'
                all_errors.extend(filtered_errors)
            except Exception as e:
                logger.error(f"AI-based detector {detector_name} failed: {e}")
        
        # Deduplicate and merge
        deduplicated_errors = self.deduplicate_errors(all_errors)
        
        return deduplicated_errors
    
    def deduplicate_errors(self, errors: List[DetectedError]) -> List[DetectedError]:
        """Remove duplicate errors from different detectors"""
        unique_errors = {}
        
        for error in errors:
            key = (error.location.file_path, error.location.line_start, error.type)
            
            if key not in unique_errors:
                unique_errors[key] = error
            else:
                # Keep the one with higher confidence
                if error.confidence > unique_errors[key].confidence:
                    unique_errors[key] = error
        
        return list(unique_errors.values())

class CompilerBasedDetector:
    """Use native compiler/parser for 100% accurate syntax detection"""
    
    def __init__(self):
        self.parsers = {
            'python': PythonCompilerDetector(),
            'javascript': JavaScriptParserDetector(),
            'typescript': TypeScriptCompilerDetector(),
            'java': JavaCompilerDetector(),
            'cpp': ClangDetector(),
            'csharp': RoslynDetector(),
            'go': GoCompilerDetector(),
            'rust': RustCompilerDetector()
        }
    
    def detect(self, ast: AST, code: str, language: str) -> List[DetectedError]:
        """Detect syntax errors using native compiler/parser"""
        if language not in self.parsers:
            return []
        
        parser = self.parsers[language]
        return parser.parse_and_detect_errors(code)

class PythonCompilerDetector:
    """Use Python's ast module for syntax detection"""
    
    def parse_and_detect_errors(self, code: str) -> List[DetectedError]:
        errors = []
        
        try:
            # Try to compile the code
            compile(code, '<string>', 'exec')
        except SyntaxError as e:
            errors.append(DetectedError(
                id=str(uuid.uuid4()),
                type=ErrorType.SYNTAX_ERROR,
                severity=Severity.CRITICAL,
                confidence=1.0,  # 100% confidence
                location=CodeLocation(
                    file_path='<string>',
                    line_start=e.lineno,
                    line_end=e.lineno,
                    column_start=e.offset or 0,
                    column_end=e.offset or 0
                ),
                message=f"Syntax Error: {e.msg}",
                explanation=f"Python compiler detected a syntax error at line {e.lineno}",
                suggestion=self.suggest_fix(e)
            ))
        
        return errors

class TypeScriptCompilerDetector:
    """Use TypeScript compiler API for type checking"""
    
    def parse_and_detect_errors(self, code: str) -> List[DetectedError]:
        # Use TypeScript compiler API
        # This gives 100% accurate type errors
        pass

class StaticTypeChecker:
    """Use static type checkers like mypy, pyright"""
    
    def detect(self, ast: AST, code: str, language: str) -> List[DetectedError]:
        if language == 'python':
            return self.run_mypy(code)
        elif language == 'typescript':
            return self.run_tsc(code)
        return []
```

**Error Types với Detection Method và Expected Accuracy**:

| Error Type | Detection Method | Accuracy | Speed |
|------------|-----------------|----------|-------|
| **Syntax Errors** | Compiler/Parser (rule-based) | 100% | Very Fast |
| **Type Errors** | Static Type Checker (rule-based) | 100% | Fast |
| **Undefined Variables** | Scope Analyzer (rule-based) | 100% | Fast |
| **Import Errors** | Import Resolver (rule-based) | 100% | Fast |
| **Semantic Errors** | AI-based | >90% | Medium |
| **Security Vulnerabilities** | AI + Static Analysis | >90% | Medium |
| **Performance Issues** | AI + Profiling | 70-80% | Slow |
| **Code Smells** | AI + Metrics | 60-70% | Fast |
| **Logic Errors** | AI-based | 50-60% | Slow |

**Rationale**:
- **Rule-based cho deterministic problems**: Syntax, types, scopes - có thể detect chính xác 100% với chi phí thấp
- **AI-based cho complex problems**: Semantic errors, security patterns, performance issues - cần context understanding
- **Hybrid approach**: Tận dụng điểm mạnh của cả hai

### 5. Severity Classifier

**Chức năng**: Phân loại mức độ nghiêm trọng với tiêu chí định lượng

```python
class SeverityClassifier:
    def __init__(self):
        self.rules = {
            'critical': [
                lambda error: error.type in ['null_pointer', 'buffer_overflow', 'infinite_loop'],
                lambda error: error.type in ['sql_injection', 'xss', 'hardcoded_credentials']
            ],
            'high': [
                lambda error: error.complexity > 'O(n^2)' and error.in_main_loop,
                lambda error: error.type == 'memory_leak'
            ],
            'medium': [
                lambda error: error.cyclomatic_complexity > 15,
                lambda error: error.function_length > 50
            ],
            'low': [
                lambda error: error.type in ['naming_convention', 'formatting']
            ]
        }
    
    def classify_severity(self, error: DetectedError) -> Severity:
        for severity, rules in self.rules.items():
            if any(rule(error) for rule in rules):
                return Severity(severity)
        return Severity.LOW
```

## Mô Hình Dữ Liệu

### Core Data Models

```python
@dataclass
class ProjectStructure:
    name: str
    files: List[CodeFile]
    languages: Set[str]
    size_mb: float
    metadata: Dict[str, Any]

@dataclass
class CodeFile:
    path: str
    language: str
    content: str
    ast: Optional[AST]
    features: Optional[FeatureVector]

@dataclass
class DetectedError:
    id: str
    type: ErrorType
    severity: Severity
    confidence: float
    location: CodeLocation
    message: str
    explanation: str
    suggestion: Optional[str]
    
@dataclass
class CodeLocation:
    file_path: str
    line_start: int
    line_end: int
    column_start: int
    column_end: int

@dataclass
class AnalysisReport:
    project_id: str
    timestamp: datetime
    summary: ReportSummary
    errors: List[DetectedError]
    metrics: QualityMetrics
    false_positive_estimate: float

@dataclass
class QualityMetrics:
    total_lines: int
    total_files: int
    error_density: float  # errors per 1000 lines
    complexity_score: float
    maintainability_index: float
```

### Training Data Models

```python
@dataclass
class TrainingExample:
    code_snippet: str
    ast: AST
    ground_truth_errors: List[GroundTruthError]
    metadata: Dict[str, Any]

@dataclass
class GroundTruthError:
    type: ErrorType
    severity: Severity
    location: CodeLocation
    verified_by: List[str]  # static analysis tools that confirmed this error
    confidence: float
```

## Thuật Toán Training và Optimization (Cải Tiến)

### Advanced Training Pipeline

```python
class AdvancedTrainingPipeline:
    def __init__(self, config: TrainingConfig):
        self.config = config
        self.model = CodeAnalyzerNetwork(config.model_config)
        
        # Advanced optimizer với weight decay
        self.optimizer = torch.optim.AdamW(
            self.model.parameters(),
            lr=config.learning_rate,
            weight_decay=0.01,
            betas=(0.9, 0.999)
        )
        
        # Learning rate scheduler với warmup
        self.scheduler = self.create_scheduler_with_warmup()
        
        # Loss function với class weighting
        self.criterion = self.create_weighted_loss()
        
        # Early stopping với patience
        self.early_stopping = EarlyStopping(patience=10, min_delta=0.001)
        
    def create_scheduler_with_warmup(self):
        """Create learning rate scheduler with warmup period"""
        warmup_steps = self.config.epochs // 10  # 10% warmup
        
        def lr_lambda(epoch):
            if epoch < warmup_steps:
                # Linear warmup
                return epoch / warmup_steps
            else:
                # Cosine annealing
                progress = (epoch - warmup_steps) / (self.config.epochs - warmup_steps)
                return 0.5 * (1 + math.cos(math.pi * progress))
        
        return torch.optim.lr_scheduler.LambdaLR(self.optimizer, lr_lambda)
    
    def create_weighted_loss(self):
        """Create loss function with class weighting for imbalanced data"""
        # Calculate class weights based on frequency
        class_counts = self.calculate_class_distribution()
        class_weights = 1.0 / torch.sqrt(torch.tensor(class_counts))
        class_weights = class_weights / class_weights.sum()
        
        return nn.CrossEntropyLoss(weight=class_weights)
    
    def train(self, dataset: CodeDataset):
        """Advanced training with multiple techniques"""
        # Data validation
        self.validate_dataset_quality(dataset)
        
        # Stratified split để đảm bảo distribution
        train_data, val_data, test_data = self.stratified_split(dataset, [0.7, 0.15, 0.15])
        
        # Data augmentation pipeline
        train_data = self.apply_augmentation(train_data)
        
        # Training loop với advanced techniques
        best_val_loss = float('inf')
        best_val_accuracy = 0.0
        
        for epoch in range(self.config.epochs):
            # Training phase
            train_metrics = self.train_epoch(train_data, epoch)
            
            # Validation phase
            val_metrics = self.validate_epoch(val_data, epoch)
            
            # Learning rate scheduling
            self.scheduler.step()
            
            # Model checkpointing
            if val_metrics['accuracy'] > best_val_accuracy:
                best_val_accuracy = val_metrics['accuracy']
                self.save_checkpoint('best_accuracy')
            
            if val_metrics['loss'] < best_val_loss:
                best_val_loss = val_metrics['loss']
                self.save_checkpoint('best_loss')
            
            # Early stopping check
            if self.early_stopping.should_stop(val_metrics['loss']):
                logger.info(f"Early stopping triggered at epoch {epoch}")
                break
            
            # Log metrics
            self.log_metrics(epoch, train_metrics, val_metrics)
        
        # Load best model
        self.load_checkpoint('best_accuracy')
        
        # Final evaluation on test set
        test_metrics = self.evaluate(test_data)
        
        # Verify performance thresholds
        self.verify_performance_requirements(test_metrics)
        
        return test_metrics
    
    def train_epoch(self, train_data, epoch):
        """Training epoch with gradient accumulation and mixed precision"""
        self.model.train()
        total_loss = 0
        correct = 0
        total = 0
        
        # Mixed precision training
        scaler = torch.cuda.amp.GradScaler()
        
        # Gradient accumulation
        accumulation_steps = 4
        
        for batch_idx, batch in enumerate(train_data):
            with torch.cuda.amp.autocast():
                outputs = self.model(batch['ast'], batch['code'])
                loss = self.criterion(outputs, batch['labels']) / accumulation_steps
            
            # Backward pass với gradient scaling
            scaler.scale(loss).backward()
            
            # Gradient accumulation
            if (batch_idx + 1) % accumulation_steps == 0:
                # Gradient clipping
                scaler.unscale_(self.optimizer)
                torch.nn.utils.clip_grad_norm_(self.model.parameters(), max_norm=1.0)
                
                # Optimizer step
                scaler.step(self.optimizer)
                scaler.update()
                self.optimizer.zero_grad()
            
            # Metrics
            total_loss += loss.item() * accumulation_steps
            predictions = outputs.argmax(dim=1)
            correct += (predictions == batch['labels']).sum().item()
            total += batch['labels'].size(0)
        
        return {
            'loss': total_loss / len(train_data),
            'accuracy': correct / total
        }
    
    def verify_performance_requirements(self, test_metrics):
        """Verify model meets performance requirements"""
        requirements = {
            'syntax_error_accuracy': 0.95,
            'semantic_error_accuracy': 0.90,
            'security_vulnerability_accuracy': 0.90,
            'overall_fpr': 0.25
        }
        
        for metric, threshold in requirements.items():
            if test_metrics[metric] < threshold:
                raise PerformanceRequirementError(
                    f"{metric} = {test_metrics[metric]:.3f} < {threshold}"
                )
        
        logger.info("All performance requirements met!")
        return True
```

### Curriculum Learning Strategy

```python
class CurriculumLearning:
    """Train model progressively from easy to hard examples"""
    
    def __init__(self, model, dataset):
        self.model = model
        self.dataset = dataset
        self.difficulty_levels = self.compute_difficulty_levels()
    
    def compute_difficulty_levels(self):
        """Compute difficulty score for each example"""
        difficulties = []
        
        for example in self.dataset:
            # Difficulty factors
            code_length = len(example.code_snippet)
            ast_complexity = self.compute_ast_complexity(example.ast)
            error_rarity = self.compute_error_rarity(example.errors)
            
            # Combined difficulty score
            difficulty = (
                0.3 * normalize(code_length) +
                0.4 * normalize(ast_complexity) +
                0.3 * normalize(error_rarity)
            )
            
            difficulties.append(difficulty)
        
        return difficulties
    
    def train_with_curriculum(self, epochs_per_stage=10):
        """Train with curriculum learning"""
        # Sort examples by difficulty
        sorted_indices = np.argsort(self.difficulty_levels)
        
        # Progressive training stages
        stages = [
            (0.0, 0.3),  # Easy examples (30%)
            (0.0, 0.6),  # Easy + Medium (60%)
            (0.0, 1.0)   # All examples
        ]
        
        for stage_idx, (start, end) in enumerate(stages):
            logger.info(f"Training stage {stage_idx + 1}: {start:.0%} - {end:.0%} difficulty")
            
            # Select examples for this stage
            start_idx = int(start * len(sorted_indices))
            end_idx = int(end * len(sorted_indices))
            stage_indices = sorted_indices[start_idx:end_idx]
            stage_data = self.dataset.subset(stage_indices)
            
            # Train on this stage
            self.train_stage(stage_data, epochs_per_stage)
```

### Transfer Learning và Fine-tuning

```python
class TransferLearningPipeline:
    """Leverage pre-trained code models for better initialization"""
    
    def __init__(self):
        # Pre-trained models to consider
        self.pretrained_models = {
            'codebert': 'microsoft/codebert-base',
            'graphcodebert': 'microsoft/graphcodebert-base',
            'codet5': 'Salesforce/codet5-base'
        }
    
    def initialize_from_pretrained(self, model_name='codebert'):
        """Initialize model with pre-trained weights"""
        pretrained = AutoModel.from_pretrained(self.pretrained_models[model_name])
        
        # Transfer encoder weights
        self.model.encoder.load_state_dict(pretrained.encoder.state_dict())
        
        # Freeze encoder initially
        for param in self.model.encoder.parameters():
            param.requires_grad = False
        
        logger.info(f"Initialized from {model_name}")
    
    def progressive_unfreezing(self, epochs_per_layer=5):
        """Progressively unfreeze layers during training"""
        layers = list(self.model.encoder.children())
        
        for layer_idx in range(len(layers) - 1, -1, -1):
            # Unfreeze this layer
            for param in layers[layer_idx].parameters():
                param.requires_grad = True
            
            logger.info(f"Unfroze layer {layer_idx}")
            
            # Train for a few epochs
            self.train_epochs(epochs_per_layer)
```

### Model Optimization Techniques

1. **Quantization**: Chuyển từ FP32 sang INT8 để giảm memory
2. **Pruning**: Loại bỏ weights không quan trọng
3. **Knowledge Distillation**: Train model nhỏ từ model lớn
4. **Dynamic Inference**: Điều chỉnh model size theo input complexity

```python
class ModelOptimizer:
    def optimize_for_inference(self, model: CodeAnalyzerNetwork) -> OptimizedModel:
        # Quantization
        quantized_model = torch.quantization.quantize_dynamic(
            model, {nn.Linear}, dtype=torch.qint8
        )
        
        # Pruning
        pruned_model = self.apply_structured_pruning(quantized_model, sparsity=0.3)
        
        # ONNX conversion for faster inference
        onnx_model = self.convert_to_onnx(pruned_model)
        
        return OptimizedModel(onnx_model)
```

## Dataset Management và Quality Assurance

### Dataset Collection Strategy

**Nguồn Dữ Liệu Ổn Định và Liên Tục**:

```python
class DatasetManager:
    def __init__(self):
        self.target_size = 100_000  # minimum samples
        self.quality_threshold = 0.85
        
        # Primary Data Sources - Ổn định và có thể cập nhật liên tục
        self.data_sources = {
            # 1. Open Source Repositories (GitHub, GitLab)
            'github': GitHubDataSource(
                api_key=os.getenv('GITHUB_TOKEN'),
                repositories=[
                    'popular_repos',  # Top 1000 repos by stars
                    'security_fixes',  # Repos with security patches
                    'bug_fixes'  # Repos with bug fix commits
                ],
                update_frequency='daily'
            ),
            
            # 2. Code Contest Platforms
            'competitive_programming': CompetitiveProgrammingSource(
                platforms=['leetcode', 'codeforces', 'hackerrank'],
                include_solutions=True,
                include_test_cases=True
            ),
            
            # 3. Static Analysis Tool Reports
            'static_analysis': StaticAnalysisSource(
                tools=['sonarqube', 'eslint', 'pylint', 'bandit'],
                scan_frequency='weekly',
                min_confidence=0.9
            ),
            
            # 4. CVE Database (Common Vulnerabilities and Exposures)
            'cve_database': CVEDataSource(
                api_url='https://cve.mitre.org/data/downloads/',
                update_frequency='daily',
                include_code_samples=True
            ),
            
            # 5. Academic Datasets
            'academic': AcademicDataSource(
                datasets=[
                    'Defects4J',  # Java bugs dataset
                    'CodeXGLUE',  # Code understanding dataset
                    'BigCloneBench',  # Code clone detection
                    'Devign'  # Vulnerability detection dataset
                ]
            ),
            
            # 6. Bug Tracking Systems
            'bug_trackers': BugTrackerSource(
                systems=['jira', 'bugzilla', 'github_issues'],
                filter_by_labels=['bug', 'security', 'performance'],
                include_patches=True
            ),
            
            # 7. Code Review Comments
            'code_reviews': CodeReviewSource(
                platforms=['github_pr', 'gerrit', 'phabricator'],
                extract_patterns=True
            )
        }
    
    def collect_dataset(self) -> CodeDataset:
        """Collect data from all sources with quality validation"""
        all_data = []
        
        # Collect from each source
        for source_name, source in self.data_sources.items():
            try:
                logger.info(f"Collecting data from {source_name}")
                source_data = source.collect()
                validated_data = self.validate_source_data(source_data, source_name)
                all_data.extend(validated_data)
                logger.info(f"Collected {len(validated_data)} samples from {source_name}")
            except Exception as e:
                logger.error(f"Failed to collect from {source_name}: {e}")
                continue
        
        # Generate synthetic data to balance
        synthetic_data = self.generate_synthetic_data(all_data, ratio=3.0)
        all_data.extend(synthetic_data)
        
        # Final validation and balancing
        balanced_data = self.balance_error_types(all_data)
        
        return CodeDataset(balanced_data)
    
    def setup_continuous_updates(self):
        """Setup automated data collection pipeline"""
        scheduler = BackgroundScheduler()
        
        # Daily updates from GitHub and CVE
        scheduler.add_job(
            self.update_from_github,
            trigger='cron',
            hour=2,  # 2 AM daily
            id='github_update'
        )
        
        # Weekly static analysis scans
        scheduler.add_job(
            self.update_from_static_analysis,
            trigger='cron',
            day_of_week='sun',
            hour=3,
            id='static_analysis_update'
        )
        
        # Monthly academic dataset refresh
        scheduler.add_job(
            self.update_academic_datasets,
            trigger='cron',
            day=1,
            hour=4,
            id='academic_update'
        )
        
        scheduler.start()
        logger.info("Continuous data update pipeline started")
```

### Data Source Details

**1. GitHub Repository Mining**:
```python
class GitHubDataSource:
    def collect(self):
        """Mine GitHub for code samples with known issues"""
        samples = []
        
        # Collect from commit history
        for repo in self.repositories:
            # Find commits that fix bugs/security issues
            bug_fix_commits = self.find_bug_fix_commits(repo)
            
            for commit in bug_fix_commits:
                # Extract before/after code
                before_code = commit.parent.get_file_content()
                after_code = commit.get_file_content()
                
                # Label the error in before_code
                error_location = self.diff_analysis(before_code, after_code)
                
                samples.append(TrainingExample(
                    code_snippet=before_code,
                    ground_truth_errors=[error_location],
                    metadata={'source': 'github', 'repo': repo, 'commit': commit.sha}
                ))
        
        return samples
```

**2. CVE Database Integration**:
```python
class CVEDataSource:
    def collect(self):
        """Collect vulnerability examples from CVE database"""
        samples = []
        
        # Download latest CVE data
        cve_data = self.download_cve_data()
        
        for cve in cve_data:
            if cve.has_code_sample:
                samples.append(TrainingExample(
                    code_snippet=cve.vulnerable_code,
                    ground_truth_errors=[{
                        'type': 'security_vulnerability',
                        'severity': 'critical',
                        'cve_id': cve.id,
                        'description': cve.description
                    }],
                    metadata={'source': 'cve', 'cve_id': cve.id}
                ))
        
        return samples
```

**3. Static Analysis Tool Integration**:
```python
class StaticAnalysisSource:
    def collect(self):
        """Run static analysis tools and collect results"""
        samples = []
        
        # Scan open source projects
        for project in self.get_projects_to_scan():
            for tool in self.tools:
                results = tool.scan(project)
                
                for finding in results:
                    if finding.confidence >= self.min_confidence:
                        samples.append(TrainingExample(
                            code_snippet=finding.code_snippet,
                            ground_truth_errors=[finding.to_error()],
                            metadata={
                                'source': 'static_analysis',
                                'tool': tool.name,
                                'confidence': finding.confidence
                            }
                        ))
        
        return samples
```
    
    def validate_data_quality(self, data: List[TrainingExample]) -> List[TrainingExample]:
        validated = []
        for example in data:
            # Verify with multiple static analysis tools
            tool_agreements = self.verify_with_tools(example)
            if tool_agreements >= 0.9:  # 90% agreement threshold
                validated.append(example)
        
        # Human expert review on 5% sample
        sample_size = int(len(validated) * 0.05)
        expert_reviewed = self.expert_review(random.sample(validated, sample_size))
        
        if expert_reviewed.inter_annotator_agreement < self.quality_threshold:
            raise DataQualityError("Dataset quality below threshold")
            
        return validated
```

### Synthetic Data Generation

```python
class SyntheticDataGenerator:
    def __init__(self):
        self.augmentation_techniques = [
            'variable_renaming',
            'code_reordering', 
            'comment_modification',
            'whitespace_variation',
            'equivalent_transformation'
        ]
    
    def generate_synthetic_examples(self, base_examples: List[TrainingExample], ratio: float) -> List[TrainingExample]:
        synthetic_examples = []
        target_count = int(len(base_examples) * ratio)
        
        for _ in range(target_count):
            base_example = random.choice(base_examples)
            
            # Apply random augmentation
            technique = random.choice(self.augmentation_techniques)
            augmented = self.apply_augmentation(base_example, technique)
            
            # Verify semantic preservation
            if self.verify_semantic_equivalence(base_example, augmented):
                synthetic_examples.append(augmented)
                
        return synthetic_examples
    
    def verify_semantic_equivalence(self, original: TrainingExample, augmented: TrainingExample) -> bool:
        # Use compiler/interpreter to verify code still works
        try:
            original_ast = ast.parse(original.code_snippet)
            augmented_ast = ast.parse(augmented.code_snippet)
            return self.compare_ast_semantics(original_ast, augmented_ast)
        except SyntaxError:
            return False
```

## Error Handling và Fault Tolerance

### Graceful Degradation Strategy

```python
class FaultTolerantAnalyzer:
    def __init__(self):
        self.fallback_analyzers = [
            StaticAnalysisDetector(),  # Rule-based fallback
            SimplePatternMatcher(),    # Regex-based fallback
            BasicSyntaxChecker()       # Minimal fallback
        ]
    
    def analyze_with_fallback(self, code: str) -> AnalysisResult:
        try:
            # Primary AI analysis
            return self.ai_analyzer.analyze(code)
        except (OutOfMemoryError, ModelLoadError) as e:
            logger.warning(f"AI analysis failed: {e}, falling back to static analysis")
            return self.fallback_analyzers[0].analyze(code)
        except Exception as e:
            logger.error(f"Static analysis failed: {e}, using pattern matching")
            return self.fallback_analyzers[1].analyze(code)
```

### Memory Management

```python
class MemoryManager:
    def __init__(self, max_vram_gb: float = 8.0):
        self.max_vram = max_vram_gb * 1024 * 1024 * 1024  # Convert to bytes
        self.current_usage = 0
        
    def check_memory_availability(self, required_memory: int) -> bool:
        available = self.max_vram - self.current_usage
        return available >= required_memory
    
    def optimize_batch_size(self, base_batch_size: int) -> int:
        memory_per_sample = self.estimate_memory_per_sample()
        max_batch_size = int(self.max_vram * 0.8 / memory_per_sample)  # Use 80% of available VRAM
        return min(base_batch_size, max_batch_size)
    
    @contextmanager
    def memory_context(self, operation_name: str):
        initial_memory = self.get_current_memory_usage()
        try:
            yield
        finally:
            final_memory = self.get_current_memory_usage()
            logger.info(f"{operation_name} used {final_memory - initial_memory} MB")
            self.cleanup_unused_memory()
```

## Testing Strategy

### Dual Testing Approach

Hệ thống sử dụng kết hợp **unit tests** và **property-based tests** để đảm bảo độ tin cậy:

**Unit Tests**: 
- Test các component riêng lẻ với input/output cụ thể
- Test edge cases và error conditions
- Test integration giữa các components
- Verify specific examples của error detection

**Property-Based Tests**:
- Test universal properties across nhiều inputs ngẫu nhiên
- Verify correctness properties với minimum 100 iterations
- Test model behavior với diverse code samples
- Validate False Positive Rate constraints

### Property-Based Testing Configuration

Sử dụng **Hypothesis** (Python) cho property-based testing:

```python
from hypothesis import given, strategies as st
import pytest

class TestCodeAnalyzer:
    @given(st.text(min_size=10, max_size=1000))
    def test_parser_robustness(self, code_input):
        """Parser should handle any text input gracefully"""
        result = self.parser.parse(code_input)
        assert result is not None
        assert isinstance(result, ParseResult)
    
    @given(st.lists(st.text(), min_size=1, max_size=100))
    def test_batch_processing_consistency(self, code_samples):
        """Batch processing should give same results as individual processing"""
        individual_results = [self.analyzer.analyze(code) for code in code_samples]
        batch_results = self.analyzer.analyze_batch(code_samples)
        assert len(individual_results) == len(batch_results)
        for individual, batch in zip(individual_results, batch_results):
            assert individual.errors == batch.errors
```

**Test Configuration**:
- Minimum 100 iterations per property test
- Each test tagged with: **Feature: ai-code-analyzer, Property {number}: {property_text}**
- Timeout: 30 seconds per property test
- Seed-based reproducibility for debugging

### Integration Testing

```python
class IntegrationTestSuite:
    def test_end_to_end_analysis(self):
        """Test complete pipeline from project loading to report generation"""
        # Load test project
        project = self.project_loader.load_folder("test_projects/sample_python")
        
        # Analyze
        report = self.analyzer.analyze_project(project)
        
        # Verify report structure
        assert report.summary.total_files > 0
        assert report.false_positive_estimate <= 0.25
        assert all(error.confidence >= 0.0 for error in report.errors)
        
    def test_memory_constraints(self):
        """Verify system respects VRAM limits"""
        large_project = self.create_large_test_project(size_mb=500)
        
        with self.memory_monitor.track_usage():
            report = self.analyzer.analyze_project(large_project)
            
        assert self.memory_monitor.peak_vram_usage < 8.0  # GB
        assert report is not None
```
## Correctness Properties

*A property is a characteristic or behavior that should hold true across all valid executions of a system-essentially, a formal statement about what the system should do. Properties serve as the bridge between human-readable specifications and machine-verifiable correctness guarantees.*

### Property 1: Project Loading Completeness
*For any* valid ZIP file or folder containing code files, the Project_Loader should successfully extract and identify all code files while filtering out non-code files
**Validates: Requirements 1.1, 1.2, 1.3, 1.4**

### Property 2: AST Generation Consistency  
*For any* valid code file in supported languages, the Code_Parser should generate a valid AST and extract structural metadata
**Validates: Requirements 2.2, 2.4, 2.5**

### Property 3: Error Handling Robustness
*For any* code file with syntax errors, the Code_Parser should log the error and continue processing other files without crashing
**Validates: Requirements 2.3**

### Property 4: Detection Performance Bounds
*For any* test dataset with ground truth labels, the Error_Detector should maintain:
- Syntax errors: 100% accuracy (rule-based detection)
- Type errors: 100% accuracy (static type checker)
- Semantic errors: >90% accuracy (AI-based)
- Security vulnerabilities: >90% accuracy (AI + static analysis)
- Overall False Positive Rate < 25%
**Validates: Requirements 3.1, 3.2, 3.3, 3.4, 3.8**

### Property 5: Error Location Precision
*For any* detected error, the Error_Detector should provide exact location coordinates (file, line, column) and a confidence score between 0 and 1
**Validates: Requirements 3.5**

### Property 6: Error Explanation Completeness
*For any* detected error, the system should provide a human-readable explanation that allows developers to verify the finding
**Validates: Requirements 3.6**

### Property 7: Concurrency Issue Constraint
*For any* analysis result, the Error_Detector should never claim definitive detection of complex race conditions or deadlocks, only potential concurrency issues
**Validates: Requirements 3.7**

### Property 8: Severity Classification Correctness
*For any* detected error, the Severity_Classifier should assign severity levels according to quantitative criteria: Critical for crashes/security, High for O(n²) algorithms/memory leaks, Medium for complexity > 15/functions > 50 lines, Low for style issues
**Validates: Requirements 4.1, 4.2, 4.3, 4.4, 4.5, 4.6, 4.7, 4.8**

### Property 9: Report Structure Completeness
*For any* analysis result, the Report_Generator should produce a complete report containing summary statistics, detailed error listings with confidence scores, and False Positive Rate estimates
**Validates: Requirements 5.1, 5.2, 5.5**

### Property 10: Report Filtering Functionality
*For any* report with multiple errors, the system should support filtering by confidence threshold and grouping similar errors by type
**Validates: Requirements 5.4, 5.7**

### Property 11: High Confidence Highlighting
*For any* error with confidence score > 0.8, the Report_Generator should mark it as "High Confidence" in the output
**Validates: Requirements 5.6**

### Property 12: Feedback Collection Consistency
*For any* user feedback on error detection accuracy, the Learning_Engine should record it using a 1-5 rating scale
**Validates: Requirements 6.2**

### Property 13: Model Update Threshold
*For any* proposed model update, the Learning_Engine should only apply it if accuracy improvement > 2% on validation set
**Validates: Requirements 6.3**

### Property 14: Data Validation Requirements
*For any* new training data, the Data_Pipeline should validate minimum 1000 samples per error type before training
**Validates: Requirements 6.4**

### Property 15: Pattern Integration Threshold
*For any* newly discovered error pattern, the Learning_Engine should only integrate it if confidence score > 0.8 and ensemble voting from minimum 3 models agrees
**Validates: Requirements 6.5, 6.7**

### Property 16: Version Control and Rollback
*For any* model update that causes performance degradation > 5%, the Learning_Engine should automatically rollback to previous version
**Validates: Requirements 6.6**

### Property 17: Memory Constraint Compliance
*For any* analysis operation, the AI_Analyzer should use maximum 8GB VRAM when GPU is available and provide CPU fallback when GPU is unavailable
**Validates: Requirements 7.3, 7.5, 7.6, 9.2**

### Property 18: Semantic Preservation in Augmentation
*For any* data augmentation operation, the augmented code should preserve semantic meaning as verified by compiler/interpreter
**Validates: Requirements 8.3**

### Property 19: Performance Time Bounds
*For any* project under 100MB, the AI_Analyzer should complete analysis within 30 seconds
**Validates: Requirements 9.1**

### Property 20: Caching Effectiveness
*For any* repeated analysis of the same code, the system should demonstrate improved performance through caching of intermediate results
**Validates: Requirements 9.4**

### Property 21: Progress Indication and Cancellation
*For any* long-running analysis operation, the system should provide real-time progress updates and allow user cancellation
**Validates: Requirements 9.6, 10.2**

### Property 22: Filter and Search Functionality
*For any* error list in the UI, users should be able to filter by various criteria and search for specific error types or locations
**Validates: Requirements 10.4**

### Property 23: Data Encryption and Security
*For any* code data processed by the system, it should be encrypted during processing and storage
**Validates: Requirements 11.1**

### Property 24: Data Cleanup After Analysis
*For any* completed analysis, the system should automatically delete project data unless explicitly configured otherwise
**Validates: Requirements 11.2**

### Property 25: Privacy and Network Isolation
*For any* analysis operation, the system should not transmit code to external services without explicit user consent and should support fully offline operation
**Validates: Requirements 11.3, 11.4**

### Property 26: Audit Logging Completeness
*For any* data access operation, the system should create detailed audit logs for security and compliance purposes
**Validates: Requirements 11.5**
## Error Handling

### Error Categories và Recovery Strategies

```python
class ErrorHandler:
    def __init__(self):
        self.error_strategies = {
            'memory_error': self.handle_memory_error,
            'model_load_error': self.handle_model_load_error,
            'parsing_error': self.handle_parsing_error,
            'network_error': self.handle_network_error,
            'data_corruption': self.handle_data_corruption
        }
    
    def handle_memory_error(self, error: MemoryError) -> RecoveryAction:
        """Handle out of memory situations"""
        # Reduce batch size
        new_batch_size = max(1, self.current_batch_size // 2)
        
        # Enable model sharding if available
        if self.supports_sharding:
            return RecoveryAction.ENABLE_SHARDING
            
        # Fallback to CPU processing
        return RecoveryAction.SWITCH_TO_CPU
    
    def handle_model_load_error(self, error: ModelLoadError) -> RecoveryAction:
        """Handle model loading failures"""
        # Try loading quantized version
        if self.has_quantized_model:
            return RecoveryAction.LOAD_QUANTIZED_MODEL
            
        # Fallback to rule-based analysis
        return RecoveryAction.USE_STATIC_ANALYSIS
    
    def handle_parsing_error(self, error: ParseError, file_path: str) -> RecoveryAction:
        """Handle code parsing failures"""
        # Log error but continue with other files
        self.logger.warning(f"Failed to parse {file_path}: {error}")
        
        # Try alternative parser if available
        if self.has_alternative_parser(file_path):
            return RecoveryAction.TRY_ALTERNATIVE_PARSER
            
        # Skip file and continue
        return RecoveryAction.SKIP_FILE
```

### Graceful Degradation Levels

1. **Level 1 - Full AI Analysis**: Complete neural network inference với tất cả features
2. **Level 2 - Reduced AI Analysis**: Quantized model hoặc reduced batch size
3. **Level 3 - Hybrid Analysis**: AI + static analysis tools
4. **Level 4 - Static Analysis Only**: Rule-based detection only
5. **Level 5 - Basic Syntax Check**: Minimal parsing và syntax validation

### Error Recovery Mechanisms

```python
class GracefulDegradation:
    def __init__(self):
        self.degradation_levels = [
            FullAIAnalysis(),
            ReducedAIAnalysis(), 
            HybridAnalysis(),
            StaticAnalysisOnly(),
            BasicSyntaxCheck()
        ]
        self.current_level = 0
    
    def analyze_with_degradation(self, project: ProjectStructure) -> AnalysisResult:
        for level_index in range(self.current_level, len(self.degradation_levels)):
            try:
                analyzer = self.degradation_levels[level_index]
                result = analyzer.analyze(project)
                
                # Success - reset to full capability for next analysis
                self.current_level = 0
                return result
                
            except (MemoryError, ModelError) as e:
                self.logger.warning(f"Level {level_index} failed: {e}, trying next level")
                self.current_level = level_index + 1
                continue
                
        # All levels failed
        raise AnalysisFailedException("All degradation levels exhausted")
```

## Testing Strategy

### Dual Testing Approach

Hệ thống sử dụng kết hợp **unit tests** và **property-based tests** để đảm bảo độ tin cậy toàn diện:

**Unit Tests**:
- Test các component riêng lẻ với input/output cụ thể
- Test edge cases và error conditions (empty files, malformed code, etc.)
- Test integration points giữa các components
- Verify specific examples của error detection
- Test UI components và API endpoints

**Property-Based Tests**:
- Test universal properties across nhiều inputs ngẫu nhiên
- Verify correctness properties với minimum 100 iterations per test
- Test model behavior với diverse code samples
- Validate False Positive Rate constraints
- Test performance bounds và memory constraints

### Property-Based Testing Configuration

**Framework**: Sử dụng **Hypothesis** (Python) cho property-based testing

**Configuration**:
- **Minimum iterations**: 100 per property test
- **Timeout**: 30 seconds per test
- **Seed-based reproducibility**: Cho debugging
- **Tag format**: **Feature: ai-code-analyzer, Property {number}: {property_text}**

**Example Property Test**:
```python
from hypothesis import given, strategies as st
import pytest

class TestAICodeAnalyzer:
    @given(st.lists(st.text(min_size=10, max_size=1000), min_size=1, max_size=50))
    def test_project_loading_completeness(self, code_files):
        """Feature: ai-code-analyzer, Property 1: Project Loading Completeness"""
        # Create temporary project structure
        project = self.create_test_project(code_files)
        
        # Load project
        loaded_project = self.project_loader.load_folder(project.path)
        
        # Verify all code files are loaded
        expected_code_files = [f for f in project.files if self.is_code_file(f)]
        actual_code_files = loaded_project.files
        
        assert len(actual_code_files) == len(expected_code_files)
        assert all(f.path in [af.path for af in actual_code_files] for f in expected_code_files)
    
    @given(st.lists(st.text(), min_size=10, max_size=100))
    def test_detection_performance_bounds(self, test_dataset):
        """Feature: ai-code-analyzer, Property 4: Detection Performance Bounds"""
        # Analyze test dataset
        results = [self.analyzer.analyze(code) for code in test_dataset]
        
        # Calculate metrics
        accuracy = self.calculate_accuracy(results)
        fpr = self.calculate_false_positive_rate(results)
        
        # Verify bounds
        assert accuracy >= 0.95  # For syntax/semantic errors
        assert fpr <= 0.25       # Overall FPR constraint
    
    @given(st.integers(min_value=1, max_value=8))
    def test_memory_constraint_compliance(self, available_vram_gb):
        """Feature: ai-code-analyzer, Property 17: Memory Constraint Compliance"""
        # Configure system with memory limit
        self.analyzer.configure_memory_limit(available_vram_gb)
        
        # Run analysis
        with self.memory_monitor.track_usage():
            result = self.analyzer.analyze(self.large_test_project)
        
        # Verify memory usage
        peak_usage_gb = self.memory_monitor.peak_vram_usage
        assert peak_usage_gb <= available_vram_gb
        assert result is not None  # Analysis should still succeed
```

### Unit Testing Strategy

**Focus Areas**:
- **Component Integration**: Test interfaces between major components
- **Edge Cases**: Empty projects, malformed files, network failures
- **Error Conditions**: Out of memory, model loading failures, parsing errors
- **Specific Examples**: Known error patterns, regression tests
- **UI/API Testing**: Web interface functionality, API endpoint responses

**Example Unit Tests**:
```python
class TestErrorDetector:
    def test_null_pointer_detection(self):
        """Test specific null pointer error detection"""
        code = """
        def process_data(data):
            if data is not None:
                return data.process()
            # Missing return statement - potential null pointer
        """
        
        result = self.error_detector.analyze(code)
        
        assert len(result.errors) >= 1
        null_pointer_errors = [e for e in result.errors if e.type == ErrorType.NULL_POINTER]
        assert len(null_pointer_errors) >= 1
        assert null_pointer_errors[0].severity == Severity.CRITICAL
    
    def test_memory_limit_enforcement(self):
        """Test system respects memory limits"""
        # Configure 4GB limit
        self.analyzer.configure_memory_limit(4.0)
        
        # Create large project that would normally use > 4GB
        large_project = self.create_large_project(size_mb=1000)
        
        # Analysis should succeed with degradation
        result = self.analyzer.analyze(large_project)
        
        assert result is not None
        assert self.memory_monitor.peak_usage <= 4.0
    
    def test_offline_mode_functionality(self):
        """Test system works completely offline"""
        # Disable network
        with self.network_isolation():
            result = self.analyzer.analyze(self.test_project)
            
        assert result is not None
        assert len(result.errors) > 0  # Should still detect errors offline
```

### Performance Testing

**Benchmarks**:
- **Analysis Speed**: < 30 seconds for projects < 100MB
- **Memory Usage**: < 8GB VRAM, graceful CPU fallback
- **Accuracy Metrics**: Maintain specified FPR bounds
- **Scalability**: Linear scaling with project size

**Load Testing**:
- Concurrent analysis requests
- Large project handling (> 1GB)
- Extended operation stability
- Memory leak detection

### Integration Testing

**End-to-End Scenarios**:
- Complete workflow từ project upload đến report generation
- Multi-language project analysis
- Error detection accuracy trên real-world codebases
- UI workflow testing
- API integration testing

**Regression Testing**:
- Model update impact assessment
- Performance regression detection
- Accuracy regression monitoring
- False positive rate tracking

## API Layer

### RESTful API Architecture

**Chức năng**: Cung cấp RESTful API cho frontend React và external integrations

```python
from fastapi import FastAPI, UploadFile, File, HTTPException, WebSocket
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import Response

app = FastAPI(title="AI Code Analyzer API", version="1.0.0")

# CORS configuration for React frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://localhost:5173"],  # React/Vite dev servers
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Project Management Endpoints
@app.post("/api/projects/upload")
async def upload_project(file: UploadFile = File(...)):
    """Upload ZIP file for analysis"""
    project_id = await project_service.create_from_zip(file)
    return {"project_id": project_id, "status": "uploaded"}

@app.post("/api/projects/folder")
async def select_folder(folder_path: str):
    """Select local folder for analysis"""
    project_id = await project_service.create_from_folder(folder_path)
    return {"project_id": project_id, "status": "loaded"}

@app.get("/api/projects")
async def list_projects(skip: int = 0, limit: int = 20, language: str = None):
    """List all projects with pagination and filtering"""
    projects = await project_service.list_projects(skip, limit, language)
    total = await project_service.count_projects(language)
    return {"projects": projects, "total": total, "skip": skip, "limit": limit}

@app.get("/api/projects/{project_id}")
async def get_project(project_id: str):
    """Get project details"""
    project = await project_service.get_project(project_id)
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    return project

@app.delete("/api/projects/{project_id}")
async def delete_project(project_id: str):
    """Delete project and its data"""
    await project_service.delete_project(project_id)
    return {"status": "deleted"}

# Analysis Endpoints
@app.post("/api/analysis/start")
async def start_analysis(request: StartAnalysisRequest):
    """Start code analysis with configuration"""
    analysis_id = await analysis_service.start_analysis(
        project_id=request.project_id,
        config=request.config
    )
    return {"analysis_id": analysis_id, "status": "started"}

@app.get("/api/analysis/{analysis_id}/status")
async def get_analysis_status(analysis_id: str):
    """Get real-time analysis progress"""
    status = await analysis_service.get_status(analysis_id)
    return status

@app.get("/api/analysis/{analysis_id}/report")
async def get_analysis_report(analysis_id: str):
    """Get complete analysis report"""
    report = await analysis_service.get_report(analysis_id)
    if not report:
        raise HTTPException(status_code=404, detail="Report not found")
    return report

@app.post("/api/analysis/{analysis_id}/cancel")
async def cancel_analysis(analysis_id: str):
    """Cancel ongoing analysis"""
    await analysis_service.cancel_analysis(analysis_id)
    return {"status": "cancelled"}

# Report Export Endpoints
@app.get("/api/reports/{report_id}/export/pdf")
async def export_pdf(report_id: str):
    """Export report as PDF"""
    pdf_bytes = await report_service.export_pdf(report_id)
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f"attachment; filename=report_{report_id}.pdf"}
    )

@app.get("/api/reports/{report_id}/export/json")
async def export_json(report_id: str):
    """Export report as JSON"""
    report = await report_service.get_report(report_id)
    return report

@app.get("/api/reports/{report_id}/export/html")
async def export_html(report_id: str):
    """Export report as HTML"""
    html = await report_service.export_html(report_id)
    return Response(content=html, media_type="text/html")

# Settings Endpoints
@app.get("/api/settings")
async def get_settings():
    """Get current system settings"""
    settings = await settings_service.get_settings()
    return settings

@app.put("/api/settings")
async def update_settings(settings: SettingsUpdate):
    """Update system settings"""
    await settings_service.update_settings(settings)
    return {"status": "updated"}

@app.get("/api/settings/languages")
async def get_supported_languages():
    """Get list of supported programming languages"""
    return {"languages": SUPPORTED_LANGUAGES}

# Model Management Endpoints
@app.get("/api/models/current")
async def get_current_model():
    """Get current model information"""
    model_info = await model_service.get_current_model_info()
    return model_info

@app.get("/api/models/versions")
async def list_model_versions():
    """List all model versions with metrics"""
    versions = await model_service.list_versions()
    return {"versions": versions}

@app.post("/api/models/update")
async def update_model(request: ModelUpdateRequest):
    """Update to specific model version"""
    await model_service.update_model(request.version)
    return {"status": "updated", "version": request.version}

@app.post("/api/models/rollback")
async def rollback_model():
    """Rollback to previous model version"""
    previous_version = await model_service.rollback()
    return {"status": "rolled_back", "version": previous_version}

@app.get("/api/models/metrics")
async def get_model_metrics():
    """Get current model performance metrics"""
    metrics = await model_service.get_metrics()
    return metrics

# Training Job Management Endpoints (NEW)
@app.post("/api/training/start")
async def start_training(config: TrainingJobConfig):
    """
    Start a new training job.
    
    Request Body:
    {
        "name": "Training Run 1",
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
        "estimated_duration": 7200
    }
    """
    job_id = await training_service.start_training_job(config)
    return {"job_id": job_id, "status": "queued"}

@app.get("/api/training/jobs")
async def list_training_jobs(status: Optional[str] = None):
    """
    List all training jobs with optional status filter.
    
    Query Parameters:
    - status: Filter by status (queued, running, completed, failed, cancelled)
    
    Response:
    {
        "jobs": [
            {
                "job_id": "train_job_123",
                "name": "Training Run 1",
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
    """
    Get training logs for a job.
    
    Query Parameters:
    - lines: Number of log lines to return (default: 100)
    
    Response:
    {
        "logs": [
            "2024-01-15 10:00:00 - INFO - Starting training...",
            "2024-01-15 10:00:05 - INFO - Epoch 1/50 - Loss: 0.456"
        ]
    }
    """
    logs = await training_service.get_logs(job_id, lines)
    return {"logs": logs}

@app.get("/api/training/jobs/{job_id}/metrics")
async def get_training_metrics(job_id: str):
    """
    Get all metrics history for a training job.
    
    Response:
    {
        "metrics": [
            {
                "epoch": 1,
                "train_loss": 0.456,
                "train_accuracy": 0.823,
                "val_loss": 0.489,
                "val_accuracy": 0.812,
                "learning_rate": 0.0001,
                "timestamp": "2024-01-15T10:05:00Z"
            }
        ]
    }
    """
    metrics = await training_service.get_metrics_history(job_id)
    return {"metrics": metrics}

# WebSocket for Real-time Training Progress (NEW)
@app.websocket("/ws/training/{job_id}")
async def training_websocket(websocket: WebSocket, job_id: str):
    """
    WebSocket for real-time training progress updates.
    
    Messages sent to client:
    
    Progress Update:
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
    
    Epoch Complete:
    {
        "type": "epoch_complete",
        "data": {
            "epoch": 23,
            "metrics": {...},
            "checkpoint_saved": true
        }
    }
    
    Training Complete:
    {
        "type": "training_complete",
        "data": {
            "final_metrics": {...},
            "model_path": "checkpoints/final_model.pt",
            "duration": 7200
        }
    }
    
    Error:
    {
        "type": "error",
        "data": {
            "message": "Training failed: Out of memory",
            "error_type": "MemoryError"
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

# Dataset Management Endpoints (NEW)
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
        "samples_by_language": {
            "python": 35000,
            "javascript": 25000,
            "java": 20000,
            "cpp": 10000,
            "other": 10000
        },
        "quality_score": 0.87,
        "last_updated": "2024-01-15T10:00:00Z"
    }
    """
    stats = await dataset_service.get_stats()
    return stats

@app.post("/api/datasets/collect")
async def start_dataset_collection(config: DatasetCollectionConfig):
    """
    Start dataset collection job.
    
    Request Body:
    {
        "sources": ["github", "cve", "static_analysis"],
        "target_size": 100000,
        "quality_threshold": 0.85
    }
    
    Response:
    {
        "job_id": "collect_job_456",
        "status": "started"
    }
    """
    job_id = await dataset_service.start_collection(config)
    return {"job_id": job_id, "status": "started"}

@app.get("/api/datasets/sources")
async def list_data_sources():
    """
    List available data sources and their status.
    
    Response:
    {
        "sources": [
            {
                "name": "github",
                "status": "active",
                "last_updated": "2024-01-15T09:00:00Z",
                "samples_collected": 25000,
                "error_rate": 0.02
            },
            {
                "name": "cve",
                "status": "active",
                "last_updated": "2024-01-15T08:00:00Z",
                "samples_collected": 15000,
                "error_rate": 0.01
            }
        ]
    }
    """
    sources = await dataset_service.list_sources()
    return {"sources": sources}

@app.get("/api/datasets/validate")
async def validate_dataset():
    """
    Validate current dataset quality.
    
    Response:
    {
        "valid": true,
        "quality_score": 0.87,
        "issues": [],
        "recommendations": [
            "Consider adding more security vulnerability samples"
        ]
    }
    """
    validation = await dataset_service.validate()
    return validation

# Feedback Endpoints
@app.post("/api/feedback")
async def submit_feedback(feedback: ErrorFeedback):
    """Submit feedback on error detection accuracy"""
    await feedback_service.record_feedback(feedback)
    return {"status": "recorded", "feedback_id": feedback.id}

@app.get("/api/feedback/stats")
async def get_feedback_stats():
    """Get aggregated feedback statistics"""
    stats = await feedback_service.get_stats()
    return stats

# Statistics and Dashboard Endpoints
@app.get("/api/stats/dashboard")
async def get_dashboard_stats():
    """Get dashboard statistics"""
    stats = await stats_service.get_dashboard_stats()
    return stats

@app.get("/api/stats/trends")
async def get_error_trends(days: int = 30):
    """Get error trends over specified time period"""
    trends = await stats_service.get_error_trends(days)
    return trends

@app.get("/api/stats/languages")
async def get_language_distribution():
    """Get distribution of analyzed languages"""
    distribution = await stats_service.get_language_distribution()
    return distribution

# History Endpoints
@app.get("/api/history")
async def get_analysis_history(skip: int = 0, limit: int = 50):
    """Get analysis history with pagination"""
    history = await history_service.get_history(skip, limit)
    total = await history_service.count_history()
    return {"history": history, "total": total}

# WebSocket for Real-time Updates
@app.websocket("/ws/analysis/{analysis_id}")
async def analysis_websocket(websocket: WebSocket, analysis_id: str):
    """WebSocket for real-time analysis progress updates"""
    await websocket.accept()
    try:
        async for progress in analysis_service.stream_progress(analysis_id):
            await websocket.send_json({
                "type": "progress",
                "data": progress
            })
    except Exception as e:
        logger.error(f"WebSocket error: {e}")
        await websocket.close()

# Health Check
@app.get("/api/health")
async def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "version": "1.0.0",
        "gpu_available": torch.cuda.is_available(),
        "model_loaded": model_service.is_model_loaded()
    }
```

### API Request/Response Models

```python
from pydantic import BaseModel, Field
from typing import List, Optional, Dict
from datetime import datetime

class StartAnalysisRequest(BaseModel):
    project_id: str
    config: AnalysisConfig

class AnalysisConfig(BaseModel):
    confidence_threshold: float = Field(default=0.5, ge=0.0, le=1.0)
    max_analysis_time: int = Field(default=300, gt=0)  # seconds
    use_gpu: bool = True
    max_vram_gb: float = Field(default=8.0, gt=0, le=16)
    offline_mode: bool = False

class SettingsUpdate(BaseModel):
    default_language: Optional[str] = None
    auto_delete_projects: Optional[bool] = None
    confidence_threshold: Optional[float] = None
    max_analysis_time: Optional[int] = None
    use_gpu: Optional[bool] = None
    max_vram_usage: Optional[float] = None
    offline_mode: Optional[bool] = None
    encrypt_data: Optional[bool] = None

class ModelUpdateRequest(BaseModel):
    version: str

class ErrorFeedback(BaseModel):
    error_id: str
    rating: int = Field(ge=1, le=5)
    comment: Optional[str] = None
    is_false_positive: bool
```

### Frontend TypeScript Types

```typescript
// API Response Types for Frontend
export interface Project {
  id: string
  name: string
  path: string
  languages: string[]
  size_mb: number
  created_at: string
  last_analyzed: string | null
}

export interface AnalysisStatus {
  analysis_id: string
  status: 'queued' | 'running' | 'completed' | 'failed' | 'cancelled'
  progress: number  // 0-100
  current_step: string
  estimated_time_remaining: number  // seconds
  errors_found: number
}

export interface AnalysisReport {
  id: string
  project_id: string
  project_name: string
  timestamp: string
  duration: number
  summary: {
    total_files: number
    total_lines: number
    total_errors: number
    critical_count: number
    high_count: number
    medium_count: number
    low_count: number
    false_positive_estimate: number
  }
  errors: DetectedError[]
  metrics: QualityMetrics
  file_analysis: FileAnalysis[]
}

export interface DetectedError {
  id: string
  type: string
  severity: 'critical' | 'high' | 'medium' | 'low'
  confidence: number
  location: {
    file_path: string
    line_start: number
    line_end: number
    column_start: number
    column_end: number
  }
  message: string
  explanation: string
  suggestion: string | null
  code_snippet: string
}

export interface QualityMetrics {
  total_lines: number
  total_files: number
  error_density: number
  complexity_score: number
  maintainability_index: number
}

export interface DashboardStats {
  total_projects: number
  total_errors_found: number
  average_accuracy: number
  false_positive_rate: number
  recent_analyses: AnalysisRecord[]
}

export interface ModelInfo {
  version: string
  accuracy: number
  false_positive_rate: number
  last_updated: string
  size_mb: number
  vram_usage_gb: number
}

// Training-related Types (NEW)
export interface TrainingJob {
  id: string
  name: string
  status: 'queued' | 'running' | 'completed' | 'failed' | 'cancelled'
  progress: number  // 0-100
  current_epoch: number
  total_epochs: number
  started_at: string
  completed_at?: string
  estimated_completion?: string
  config: TrainingJobConfig
  metrics?: TrainingMetrics
}

export interface TrainingJobConfig {
  name: string
  dataset_config: {
    sources: string[]
    target_size: number
    synthetic_ratio: number
  }
  model_config: {
    embedding_dim: number
    hidden_dim: number
    num_gnn_layers: number
    num_transformer_layers: number
  }
  training_config: {
    epochs: number
    batch_size: number
    learning_rate: number
    early_stopping_patience: number
  }
}

export interface TrainingMetrics {
  epoch: number
  progress: number
  train_loss: number
  train_accuracy: number
  val_loss: number
  val_accuracy: number
  learning_rate: number
  time_elapsed: number
  time_remaining: number
  timestamp: string
}

export interface DatasetStats {
  total_samples: number
  samples_by_type: Record<string, number>
  samples_by_source: Record<string, number>
  samples_by_language: Record<string, number>
  quality_score: number
  last_updated: string
}

export interface DataSource {
  name: string
  status: 'active' | 'inactive' | 'error'
  last_updated: string
  samples_collected: number
  error_rate: number
}

export interface ModelMetrics {
  model_id: string
  version: string
  accuracy: number
  precision: number
  recall: number
  f1_score: number
  fpr: number
  vram_usage_gb: number
  inference_time_ms: number
}
```

### API Client Service (Frontend)

```typescript
// services/api.ts
import axios from 'axios'

const API_BASE_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000'

const apiClient = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    'Content-Type': 'application/json',
  },
})

export const projectsAPI = {
  uploadProject: async (file: File) => {
    const formData = new FormData()
    formData.append('file', file)
    const response = await apiClient.post('/api/projects/upload', formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
    })
    return response.data
  },
  
  listProjects: async (skip = 0, limit = 20) => {
    const response = await apiClient.get('/api/projects', {
      params: { skip, limit },
    })
    return response.data
  },
  
  getProject: async (projectId: string) => {
    const response = await apiClient.get(`/api/projects/${projectId}`)
    return response.data
  },
  
  deleteProject: async (projectId: string) => {
    const response = await apiClient.delete(`/api/projects/${projectId}`)
    return response.data
  },
}

export const analysisAPI = {
  startAnalysis: async (projectId: string, config: AnalysisConfig) => {
    const response = await apiClient.post('/api/analysis/start', {
      project_id: projectId,
      config,
    })
    return response.data
  },
  
  getStatus: async (analysisId: string) => {
    const response = await apiClient.get(`/api/analysis/${analysisId}/status`)
    return response.data
  },
  
  getReport: async (analysisId: string) => {
    const response = await apiClient.get(`/api/analysis/${analysisId}/report`)
    return response.data
  },
  
  cancelAnalysis: async (analysisId: string) => {
    const response = await apiClient.post(`/api/analysis/${analysisId}/cancel`)
    return response.data
  },
  
  // WebSocket connection for real-time updates
  connectWebSocket: (analysisId: string, onProgress: (progress: any) => void) => {
    const ws = new WebSocket(`ws://localhost:8000/ws/analysis/${analysisId}`)
    
    ws.onmessage = (event) => {
      const data = JSON.parse(event.data)
      onProgress(data)
    }
    
    return ws
  },
}

export const reportsAPI = {
  exportPDF: async (reportId: string) => {
    const response = await apiClient.get(`/api/reports/${reportId}/export/pdf`, {
      responseType: 'blob',
    })
    return response.data
  },
  
  exportJSON: async (reportId: string) => {
    const response = await apiClient.get(`/api/reports/${reportId}/export/json`)
    return response.data
  },
}

export const settingsAPI = {
  getSettings: async () => {
    const response = await apiClient.get('/api/settings')
    return response.data
  },
  
  updateSettings: async (settings: Partial<Settings>) => {
    const response = await apiClient.put('/api/settings', settings)
    return response.data
  },
}

export const modelsAPI = {
  getCurrentModel: async () => {
    const response = await apiClient.get('/api/models/current')
    return response.data
  },
  
  listVersions: async () => {
    const response = await apiClient.get('/api/models/versions')
    return response.data
  },
  
  updateModel: async (version: string) => {
    const response = await apiClient.post('/api/models/update', { version })
    return response.data
  },
  
  rollback: async () => {
    const response = await apiClient.post('/api/models/rollback')
    return response.data
  },
}

// Training API (NEW)
export const trainingAPI = {
  startTraining: async (config: TrainingJobConfig) => {
    const response = await apiClient.post('/api/training/start', config)
    return response.data
  },
  
  listJobs: async (status?: string) => {
    const response = await apiClient.get('/api/training/jobs', {
      params: status ? { status } : {},
    })
    return response.data
  },
  
  getJob: async (jobId: string) => {
    const response = await apiClient.get(`/api/training/jobs/${jobId}`)
    return response.data
  },
  
  cancelJob: async (jobId: string) => {
    const response = await apiClient.post(`/api/training/jobs/${jobId}/cancel`)
    return response.data
  },
  
  getLogs: async (jobId: string, lines = 100) => {
    const response = await apiClient.get(`/api/training/jobs/${jobId}/logs`, {
      params: { lines },
    })
    return response.data
  },
  
  getMetrics: async (jobId: string) => {
    const response = await apiClient.get(`/api/training/jobs/${jobId}/metrics`)
    return response.data
  },
  
  // WebSocket connection for real-time training updates
  connectWebSocket: (jobId: string, onUpdate: (update: any) => void) => {
    const ws = new WebSocket(`ws://localhost:8000/ws/training/${jobId}`)
    
    ws.onmessage = (event) => {
      const data = JSON.parse(event.data)
      onUpdate(data)
    }
    
    ws.onerror = (error) => {
      console.error('Training WebSocket error:', error)
    }
    
    return ws
  },
}

// Dataset API (NEW)
export const datasetAPI = {
  getStats: async () => {
    const response = await apiClient.get('/api/datasets/stats')
    return response.data
  },
  
  startCollection: async (config: any) => {
    const response = await apiClient.post('/api/datasets/collect', config)
    return response.data
  },
  
  listSources: async () => {
    const response = await apiClient.get('/api/datasets/sources')
    return response.data
  },
  
  validate: async () => {
    const response = await apiClient.get('/api/datasets/validate')
    return response.data
  },
}

export const statsAPI = {
  getDashboardStats: async () => {
    const response = await apiClient.get('/api/stats/dashboard')
    return response.data
  },
  
  getErrorTrends: async (days = 30) => {
    const response = await apiClient.get('/api/stats/trends', {
      params: { days },
    })
    return response.data
  },
}
```

## Khả Năng Đánh Giá Toàn Diện Mã Nguồn

### Phạm Vi Phân Tích

Sau khi hoàn thành, hệ thống sẽ có khả năng đánh giá toàn diện các khía cạnh sau:

#### 1. Phân Tích Cú Pháp và Ngữ Nghĩa (>95% accuracy)

```python
class ComprehensiveAnalyzer:
    def analyze_project(self, project: ProjectStructure) -> ComprehensiveReport:
        """Phân tích toàn diện mã nguồn"""
        
        analyses = {
            # 1. Syntax và Semantic Analysis
            'syntax_semantic': self.analyze_syntax_semantic(project),
            
            # 2. Security Analysis
            'security': self.analyze_security(project),
            
            # 3. Performance Analysis
            'performance': self.analyze_performance(project),
            
            # 4. Code Quality Analysis
            'code_quality': self.analyze_code_quality(project),
            
            # 5. Architecture Analysis
            'architecture': self.analyze_architecture(project),
            
            # 6. Dependency Analysis
            'dependencies': self.analyze_dependencies(project),
            
            # 7. Test Coverage Analysis
            'test_coverage': self.analyze_test_coverage(project),
            
            # 8. Documentation Analysis
            'documentation': self.analyze_documentation(project)
        }
        
        return ComprehensiveReport(analyses)
```

#### 1. Phân Tích Cú Pháp và Ngữ Nghĩa

**1.1 Syntax Errors** (100% accuracy - Rule-based):
- Sử dụng native compiler/parser cho từng ngôn ngữ
- Python: `ast.parse()`, `compile()`
- JavaScript/TypeScript: TypeScript Compiler API
- Java: `javac`, Eclipse JDT
- C++: Clang, GCC
- Go: `go/parser`
- Rust: `rustc --parse-only`

**Không sử dụng AI cho syntax errors vì**:
- Compiler/parser có accuracy 100%
- Chi phí tính toán cực thấp
- Không có false positives
- Error messages chính xác và cụ thể

**1.2 Type Errors** (100% accuracy - Rule-based):
- Python: mypy, pyright, pyre
- TypeScript: tsc
- Java: javac type checking
- C++: Clang static analyzer
- Go: go vet

**1.3 Semantic Errors** (>90% accuracy - AI-based):
- Null pointer dereferences
- Array index out of bounds
- Use-after-free
- Logic errors in conditionals
- Incorrect API usage

**Tại sao dùng AI cho semantic errors**:
- Cần hiểu context và data flow
- Không có rules đơn giản
- Cần pattern recognition
- Có thể học từ historical bugs

#### 2. Security Vulnerability Detection (>90% accuracy)

```python
class SecurityAnalyzer:
    def analyze_security(self, project):
        """Phát hiện lỗ hổng bảo mật"""
        vulnerabilities = []
        
        # OWASP Top 10 Coverage
        checks = {
            'injection': self.check_injection_vulnerabilities,
            'broken_auth': self.check_authentication_issues,
            'sensitive_data': self.check_data_exposure,
            'xxe': self.check_xml_external_entities,
            'broken_access': self.check_access_control,
            'security_misconfig': self.check_security_config,
            'xss': self.check_cross_site_scripting,
            'insecure_deserialization': self.check_deserialization,
            'vulnerable_components': self.check_dependencies,
            'insufficient_logging': self.check_logging
        }
        
        for vuln_type, check_func in checks.items():
            found = check_func(project)
            vulnerabilities.extend(found)
        
        return SecurityReport(vulnerabilities)
```

**Phát hiện được**:
- SQL Injection, XSS, CSRF
- Hardcoded credentials
- Insecure cryptography
- Path traversal
- Command injection
- Buffer overflows
- Race conditions (potential warnings)
- Memory leaks

#### 3. Performance Analysis (70-80% accuracy)

```python
class PerformanceAnalyzer:
    def analyze_performance(self, project):
        """Phân tích vấn đề performance"""
        issues = []
        
        for file in project.files:
            ast = file.ast
            
            # Algorithm complexity analysis
            complexity_issues = self.analyze_complexity(ast)
            issues.extend(complexity_issues)
            
            # Memory usage patterns
            memory_issues = self.analyze_memory_patterns(ast)
            issues.extend(memory_issues)
            
            # I/O operations
            io_issues = self.analyze_io_operations(ast)
            issues.extend(io_issues)
            
            # Database queries
            db_issues = self.analyze_database_queries(ast)
            issues.extend(db_issues)
        
        return PerformanceReport(issues)
```

**Phát hiện được**:
- Nested loops với complexity > O(n²)
- Inefficient algorithms
- Memory leaks
- Unnecessary object creation
- N+1 query problems
- Missing database indexes
- Blocking I/O operations
- Large file operations without streaming

#### 4. Code Quality Analysis (60-70% accuracy)

```python
class CodeQualityAnalyzer:
    def analyze_code_quality(self, project):
        """Phân tích chất lượng code"""
        metrics = {
            'complexity': self.calculate_complexity_metrics(project),
            'maintainability': self.calculate_maintainability_index(project),
            'code_smells': self.detect_code_smells(project),
            'duplication': self.detect_code_duplication(project),
            'naming': self.analyze_naming_conventions(project),
            'documentation': self.analyze_documentation_quality(project)
        }
        
        return CodeQualityReport(metrics)
```

**Phát hiện được**:
- Code smells (Long Method, Large Class, etc.)
- Cyclomatic complexity > 15
- Functions > 50 lines
- Duplicate code blocks
- Poor naming conventions
- Missing documentation
- Dead code
- Magic numbers

#### 5. Architecture Analysis

```python
class ArchitectureAnalyzer:
    def analyze_architecture(self, project):
        """Phân tích kiến trúc hệ thống"""
        return {
            'modularity': self.analyze_modularity(project),
            'coupling': self.analyze_coupling(project),
            'cohesion': self.analyze_cohesion(project),
            'layering': self.analyze_layering(project),
            'patterns': self.detect_design_patterns(project),
            'anti_patterns': self.detect_anti_patterns(project)
        }
```

**Phát hiện được**:
- High coupling between modules
- Low cohesion within modules
- Circular dependencies
- God objects
- Spaghetti code
- Missing design patterns
- Architecture violations

#### 6. Dependency Analysis

```python
class DependencyAnalyzer:
    def analyze_dependencies(self, project):
        """Phân tích dependencies"""
        return {
            'outdated': self.find_outdated_dependencies(project),
            'vulnerable': self.find_vulnerable_dependencies(project),
            'unused': self.find_unused_dependencies(project),
            'conflicts': self.find_dependency_conflicts(project),
            'licenses': self.analyze_license_compatibility(project)
        }
```

**Phát hiện được**:
- Outdated dependencies
- Known vulnerable dependencies (CVE database)
- Unused dependencies
- Dependency conflicts
- License incompatibilities

#### 7. Test Coverage Analysis

```python
class TestCoverageAnalyzer:
    def analyze_test_coverage(self, project):
        """Phân tích test coverage"""
        return {
            'line_coverage': self.calculate_line_coverage(project),
            'branch_coverage': self.calculate_branch_coverage(project),
            'function_coverage': self.calculate_function_coverage(project),
            'untested_code': self.find_untested_code(project),
            'test_quality': self.analyze_test_quality(project)
        }
```

**Phát hiện được**:
- Low test coverage areas
- Untested critical paths
- Missing edge case tests
- Flaky tests
- Test code smells

### Comprehensive Report Structure

```python
@dataclass
class ComprehensiveReport:
    """Báo cáo toàn diện về mã nguồn"""
    
    # Executive Summary
    executive_summary: ExecutiveSummary
    
    # Detailed Analysis
    syntax_semantic_analysis: SyntaxSemanticReport
    security_analysis: SecurityReport
    performance_analysis: PerformanceReport
    code_quality_analysis: CodeQualityReport
    architecture_analysis: ArchitectureReport
    dependency_analysis: DependencyReport
    test_coverage_analysis: TestCoverageReport
    documentation_analysis: DocumentationReport
    
    # Overall Metrics
    overall_score: float  # 0-100
    risk_level: str  # Low, Medium, High, Critical
    recommendations: List[Recommendation]
    
    # Comparison với Industry Standards
    industry_comparison: IndustryComparison

@dataclass
class ExecutiveSummary:
    """Tóm tắt điều hành"""
    total_files: int
    total_lines: int
    total_issues: int
    critical_issues: int
    high_issues: int
    medium_issues: int
    low_issues: int
    
    # Key Metrics
    code_quality_score: float  # 0-100
    security_score: float  # 0-100
    maintainability_score: float  # 0-100
    performance_score: float  # 0-100
    
    # Top Issues
    top_critical_issues: List[Issue]
    top_recommendations: List[Recommendation]
    
    # Trends (if historical data available)
    quality_trend: str  # Improving, Stable, Declining
    issue_trend: str

@dataclass
class IndustryComparison:
    """So sánh với tiêu chuẩn ngành"""
    percentile: float  # Project ở percentile nào so với industry
    similar_projects: List[str]  # Projects tương tự
    best_practices_compliance: float  # % tuân thủ best practices
    recommendations_to_reach_top_10_percent: List[str]
```

### Visualization và Reporting

```python
class ReportVisualizer:
    def generate_comprehensive_report(self, analysis: ComprehensiveReport):
        """Tạo báo cáo trực quan toàn diện"""
        
        # 1. Executive Dashboard
        dashboard = self.create_executive_dashboard(analysis)
        
        # 2. Detailed Reports per Category
        reports = {
            'security': self.create_security_report(analysis.security_analysis),
            'performance': self.create_performance_report(analysis.performance_analysis),
            'quality': self.create_quality_report(analysis.code_quality_analysis),
            'architecture': self.create_architecture_report(analysis.architecture_analysis)
        }
        
        # 3. Interactive Visualizations
        visualizations = {
            'dependency_graph': self.create_dependency_graph(analysis),
            'complexity_heatmap': self.create_complexity_heatmap(analysis),
            'security_risk_matrix': self.create_risk_matrix(analysis),
            'trend_charts': self.create_trend_charts(analysis)
        }
        
        # 4. Actionable Recommendations
        action_plan = self.create_action_plan(analysis)
        
        return {
            'dashboard': dashboard,
            'reports': reports,
            'visualizations': visualizations,
            'action_plan': action_plan
        }
```

### Limitations và Disclaimers

**Những gì hệ thống KHÔNG thể làm**:

1. **Complex Runtime Behavior**: Không thể phát hiện chính xác race conditions, deadlocks phức tạp (chỉ cảnh báo potential issues)

2. **Business Logic Errors**: Không thể verify logic nghiệp vụ có đúng với requirements hay không

3. **UI/UX Issues**: Không thể đánh giá trải nghiệm người dùng

4. **Performance Under Load**: Không thể predict performance dưới production load (cần load testing)

5. **Integration Issues**: Không thể test integration với external systems

**Confidence Levels**:
- Syntax/Semantic: 95%+ accuracy
- Security (basic): 90%+ accuracy
- Performance: 70-80% accuracy (higher FPR acceptable)
- Code Quality: 60-70% accuracy

**Recommended Usage**:
- Sử dụng như first-line defense
- Kết hợp với manual code review
- Kết hợp với dynamic testing
- Kết hợp với security penetration testing
- Continuous monitoring trong CI/CD pipeline