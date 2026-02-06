import { useState, useEffect } from 'react'
import { Card, CardHeader, CardContent } from '@/components/ui/Card'
import { Button } from '@/components/ui/Button'
import { Input } from '@/components/ui/Input'
import { Toggle } from '@/components/ui/Toggle'
import { Slider } from '@/components/ui/Slider'
import { getSettings, updateSettings } from '@/api/settings'
import type { Settings as SettingsType } from '@/types'
import toast from 'react-hot-toast'

interface SettingItemProps {
  label: string
  description: string
  children: React.ReactNode
}

const SettingItem: React.FC<SettingItemProps> = ({ label, description, children }) => {
  return (
    <div className="flex items-center justify-between py-4 border-b border-gray-200 last:border-b-0">
      <div className="flex-1 pr-4">
        <label className="block text-sm font-medium text-gray-900">
          {label}
        </label>
        <p className="text-sm text-gray-500 mt-1">
          {description}
        </p>
      </div>
      <div className="flex-shrink-0">
        {children}
      </div>
    </div>
  )
}

interface SettingsSectionProps {
  title: string
  description?: string
  children: React.ReactNode
}

const SettingsSection: React.FC<SettingsSectionProps> = ({ title, description, children }) => {
  return (
    <Card className="mb-6">
      <CardHeader>
        <h2 className="text-xl font-semibold text-gray-900">{title}</h2>
        {description && (
          <p className="text-sm text-gray-600 mt-1">{description}</p>
        )}
      </CardHeader>
      <CardContent>
        <div className="space-y-0">
          {children}
        </div>
      </CardContent>
    </Card>
  )
}

export const Settings: React.FC = () => {
  const [settings, setSettings] = useState<SettingsType | null>(null)
  const [isLoading, setIsLoading] = useState(true)
  const [isSaving, setIsSaving] = useState(false)
  const [hasChanges, setHasChanges] = useState(false)

  useEffect(() => {
    loadSettings()
  }, [])

  const loadSettings = async () => {
    try {
      setIsLoading(true)
      const data = await getSettings()
      setSettings(data)
      setHasChanges(false)
    } catch (error) {
      console.error('Failed to load settings:', error)
      toast.error('Failed to load settings')
    } finally {
      setIsLoading(false)
    }
  }

  const handleSaveSettings = async () => {
    if (!settings) return

    try {
      setIsSaving(true)
      await updateSettings(settings)
      toast.success('Settings saved successfully')
      setHasChanges(false)
    } catch (error) {
      console.error('Failed to save settings:', error)
      toast.error('Failed to save settings')
    } finally {
      setIsSaving(false)
    }
  }

  const handleResetSettings = () => {
    if (confirm('Are you sure you want to reset all settings to defaults?')) {
      loadSettings()
      toast.success('Settings reset to defaults')
    }
  }

  const updateSetting = <K extends keyof SettingsType>(
    key: K,
    value: SettingsType[K]
  ) => {
    if (settings) {
      setSettings({ ...settings, [key]: value })
      setHasChanges(true)
    }
  }

  if (isLoading) {
    return (
      <div className="max-w-4xl mx-auto px-4 py-8">
        <div className="flex justify-center items-center py-12">
          <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-blue-600"></div>
        </div>
      </div>
    )
  }

  if (!settings) {
    return (
      <div className="max-w-4xl mx-auto px-4 py-8">
        <div className="text-center py-12">
          <p className="text-gray-600">Failed to load settings</p>
          <Button onClick={loadSettings} variant="primary" className="mt-4">
            Retry
          </Button>
        </div>
      </div>
    )
  }

  return (
    <div className="max-w-4xl mx-auto px-4 py-8">
      {/* Header */}
      <div className="mb-8">
        <h1 className="text-3xl font-bold text-gray-900">Settings</h1>
        <p className="text-gray-600 mt-1">
          Configure your AI Code Analyzer preferences
        </p>
      </div>

      {/* General Settings */}
      <SettingsSection
        title="General Settings"
        description="Basic configuration options"
      >
        <SettingItem
          label="Auto-delete Projects"
          description="Automatically delete project data after analysis completes"
        >
          <Toggle
            checked={settings.auto_delete}
            onChange={(checked) => updateSetting('auto_delete', checked)}
          />
        </SettingItem>
      </SettingsSection>

      {/* Analysis Settings */}
      <SettingsSection
        title="Analysis Settings"
        description="Configure how code analysis is performed"
      >
        <SettingItem
          label="Confidence Threshold"
          description="Minimum confidence score to report errors (0.0 - 1.0)"
        >
          <div className="w-64">
            <Slider
              value={settings.confidence_threshold}
              onChange={(value) => updateSetting('confidence_threshold', value)}
              min={0}
              max={1}
              step={0.1}
              showValue={true}
            />
          </div>
        </SettingItem>

        <SettingItem
          label="Max Analysis Time"
          description="Maximum time for analysis in seconds"
        >
          <div className="w-32">
            <Input
              type="number"
              value={settings.max_analysis_time}
              onChange={(e) => updateSetting('max_analysis_time', Number(e.target.value))}
              min={30}
              max={3600}
              className="text-right"
            />
          </div>
        </SettingItem>
      </SettingsSection>

      {/* Performance Settings */}
      <SettingsSection
        title="Performance Settings"
        description="Optimize performance for your hardware"
      >
        <SettingItem
          label="Use GPU"
          description="Enable GPU acceleration if available"
        >
          <Toggle
            checked={settings.use_gpu}
            onChange={(checked) => updateSetting('use_gpu', checked)}
          />
        </SettingItem>

        <SettingItem
          label="Max VRAM Usage"
          description="Maximum VRAM to use in GB (1-8)"
        >
          <div className="w-32">
            <Input
              type="number"
              value={settings.max_vram_usage}
              onChange={(e) => updateSetting('max_vram_usage', Number(e.target.value))}
              min={1}
              max={8}
              disabled={!settings.use_gpu}
              className="text-right"
            />
          </div>
        </SettingItem>
      </SettingsSection>

      {/* Privacy & Security Settings */}
      <SettingsSection
        title="Privacy & Security"
        description="Control how your data is handled"
      >
        <SettingItem
          label="Offline Mode"
          description="Run completely offline without external connections"
        >
          <Toggle
            checked={settings.offline_mode}
            onChange={(checked) => updateSetting('offline_mode', checked)}
          />
        </SettingItem>

        <SettingItem
          label="Encrypt Data"
          description="Encrypt all code data during processing and storage"
        >
          <Toggle
            checked={settings.encrypt_data}
            onChange={(checked) => updateSetting('encrypt_data', checked)}
          />
        </SettingItem>
      </SettingsSection>

      {/* Action Buttons */}
      <div className="flex items-center justify-between mt-8 pt-6 border-t border-gray-200">
        <Button
          onClick={handleResetSettings}
          variant="ghost"
          disabled={isSaving}
        >
          Reset to Defaults
        </Button>

        <div className="flex gap-3">
          <Button
            onClick={loadSettings}
            variant="secondary"
            disabled={isSaving || !hasChanges}
          >
            Cancel
          </Button>
          <Button
            onClick={handleSaveSettings}
            variant="primary"
            disabled={isSaving || !hasChanges}
            isLoading={isSaving}
          >
            Save Changes
          </Button>
        </div>
      </div>

      {/* Unsaved Changes Warning */}
      {hasChanges && (
        <div className="mt-4 p-4 bg-yellow-50 border border-yellow-200 rounded-lg">
          <div className="flex items-start">
            <svg
              className="w-5 h-5 text-yellow-600 mt-0.5"
              fill="none"
              stroke="currentColor"
              viewBox="0 0 24 24"
            >
              <path
                strokeLinecap="round"
                strokeLinejoin="round"
                strokeWidth={2}
                d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-3L13.732 4c-.77-1.333-2.694-1.333-3.464 0L3.34 16c-.77 1.333.192 3 1.732 3z"
              />
            </svg>
            <div className="ml-3">
              <h3 className="text-sm font-medium text-yellow-800">
                Unsaved Changes
              </h3>
              <p className="text-sm text-yellow-700 mt-1">
                You have unsaved changes. Click "Save Changes" to apply them.
              </p>
            </div>
          </div>
        </div>
      )}
    </div>
  )
}
