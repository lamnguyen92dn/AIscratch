import { BrowserRouter as Router, Routes, Route } from 'react-router-dom'
import { Provider } from 'react-redux'
import { Toaster } from 'react-hot-toast'
import { store } from './store/store'
import { Layout } from './components/ui/Layout'
import {
  Dashboard,
  ProjectManagement,
  Settings,
  ModelConfiguration,
  AnalysisHistory,
} from './pages'

function App() {
  return (
    <Provider store={store}>
      <Router>
        <Layout>
          <Routes>
            <Route path="/" element={<Dashboard />} />
            <Route path="/projects" element={<ProjectManagement />} />
            <Route path="/settings" element={<Settings />} />
            <Route path="/model-config" element={<ModelConfiguration />} />
            <Route path="/history" element={<AnalysisHistory />} />
          </Routes>
        </Layout>
        <Toaster position="top-right" />
      </Router>
    </Provider>
  )
}

export default App
