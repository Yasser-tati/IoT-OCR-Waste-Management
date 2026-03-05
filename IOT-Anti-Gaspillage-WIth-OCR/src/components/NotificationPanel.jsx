import { useState, useRef, useEffect } from 'react'
import { useNotifications } from '../contexts/NotificationContext'
import { Bell, X, Check, Trash2, AlertTriangle, Clock, Package, CheckCircle } from 'lucide-react'
import { format, differenceInDays, isPast, isToday } from 'date-fns'
import { fr } from 'date-fns/locale'

function NotificationPanel() {
  const {
    notifications,
    unreadCount,
    markAsRead,
    markAllAsRead,
    removeNotification,
    clearAll,
  } = useNotifications()
  const [isOpen, setIsOpen] = useState(false)
  const panelRef = useRef(null)

  useEffect(() => {
    const handleClickOutside = (event) => {
      if (panelRef.current && !panelRef.current.contains(event.target)) {
        setIsOpen(false)
      }
    }

    if (isOpen) {
      document.addEventListener('mousedown', handleClickOutside)
      return () => document.removeEventListener('mousedown', handleClickOutside)
    }
  }, [isOpen])

  const getNotificationIcon = (type) => {
    switch (type) {
      case 'expired':
        return AlertTriangle
      case 'alert':
        return Clock
      case 'success':
        return CheckCircle
      default:
        return Package
    }
  }

  const getNotificationColor = (type) => {
    switch (type) {
      case 'expired':
        return {
          bg: 'bg-danger-50',
          border: 'border-danger-200',
          icon: 'text-danger-600',
          text: 'text-danger-700',
        }
      case 'alert':
        return {
          bg: 'bg-warning-50',
          border: 'border-warning-200',
          icon: 'text-warning-600',
          text: 'text-warning-700',
        }
      case 'success':
        return {
          bg: 'bg-success-50',
          border: 'border-success-200',
          icon: 'text-success-600',
          text: 'text-success-700',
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

  const handleNotificationClick = (notification) => {
    if (!notification.read) {
      markAsRead(notification.id)
    }
    if (notification.onClick) {
      notification.onClick()
      setIsOpen(false)
    }
  }

  return (
    <div className="relative" ref={panelRef}>
      <button
        onClick={() => setIsOpen(!isOpen)}
        className="btn btn-ghost p-2 relative"
        aria-label="Notifications"
      >
        <Bell className="w-5 h-5 text-surface-500" />
        {unreadCount > 0 && (
          <span className="absolute top-1.5 right-1.5 w-2 h-2 bg-danger-500 rounded-full ring-2 ring-white" />
        )}
        {unreadCount > 0 && (
          <span className="absolute -top-1 -right-1 min-w-[18px] h-[18px] px-1.5 bg-danger-500 text-white text-[10px] font-bold rounded-full flex items-center justify-center">
            {unreadCount > 99 ? '99+' : unreadCount}
          </span>
        )}
      </button>

      {isOpen && (
        <div className="absolute right-0 top-full mt-2 w-96 max-w-[calc(100vw-2rem)] bg-white rounded-2xl shadow-xl border border-surface-200 overflow-hidden z-50 animate-slide-up">
          {/* Header */}
          <div className="px-5 py-4 border-b border-surface-200 flex items-center justify-between bg-surface-50">
            <div className="flex items-center gap-2">
              <Bell className="w-5 h-5 text-surface-600" />
              <h3 className="text-sm font-semibold text-surface-900">
                Notifications
                {unreadCount > 0 && (
                  <span className="ml-2 text-xs font-normal text-surface-500">
                    ({unreadCount} new)
                  </span>
                )}
              </h3>
            </div>
            <div className="flex items-center gap-1">
              {unreadCount > 0 && (
                <button
                  onClick={markAllAsRead}
                  className="p-1.5 rounded-lg hover:bg-surface-200 transition-colors"
                  title="Mark all as read"
                >
                  <Check className="w-4 h-4 text-surface-600" />
                </button>
              )}
              {notifications.length > 0 && (
                <button
                  onClick={clearAll}
                  className="p-1.5 rounded-lg hover:bg-surface-200 transition-colors"
                  title="Clear all"
                >
                  <Trash2 className="w-4 h-4 text-surface-600" />
                </button>
              )}
            </div>
          </div>

          {/* Notifications list */}
          <div className="max-h-[500px] overflow-y-auto">
            {notifications.length === 0 ? (
              <div className="p-8 text-center">
                <div className="w-12 h-12 rounded-xl bg-surface-100 flex items-center justify-center mx-auto mb-3">
                  <Bell className="w-6 h-6 text-surface-400" />
                </div>
                <p className="text-sm font-medium text-surface-700 mb-1">
                  No notifications
                </p>
                <p className="text-xs text-surface-400">
                  You're all caught up!
                </p>
              </div>
            ) : (
              <div className="divide-y divide-surface-100">
                {notifications.map((notification) => {
                  const Icon = getNotificationIcon(notification.type)
                  const colors = getNotificationColor(notification.type)
                  const isUnread = !notification.read

                  return (
                    <div
                      key={notification.id}
                      onClick={() => handleNotificationClick(notification)}
                      className={`px-5 py-4 cursor-pointer transition-colors ${
                        isUnread ? 'bg-brand-50/30' : 'hover:bg-surface-50'
                      }`}
                    >
                      <div className="flex items-start gap-3">
                        <div
                          className={`w-10 h-10 rounded-xl flex items-center justify-center flex-shrink-0 ${colors.bg} border ${colors.border}`}
                        >
                          <Icon className={`w-5 h-5 ${colors.icon}`} />
                        </div>
                        <div className="flex-1 min-w-0">
                          <div className="flex items-start justify-between gap-2 mb-1">
                            <p
                              className={`text-sm font-semibold ${colors.text} ${
                                isUnread ? '' : 'text-surface-700'
                              }`}
                            >
                              {notification.title}
                            </p>
                            {isUnread && (
                              <div className="w-2 h-2 bg-brand-500 rounded-full flex-shrink-0 mt-1.5" />
                            )}
                          </div>
                          <p className="text-xs text-surface-600 mb-2 line-clamp-2">
                            {notification.message}
                          </p>
                          <div className="flex items-center justify-between">
                            <span className="text-[10px] text-surface-400">
                              {format(notification.timestamp, 'MMM d, HH:mm', {
                                locale: fr,
                              })}
                            </span>
                            <button
                              onClick={(e) => {
                                e.stopPropagation()
                                removeNotification(notification.id)
                              }}
                              className="p-1 rounded hover:bg-surface-200 transition-colors"
                              title="Remove"
                            >
                              <X className="w-3 h-3 text-surface-400" />
                            </button>
                          </div>
                        </div>
                      </div>
                    </div>
                  )
                })}
              </div>
            )}
          </div>
        </div>
      )}
    </div>
  )
}

export default NotificationPanel

