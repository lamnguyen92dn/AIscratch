import { useState } from 'react'
import { Button } from '@/components/ui/Button'
import { Input } from '@/components/ui/Input'
import { Spinner } from '@/components/ui/Spinner'
import { createProjectFromFolder } from '@/api/projects'
import toast from 'react-hot-toast'

interface FolderSelectModalProps {
  isOpen: boolean
  onClose: () => void
  onSuccess: () => void
}

export const FolderSelectModal = ({
  isOpen,
  onClose,
  onSuccess,
}: FolderSelectModalProps) => {
  const [folderPath, setFolderPath] = useState('')
  const [isLoading, setIsLoading] = useState(false)

  if (!isOpen) return null

  const handleSubmit = async () => {
    if (!folderPath.trim()) {
      toast.error('Please enter a folder path')
      return
    }

    try {
      setIsLoading(true)
      await createProjectFromFolder(folderPath)
      onSuccess()
      handleClose()
    } catch (error) {
      console.error('Failed to load folder:', error)
      toast.error('Failed to load folder. Please check the path and try again.')
    } finally {
      setIsLoading(false)
    }
  }

  const handleClose = () => {
    if (!isLoading) {
      setFolderPath('')
      onClose()
    }
  }

  const handleKeyPress = (event: React.KeyboardEvent) => {
    if (event.key === 'Enter' && !isLoading) {
      handleSubmit()
    }
  }

  return (
    <div className="fixed inset-0 z-50 overflow-y-auto">
      <div className="flex items-center justify-center min-h-screen px-4 pt-4 pb-20 text-center sm:block sm:p-0">
        {/* Background overlay */}
        <div
          className="fixed inset-0 transition-opacity bg-gray-500 bg-opacity-75"
          onClick={handleClose}
        />

        {/* Modal panel */}
        <div className="inline-block align-bottom bg-white rounded-lg text-left overflow-hidden shadow-xl transform transition-all sm:my-8 sm:align-middle sm:max-w-lg sm:w-full">
          <div className="bg-white px-4 pt-5 pb-4 sm:p-6 sm:pb-4">
            {/* Header */}
            <div className="flex items-center justify-between mb-4">
              <h3 className="text-lg font-medium text-gray-900">
                Select Folder
              </h3>
              <button
                onClick={handleClose}
                disabled={isLoading}
                className="text-gray-400 hover:text-gray-500"
              >
                <svg
                  className="w-6 h-6"
                  fill="none"
                  stroke="currentColor"
                  viewBox="0 0 24 24"
                >
                  <path
                    strokeLinecap="round"
                    strokeLinejoin="round"
                    strokeWidth={2}
                    d="M6 18L18 6M6 6l12 12"
                  />
                </svg>
              </button>
            </div>

            {/* Content */}
            <div className="mt-4">
              <label
                htmlFor="folder-path"
                className="block text-sm font-medium text-gray-700 mb-2"
              >
                Folder Path
              </label>
              <Input
                id="folder-path"
                type="text"
                placeholder="/path/to/your/project"
                value={folderPath}
                onChange={(e) => setFolderPath(e.target.value)}
                onKeyPress={handleKeyPress}
                disabled={isLoading}
                className="w-full"
              />
              <p className="mt-2 text-sm text-gray-500">
                Enter the absolute path to your project folder
              </p>

              {/* Examples */}
              <div className="mt-4 p-3 bg-gray-50 rounded-lg">
                <p className="text-xs font-medium text-gray-700 mb-2">
                  Examples:
                </p>
                <ul className="text-xs text-gray-600 space-y-1">
                  <li>• Windows: C:\Users\username\projects\my-project</li>
                  <li>• macOS/Linux: /home/username/projects/my-project</li>
                </ul>
              </div>
            </div>
          </div>

          {/* Footer */}
          <div className="bg-gray-50 px-4 py-3 sm:px-6 sm:flex sm:flex-row-reverse gap-2">
            <Button
              onClick={handleSubmit}
              disabled={!folderPath.trim() || isLoading}
              variant="primary"
              className="w-full sm:w-auto"
            >
              {isLoading ? (
                <>
                  <Spinner size="sm" className="mr-2" />
                  Loading...
                </>
              ) : (
                'Load Folder'
              )}
            </Button>
            <Button
              onClick={handleClose}
              disabled={isLoading}
              variant="secondary"
              className="w-full sm:w-auto mt-3 sm:mt-0"
            >
              Cancel
            </Button>
          </div>
        </div>
      </div>
    </div>
  )
}
