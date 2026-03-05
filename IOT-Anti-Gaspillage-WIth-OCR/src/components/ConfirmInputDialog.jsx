import { useState, useEffect } from 'react'
import { AlertTriangle, X } from 'lucide-react'

function ConfirmInputDialog({ isOpen, onClose, onConfirm, title, message, confirmText = 'Confirm', cancelText = 'Cancel', inputLabel, requiredValue, variant = 'danger' }) {
  const [inputValue, setInputValue] = useState('')

  useEffect(() => {
    if (isOpen) {
      setInputValue('')
    }
  }, [isOpen])

  // Close on Escape key
  useEffect(() => {
    if (!isOpen) return
    
    const handleEscape = (e) => {
      if (e.key === 'Escape') onClose()
    }
    
    document.addEventListener('keydown', handleEscape)
    document.body.style.overflow = 'hidden'
    
    return () => {
      document.removeEventListener('keydown', handleEscape)
      document.body.style.overflow = 'unset'
    }
  }, [isOpen, onClose])

  if (!isOpen) return null

  const handleConfirm = () => {
    if (requiredValue && inputValue !== requiredValue) {
      return
    }
    onConfirm()
    onClose()
  }

  const variantStyles = {
    danger: {
      icon: 'text-danger-600',
      iconBg: 'bg-danger-50',
      button: 'btn-danger',
    },
    warning: {
      icon: 'text-warning-600',
      iconBg: 'bg-warning-50',
      button: 'bg-warning-600 hover:bg-warning-700 focus-visible:ring-warning-500',
    },
    info: {
      icon: 'text-brand-600',
      iconBg: 'bg-brand-50',
      button: 'btn-primary',
    },
  }

  const styles = variantStyles[variant] || variantStyles.danger
  const isValid = !requiredValue || inputValue === requiredValue

  return (
    <div
      className="fixed inset-0 z-[100] flex items-center justify-center p-4 animate-fade-in"
      onClick={onClose}
    >
      {/* Backdrop */}
      <div className="absolute inset-0 bg-black/60 backdrop-blur-sm" />

      {/* Modal */}
      <div
        className="relative w-full max-w-md bg-white rounded-2xl shadow-modal overflow-hidden animate-scale-in"
        onClick={(e) => e.stopPropagation()}
      >
        {/* Header */}
        <div className="flex items-center justify-between p-6 border-b border-surface-200">
          <div className="flex items-center gap-3">
            <div className={`w-10 h-10 rounded-xl ${styles.iconBg} flex items-center justify-center`}>
              <AlertTriangle className={`w-5 h-5 ${styles.icon}`} />
            </div>
            <h2 className="text-lg font-semibold text-surface-900">{title}</h2>
          </div>
          <button
            onClick={onClose}
            className="w-8 h-8 rounded-lg flex items-center justify-center text-surface-400 hover:text-surface-700 hover:bg-surface-100 transition-all"
            aria-label="Close"
          >
            <X className="w-5 h-5" />
          </button>
        </div>

        {/* Content */}
        <div className="p-6 space-y-4">
          <p className="text-sm text-surface-600 leading-relaxed">{message}</p>
          {inputLabel && (
            <div>
              <label className="block text-sm font-medium text-surface-700 mb-2">
                {inputLabel}
              </label>
              <input
                type="text"
                value={inputValue}
                onChange={(e) => setInputValue(e.target.value)}
                onKeyDown={(e) => {
                  if (e.key === 'Enter' && isValid) {
                    handleConfirm()
                  }
                }}
                className="input"
                placeholder={requiredValue ? `Type "${requiredValue}"` : ''}
                autoFocus
              />
              {requiredValue && inputValue && !isValid && (
                <p className="mt-2 text-xs text-danger-600">
                  Please type "{requiredValue}" exactly to confirm
                </p>
              )}
            </div>
          )}
        </div>

        {/* Footer */}
        <div className="flex items-center justify-end gap-3 p-6 border-t border-surface-200 bg-surface-50">
          <button
            onClick={onClose}
            className="btn btn-secondary btn-md"
          >
            {cancelText}
          </button>
          <button
            onClick={handleConfirm}
            disabled={!isValid}
            className={`btn btn-md ${styles.button} disabled:opacity-50 disabled:cursor-not-allowed`}
          >
            {confirmText}
          </button>
        </div>
      </div>
    </div>
  )
}

export default ConfirmInputDialog

