import { createContext, useContext, useState, useCallback } from 'react'

const NotificationContext = createContext(null)

export function NotificationProvider({ children }) {
  const [notifications, setNotifications] = useState([])

  // Calculate unread count from notifications array to keep it in sync
  const unreadCount = notifications.filter((n) => !n.read && !n.isToast).length

  const removeNotification = useCallback((id) => {
    setNotifications((prev) => prev.filter((n) => n.id !== id))
  }, [])

  const addNotification = useCallback((notification) => {
    // Check if a duplicate notification already exists
    setNotifications((prev) => {
      // For non-toast notifications, check for duplicates
      const isToast = notification.isToast || notification.type === 'toast'
      
      if (!isToast) {
        // Check for duplicates by productId (if provided) or by type + title + message
        const isDuplicate = prev.some((n) => {
          if (n.isToast) return false // Don't check against toast notifications
          
          // If both have productId, match by productId and type
          if (notification.productId && n.productId) {
            return n.productId === notification.productId && 
                   n.type === notification.type
          }
          
          // Otherwise, match by type, title, and message
          return n.type === notification.type &&
                 n.title === notification.title &&
                 n.message === notification.message
        })
        
        if (isDuplicate) {
          // Don't add duplicate non-toast notifications
          return prev
        }
      }
      
      // For toast notifications or new unique notifications, add them
      const id = Date.now().toString()
      const newNotification = {
        id,
        ...notification,
        isToast: isToast,
        read: false,
        timestamp: new Date(),
      }
      
      // Auto-remove toast notifications after 5 seconds
      if (isToast) {
        setTimeout(() => {
          removeNotification(id)
        }, 5000)
      }
      
      return [newNotification, ...prev]
    })
  }, [removeNotification])

  const markAsRead = useCallback((id) => {
    setNotifications((prev) =>
      prev.map((n) => {
        if (n.id === id && !n.read) {
          return { ...n, read: true }
        }
        return n
      })
    )
  }, [])

  const markAllAsRead = useCallback(() => {
    setNotifications((prev) =>
      prev.map((n) => ({ ...n, read: true }))
    )
  }, [])

  const clearAll = useCallback(() => {
    setNotifications([])
  }, [])

  const value = {
    notifications,
    unreadCount,
    addNotification,
    removeNotification,
    markAsRead,
    markAllAsRead,
    clearAll,
  }

  return (
    <NotificationContext.Provider value={value}>
      {children}
    </NotificationContext.Provider>
  )
}

export function useNotifications() {
  const context = useContext(NotificationContext)
  if (!context) {
    throw new Error('useNotifications must be used within a NotificationProvider')
  }
  return context
}

