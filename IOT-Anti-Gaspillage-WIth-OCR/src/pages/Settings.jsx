import { useState, useEffect } from 'react'
import { useAuth } from '../contexts/AuthContext'
import { useNotifications } from '../contexts/NotificationContext'
import ConfirmDialog from '../components/ConfirmDialog'
import ConfirmInputDialog from '../components/ConfirmInputDialog'
import api from '../services/api'
import {
  Settings as SettingsIcon,
  User,
  Bell,
  Shield,
  LogOut,
  Save,
  AlertCircle,
  CheckCircle,
  Mail,
  UserCircle,
  Trash2,
  MessageCircle,
} from 'lucide-react'

function Settings() {
  const { user, logout } = useAuth()
  const { addNotification } = useNotifications()
  const [loading, setLoading] = useState(false)
  const [saved, setSaved] = useState(false)
  const [confirmDialog, setConfirmDialog] = useState({ isOpen: false })
  const [inputDialog, setInputDialog] = useState({ isOpen: false })
  const [telegramSettings, setTelegramSettings] = useState({
    chat_id: '',
    enabled: false,
  })
  const [telegramLoading, setTelegramLoading] = useState(false)

  // Settings state
  const [settings, setSettings] = useState({
    notifications: {
      expired: true,
      nearExpiry: true,
      dailyReminders: false,
      emailNotifications: false,
    },
    preferences: {
      alertDays: 3,
      autoDeleteExpired: false,
      theme: 'light',
    },
  })

  // Load settings from localStorage
  useEffect(() => {
    const savedSettings = localStorage.getItem('appSettings')
    if (savedSettings) {
      try {
        const parsed = JSON.parse(savedSettings)
        setSettings(prev => ({ ...prev, ...parsed }))
      } catch (err) {
        console.error('Error loading settings:', err)
      }
    }
  }, [])

  // Load Telegram settings from API
  useEffect(() => {
    const loadTelegramSettings = async () => {
      try {
        const response = await api.getTelegramSettings()
        if (response.success) {
          setTelegramSettings({
            chat_id: response.settings.chat_id || '',
            enabled: response.settings.enabled || false,
          })
        }
      } catch (err) {
        console.error('Error loading Telegram settings:', err)
      }
    }
    loadTelegramSettings()
  }, [])

  const handleSettingChange = (category, key, value) => {
    setSettings(prev => ({
      ...prev,
      [category]: {
        ...prev[category],
        [key]: value,
      },
    }))
    setSaved(false)
  }

  const handleSave = () => {
    setLoading(true)
    try {
      localStorage.setItem('appSettings', JSON.stringify(settings))
      setSaved(true)
      addNotification({
        type: 'success',
        isToast: true,
        title: 'Settings Saved',
        message: 'Your preferences have been saved successfully',
      })
      setTimeout(() => setSaved(false), 3000)
    } catch (err) {
      addNotification({
        type: 'error',
        isToast: true,
        title: 'Error',
        message: 'Failed to save settings',
      })
    } finally {
      setLoading(false)
    }
  }

  const handleLogout = () => {
      logout()
  }

  const handleDeleteAccount = () => {
    setConfirmDialog({
      isOpen: true,
    })
  }

  const confirmDeleteAccount = () => {
    setConfirmDialog({ isOpen: false })
    setInputDialog({
      isOpen: true,
    })
  }

  const finalizeDeleteAccount = () => {
    setInputDialog({ isOpen: false })
    addNotification({
      type: 'error',
      isToast: true,
      title: 'Account Deletion',
      message: 'Account deletion is not yet implemented',
    })
  }

  const handleTelegramSettingsChange = async (chatId, enabled) => {
    setTelegramLoading(true)
    try {
      await api.updateTelegramSettings(chatId, enabled)
      setTelegramSettings({ chat_id: chatId, enabled })
      addNotification({
        type: 'success',
        isToast: true,
        title: 'Telegram Settings Updated',
        message: 'Your Telegram notification settings have been saved',
      })
    } catch (err) {
      addNotification({
        type: 'error',
        isToast: true,
        title: 'Error',
        message: err.message || 'Failed to update Telegram settings',
      })
    } finally {
      setTelegramLoading(false)
    }
  }

  const handleTestTelegram = async () => {
    setTelegramLoading(true)
    try {
      const response = await api.sendTelegramTest()
      const message = response.message || 'Test Telegram message sent successfully!'
      
      addNotification({
        type: 'success',
        isToast: true,
        title: 'Test Sent',
        message: message,
      })
    } catch (err) {
      addNotification({
        type: 'error',
        isToast: true,
        title: 'Error',
        message: err.message || 'Failed to send test Telegram message',
      })
    } finally {
      setTelegramLoading(false)
    }
  }

  return (
    <div className="space-y-6 animate-fade-in">
      {/* ─── Page Header ─── */}
      <div className="flex flex-col sm:flex-row sm:items-end sm:justify-between gap-4">
        <div>
          <h1 className="text-2xl lg:text-3xl font-bold text-surface-900 tracking-tight">
            Settings
          </h1>
          <p className="mt-1 text-surface-500 text-sm">
            Manage your account preferences and application settings
          </p>
        </div>
        <button
          onClick={handleSave}
          disabled={loading || saved}
          className={`btn btn-primary btn-md shadow-sm hover:shadow-md transition-all duration-200 ${
            saved ? 'bg-success-600 hover:bg-success-700 focus-visible:ring-success-500' : ''
          }`}
        >
          {saved ? (
            <>
              <CheckCircle className="w-4 h-4" />
              Saved
            </>
          ) : (
            <>
              <Save className="w-4 h-4" />
              Save Changes
            </>
          )}
        </button>
      </div>

      {/* ─── Settings Sections ─── */}
      <div className="space-y-6">
        {/* Profile Section */}
        <div className="card p-6">
          <div className="flex items-center gap-2 mb-6">
            <UserCircle className="w-5 h-5 text-surface-400" />
            <h2 className="section-title">Profile Information</h2>
          </div>
          <div className="space-y-4">
            <div>
              <label className="block text-sm font-medium text-surface-700 mb-1.5">
                Username
              </label>
              <div className="input flex items-center gap-2 bg-surface-50">
                <User className="w-4 h-4 text-surface-400" />
                <span className="text-surface-700">{user?.username || 'N/A'}</span>
              </div>
            </div>
            <div>
              <label className="block text-sm font-medium text-surface-700 mb-1.5">
                Email
              </label>
              <div className="input flex items-center gap-2 bg-surface-50">
                <Mail className="w-4 h-4 text-surface-400" />
                <span className="text-surface-700">{user?.email || 'N/A'}</span>
              </div>
            </div>
            <div className="pt-2">
              <p className="text-xs text-surface-500">
                Profile information is managed by your account. Contact support to update your details.
              </p>
            </div>
          </div>
        </div>

        {/* Notifications Section */}
        <div className="card p-6">
          <div className="flex items-center gap-2 mb-6">
            <Bell className="w-5 h-5 text-surface-400" />
            <h2 className="section-title">Notifications</h2>
          </div>
          <div className="space-y-4">
            <div className="flex items-center justify-between p-4 rounded-xl bg-surface-50 hover:bg-surface-100 transition-colors">
              <div className="flex-1">
                <p className="text-sm font-medium text-surface-900">
                  Expired Product Alerts
                </p>
                <p className="text-xs text-surface-500 mt-0.5">
                  Get notified when products expire
                </p>
              </div>
              <label className="relative inline-flex items-center cursor-pointer">
                <input
                  type="checkbox"
                  checked={settings.notifications.expired}
                  onChange={(e) =>
                    handleSettingChange('notifications', 'expired', e.target.checked)
                  }
                  className="sr-only peer"
                />
                <div className="w-11 h-6 bg-surface-200 peer-focus:outline-none peer-focus:ring-2 peer-focus:ring-brand-500 rounded-full peer peer-checked:after:translate-x-full peer-checked:after:border-white after:content-[''] after:absolute after:top-[2px] after:left-[2px] after:bg-white after:border-surface-300 after:border after:rounded-full after:h-5 after:w-5 after:transition-all peer-checked:bg-brand-600"></div>
              </label>
            </div>

            <div className="flex items-center justify-between p-4 rounded-xl bg-surface-50 hover:bg-surface-100 transition-colors">
              <div className="flex-1">
                <p className="text-sm font-medium text-surface-900">
                  Near Expiry Warnings
                </p>
                <p className="text-xs text-surface-500 mt-0.5">
                  Alert when products are close to expiring
                </p>
              </div>
              <label className="relative inline-flex items-center cursor-pointer">
                <input
                  type="checkbox"
                  checked={settings.notifications.nearExpiry}
                  onChange={(e) =>
                    handleSettingChange('notifications', 'nearExpiry', e.target.checked)
                  }
                  className="sr-only peer"
                />
                <div className="w-11 h-6 bg-surface-200 peer-focus:outline-none peer-focus:ring-2 peer-focus:ring-brand-500 rounded-full peer peer-checked:after:translate-x-full peer-checked:after:border-white after:content-[''] after:absolute after:top-[2px] after:left-[2px] after:bg-white after:border-surface-300 after:border after:rounded-full after:h-5 after:w-5 after:transition-all peer-checked:bg-brand-600"></div>
              </label>
            </div>

            <div className="flex items-center justify-between p-4 rounded-xl bg-surface-50 hover:bg-surface-100 transition-colors">
              <div className="flex-1">
                <p className="text-sm font-medium text-surface-900">
                  Daily Reminders
                </p>
                <p className="text-xs text-surface-500 mt-0.5">
                  Receive daily summary of product status
                </p>
              </div>
              <label className="relative inline-flex items-center cursor-pointer">
                <input
                  type="checkbox"
                  checked={settings.notifications.dailyReminders}
                  onChange={(e) =>
                    handleSettingChange('notifications', 'dailyReminders', e.target.checked)
                  }
                  className="sr-only peer"
                />
                <div className="w-11 h-6 bg-surface-200 peer-focus:outline-none peer-focus:ring-2 peer-focus:ring-brand-500 rounded-full peer peer-checked:after:translate-x-full peer-checked:after:border-white after:content-[''] after:absolute after:top-[2px] after:left-[2px] after:bg-white after:border-surface-300 after:border after:rounded-full after:h-5 after:w-5 after:transition-all peer-checked:bg-brand-600"></div>
              </label>
            </div>

          </div>
        </div>

        {/* Preferences Section */}
        <div className="card p-6">
          <div className="flex items-center gap-2 mb-6">
            <SettingsIcon className="w-5 h-5 text-surface-400" />
            <h2 className="section-title">Preferences</h2>
          </div>
          <div className="space-y-4">
            <div>
              <label className="block text-sm font-medium text-surface-700 mb-1.5">
                Alert Days Before Expiry
              </label>
              <p className="text-xs text-surface-500 mb-3">
                Number of days before expiration to show warnings
              </p>
              <div className="flex items-center gap-4">
                <input
                  type="range"
                  min="1"
                  max="7"
                  value={settings.preferences.alertDays}
                  onChange={(e) =>
                    handleSettingChange('preferences', 'alertDays', parseInt(e.target.value))
                  }
                  className="flex-1 h-2 bg-surface-200 rounded-lg appearance-none cursor-pointer accent-brand-600"
                />
                <span className="text-sm font-semibold text-surface-900 min-w-[3rem] text-center">
                  {settings.preferences.alertDays} day{settings.preferences.alertDays !== 1 ? 's' : ''}
                </span>
              </div>
            </div>

            <div className="flex items-center justify-between p-4 rounded-xl bg-surface-50 hover:bg-surface-100 transition-colors">
              <div className="flex-1">
                <p className="text-sm font-medium text-surface-900">
                  Auto-Delete Expired Products
                </p>
                <p className="text-xs text-surface-500 mt-0.5">
                  Automatically remove expired products after 7 days
                </p>
              </div>
              <label className="relative inline-flex items-center cursor-pointer">
                <input
                  type="checkbox"
                  checked={settings.preferences.autoDeleteExpired}
                  onChange={(e) =>
                    handleSettingChange('preferences', 'autoDeleteExpired', e.target.checked)
                  }
                  className="sr-only peer"
                />
                <div className="w-11 h-6 bg-surface-200 peer-focus:outline-none peer-focus:ring-2 peer-focus:ring-brand-500 rounded-full peer peer-checked:after:translate-x-full peer-checked:after:border-white after:content-[''] after:absolute after:top-[2px] after:left-[2px] after:bg-white after:border-surface-300 after:border after:rounded-full after:h-5 after:w-5 after:transition-all peer-checked:bg-brand-600"></div>
              </label>
            </div>
          </div>
        </div>

        {/* Telegram Notifications Section */}
        <div className="card p-6">
          <div className="flex items-center gap-2 mb-6">
            <MessageCircle className="w-5 h-5 text-surface-400" />
            <h2 className="section-title">Telegram Notifications</h2>
          </div>
          <div className="space-y-4">
            <div className="flex items-center justify-between p-4 rounded-xl bg-surface-50 hover:bg-surface-100 transition-colors">
              <div className="flex-1">
                <p className="text-sm font-medium text-surface-900">
                  Enable Telegram Reminders
                </p>
                <p className="text-xs text-surface-500 mt-0.5">
                  Receive product expiry reminders via Telegram
                </p>
              </div>
              <label className="relative inline-flex items-center cursor-pointer">
                <input
                  type="checkbox"
                  checked={telegramSettings.enabled}
                  onChange={(e) =>
                    handleTelegramSettingsChange(telegramSettings.chat_id, e.target.checked)
                  }
                  disabled={telegramLoading}
                  className="sr-only peer"
                />
                <div className="w-11 h-6 bg-surface-200 peer-focus:outline-none peer-focus:ring-2 peer-focus:ring-brand-500 rounded-full peer peer-checked:after:translate-x-full peer-checked:after:border-white after:content-[''] after:absolute after:top-[2px] after:left-[2px] after:bg-white after:border-surface-300 after:border after:rounded-full after:h-5 after:w-5 after:transition-all peer-checked:bg-brand-600 disabled:opacity-50"></div>
              </label>
            </div>

            {telegramSettings.enabled && (
              <div className="space-y-3">
                <div>
                  <label className="block text-sm font-medium text-surface-700 mb-1.5">
                    Telegram Chat ID (Optional)
                  </label>
                  <p className="text-xs text-surface-500 mb-2">
                    Leave empty to use default channel. Enter your personal chat ID to receive notifications directly.
                  </p>
                  <input
                    type="text"
                    value={telegramSettings.chat_id}
                    onChange={(e) => {
                      const newChatId = e.target.value
                      setTelegramSettings(prev => ({ ...prev, chat_id: newChatId }))
                    }}
                    onBlur={() => {
                      handleTelegramSettingsChange(telegramSettings.chat_id, telegramSettings.enabled)
                    }}
                    placeholder="Leave empty for default channel"
                    className="input"
                    disabled={telegramLoading}
                  />
                </div>

                <button
                  onClick={handleTestTelegram}
                  disabled={telegramLoading}
                  className="btn btn-secondary btn-md w-full disabled:opacity-50 disabled:cursor-not-allowed"
                >
                  {telegramLoading ? 'Sending...' : 'Send Test Message'}
                </button>
              </div>
            )}
          </div>
        </div>

        {/* Account Actions Section */}
        <div className="card p-6">
          <div className="flex items-center gap-2 mb-6">
            <Shield className="w-5 h-5 text-surface-400" />
            <h2 className="section-title">Account Actions</h2>
          </div>
          <div className="space-y-3">
            <button
              onClick={handleLogout}
              className="w-full flex items-center justify-between p-4 rounded-xl bg-surface-50 hover:bg-surface-100 transition-colors group"
            >
              <div className="flex items-center gap-3">
                <LogOut className="w-5 h-5 text-surface-500" />
                <div className="text-left">
                  <p className="text-sm font-medium text-surface-900">Logout</p>
                  <p className="text-xs text-surface-500">Sign out of your account</p>
                </div>
              </div>
            </button>

            <button
              onClick={handleDeleteAccount}
              className="w-full flex items-center justify-between p-4 rounded-xl bg-danger-50 hover:bg-danger-100 transition-colors group border border-danger-200"
            >
              <div className="flex items-center gap-3">
                <Trash2 className="w-5 h-5 text-danger-600" />
                <div className="text-left">
                  <p className="text-sm font-medium text-danger-900">Delete Account</p>
                  <p className="text-xs text-danger-600">Permanently delete your account and data</p>
                </div>
              </div>
            </button>
          </div>
        </div>
      </div>

      {/* Confirm Dialog */}
      <ConfirmDialog
        isOpen={confirmDialog.isOpen}
        onClose={() => setConfirmDialog({ isOpen: false })}
        onConfirm={confirmDeleteAccount}
        title="Delete Account?"
        message="Are you sure you want to delete your account? This action cannot be undone and will delete all your products and data."
        confirmText="Continue"
        cancelText="Cancel"
        variant="danger"
      />

      {/* Input Dialog for Final Confirmation */}
      <ConfirmInputDialog
        isOpen={inputDialog.isOpen}
        onClose={() => setInputDialog({ isOpen: false })}
        onConfirm={finalizeDeleteAccount}
        title="Confirm Account Deletion"
        message="This is your last chance to cancel. Type 'DELETE' to permanently delete your account."
        confirmText="Delete Account"
        cancelText="Cancel"
        inputLabel="Type DELETE to confirm"
        requiredValue="DELETE"
        variant="danger"
      />
    </div>
  )
}

export default Settings


