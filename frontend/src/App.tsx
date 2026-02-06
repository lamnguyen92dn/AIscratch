import { BrowserRouter as Router } from 'react-router-dom'
import { Provider } from 'react-redux'
import { Toaster } from 'react-hot-toast'
import { store } from './store/store'

function App() {
  return (
    <Provider store={store}>
      <Router>
        <div className="min-h-screen bg-gray-50">
          <div className="container mx-auto px-4 py-8">
            <h1 className="text-3xl font-bold text-gray-900">
              AI Code Analyzer
            </h1>
            <p className="mt-2 text-gray-600">
              Intelligent code analysis tool using custom AI/ML models
            </p>
          </div>
        </div>
        <Toaster position="top-right" />
      </Router>
    </Provider>
  )
}

export default App
