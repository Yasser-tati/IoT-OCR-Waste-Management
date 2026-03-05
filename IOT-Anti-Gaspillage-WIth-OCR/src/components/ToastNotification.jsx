import { useEffect } from 'react'
import { useNotifications } from '../contexts/NotificationContext'
import { X, CheckCircle, AlertTriangle, Clock, Info } from 'lucide-react'

function ToastNotification({ notification }) {
  const { removeNotification } = useNotifications()

  useEffect(() => {
    const timer = setTimeout(() => {
      removeNotification(notification.id)
    }, 5000)

    return () => clearTimeout(timer)
  }, [notification.id, removeNotification])

  const getIcon = () => {
    switch (notification.type) {
      case 'success':
        return CheckCircle
      case 'error':
      case 'expired':
        return AlertTriangle
      case 'warning':
      case 'alert':
        return Clock
      default:
        return Info
    }
  }

  const getColors = () => {
    switch (notification.type) {
      case 'success':
        return {
          bg: 'bg-success-50',
          border: 'border-success-200',
          icon: 'text-success-600',
          text: 'text-success-700',
        }
      case 'error':
      case 'expired':
        return {
          bg: 'bg-danger-50',
          border: 'border-danger-200',
          icon: 'text-danger-600',
          text: 'text-danger-700',
        }
      case 'warning':
      case 'alert':
        return {
          bg: 'bg-warning-50',
          border: 'border-warning-200',
          icon: 'text-warning-600',
          text: 'text-warning-700',
        }
      default:
        return {
          bg: 'bg-surface-50',
          border: 'border-surface-200',
          icon: 'text-surface-600',
          text: 'text-surface-700',
        }
    }
  }

  const Icon = getIcon()
  const colors = getColors()

  return (
    <div
      className={`${colors.bg} border ${colors.border} rounded-xl p-4 shadow-lg min-w-[320px] max-w-md animate-slide-up`}
    >
      <div className="flex items-start gap-3">
        <div
          className={`w-9 h-9 rounded-lg flex items-center justify-center flex-shrink-0 ${colors.bg}`}
        >
          <Icon className={`w-5 h-5 ${colors.icon}`} />
        </div>
        <div className="flex-1 min-w-0">
          <p className={`text-sm font-semibold ${colors.text} mb-1`}>
            {notification.title}
          </p>
          {notification.message && (
            <p className="text-xs text-surface-600">{notification.message}</p>
          )}
        </div>
        <button
          onClick={() => removeNotification(notification.id)}
          className="p-1 rounded-lg hover:bg-surface-200 transition-colors flex-shrink-0"
          aria-label="Close"
        >
          <X className="w-4 h-4 text-surface-400" />
        </button>
      </div>
    </div>
  )
}

function ToastContainer() {
  const { notifications } = useNotifications()
  const toastNotifications = notifications.filter((n) => n.isToast)

  if (toastNotifications.length === 0) return null

  return (
    <div className="fixed top-20 right-4 z-50 space-y-3 flex flex-col items-end">
      {toastNotifications.map((notification) => (
        <ToastNotification key={notification.id} notification={notification} />
      ))}
    </div>
  )
}

export default ToastContainer

