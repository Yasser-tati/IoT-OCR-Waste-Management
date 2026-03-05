import { useEffect } from 'react'
import { format, differenceInDays, isPast, isToday } from 'date-fns'
import { fr } from 'date-fns/locale'
import { X, Calendar, AlertTriangle, CheckCircle, Clock } from 'lucide-react'
import RecommendationText from './RecommendationText'

function ProductModal({ product, isOpen, onClose }) {
  if (!isOpen || !product) return null

  const expirationDate = new Date(product.expiration_date)
  const daysRemaining = differenceInDays(expirationDate, new Date())
  const isExpired = isPast(expirationDate) && !isToday(expirationDate)

  const getStatus = () => {
    if (isExpired) return {
      label: 'Expired',
      badge: 'badge-danger',
      icon: AlertTriangle,
      iconColor: 'text-danger-600',
      bg: 'bg-danger-50',
      border: 'border-danger-200',
    }
    if (daysRemaining <= 3) return {
      label: `${daysRemaining} day${daysRemaining > 1 ? 's' : ''} left`,
      badge: 'badge-warning',
      icon: Clock,
      iconColor: 'text-warning-600',
      bg: 'bg-warning-50',
      border: 'border-warning-200',
    }
    return {
      label: `${daysRemaining} day${daysRemaining > 1 ? 's' : ''} left`,
      badge: 'badge-success',
      icon: CheckCircle,
      iconColor: 'text-success-600',
      bg: 'bg-success-50',
      border: 'border-success-200',
    }
  }

  const status = getStatus()
  const StatusIcon = status.icon

  // Close on Escape key
  useEffect(() => {
    const handleEscape = (e) => {
      if (e.key === 'Escape') onClose()
    }
    if (isOpen) {
      document.addEventListener('keydown', handleEscape)
      document.body.style.overflow = 'hidden'
    }
    return () => {
      document.removeEventListener('keydown', handleEscape)
      document.body.style.overflow = 'unset'
    }
  }, [isOpen, onClose])

  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center p-4 animate-fade-in"
      onClick={onClose}
    >
      {/* Backdrop */}
      <div className="absolute inset-0 bg-black/60 backdrop-blur-sm" />

      {/* Modal */}
      <div
        className="relative w-full max-w-3xl max-h-[90vh] bg-white rounded-2xl shadow-modal overflow-hidden animate-scale-in"
        onClick={(e) => e.stopPropagation()}
      >
        {/* Header */}
        <div className="flex items-center justify-between p-6 border-b border-surface-200">
          <div className="flex items-center gap-3">
            <h2 className="text-xl font-bold text-surface-900">{product.name}</h2>
            <span className={`badge ${status.badge}`}>
              <StatusIcon className="w-3.5 h-3.5" />
              {status.label}
            </span>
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
        <div className="overflow-y-auto max-h-[calc(90vh-80px)]">
          {/* Image */}
          {product.image_url && (
            <div className="w-full h-64 sm:h-80 bg-surface-100 overflow-hidden">
              <img
                src={product.image_url}
                alt={product.name}
                className="w-full h-full object-contain"
                onError={(e) => {
                  e.target.style.display = 'none'
                  e.target.parentElement.classList.add('flex', 'items-center', 'justify-center')
                  e.target.parentElement.innerHTML = '<p class="text-surface-400">Image not available</p>'
                }}
              />
            </div>
          )}

          {/* Details */}
          <div className="p-6 space-y-6">
            {/* Product Details Section */}
            <div className="space-y-4">
              <h3 className="text-sm font-semibold text-surface-700 uppercase tracking-wide">
                Product Details
              </h3>
              
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                <div className="flex items-center gap-3 p-4 rounded-xl bg-surface-50 border border-surface-200">
                  <Calendar className="w-5 h-5 text-surface-400 flex-shrink-0" />
                  <div>
                    <p className="text-xs text-surface-500 mb-0.5">Expiration Date</p>
                    <p className="text-sm font-semibold text-surface-900">
                      {format(expirationDate, 'd MMMM yyyy', { locale: fr })}
                    </p>
                  </div>
                </div>

                {product.scanned_at && (
                  <div className="flex items-center gap-3 p-4 rounded-xl bg-surface-50 border border-surface-200">
                    <Clock className="w-5 h-5 text-surface-400 flex-shrink-0" />
                    <div>
                      <p className="text-xs text-surface-500 mb-0.5">Scanned At</p>
                      <p className="text-sm font-semibold text-surface-900">
                        {format(new Date(product.scanned_at), 'd MMM yyyy, HH:mm', { locale: fr })}
                      </p>
                    </div>
                  </div>
                )}
              </div>
            </div>

            {/* LLM Response Section */}
            {product.recommendation ? (
              <div className="space-y-4">
                <h3 className="text-sm font-semibold text-surface-700 uppercase tracking-wide">
                  AI Recommendation
                </h3>
                <div className={`rounded-xl p-6 ${status.bg} border ${status.border}`}>
                  <RecommendationText
                    text={product.recommendation}
                    className="text-sm text-surface-700 leading-relaxed"
                  />
                </div>
              </div>
            ) : (
              <div className="space-y-4">
                <h3 className="text-sm font-semibold text-surface-700 uppercase tracking-wide">
                  AI Recommendation
                </h3>
                <div className="rounded-xl p-6 bg-surface-50 border border-surface-200">
                  <p className="text-sm text-surface-500 italic">
                    No recommendation available for this product.
                  </p>
                </div>
              </div>
            )}
          </div>
        </div>
      </div>
    </div>
  )
}

export default ProductModal

