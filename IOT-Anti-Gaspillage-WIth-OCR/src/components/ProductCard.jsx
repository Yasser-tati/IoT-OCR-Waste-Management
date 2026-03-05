import { format, differenceInDays, isPast, isToday, isTomorrow } from 'date-fns'
import { fr } from 'date-fns/locale'
import { Trash2, Calendar, AlertTriangle, CheckCircle, Clock, Square, CheckSquare } from 'lucide-react'
import RecommendationText from './RecommendationText'

function ProductCard({ product, onDelete, onClick, selectionMode = false, isSelected = false, onToggleSelect }) {
  const expirationDate = new Date(product.expiration_date)
  const daysRemaining = differenceInDays(expirationDate, new Date())
  const isExpired = isPast(expirationDate) && !isToday(expirationDate)
  const expiresToday = isToday(expirationDate)
  const expiresTomorrow = isTomorrow(expirationDate)

  const getStatus = () => {
    if (isExpired) return {
      label: 'Expired',
      badge: 'badge-danger',
      icon: AlertTriangle,
      accent: 'border-danger-200',
      ring: 'ring-danger-100',
      iconColor: 'text-danger-600',
      bg: 'bg-danger-50',
    }
    if (expiresToday || daysRemaining <= 3) return {
      label: expiresToday ? 'Expires Today' :
             expiresTomorrow ? 'Expires Tomorrow' :
             `${daysRemaining} day${daysRemaining > 1 ? 's' : ''} left`,
      badge: 'badge-warning',
      icon: Clock,
      accent: 'border-warning-200',
      ring: 'ring-warning-100',
      iconColor: 'text-warning-600',
      bg: 'bg-warning-50',
    }
    return {
      label: `${daysRemaining} day${daysRemaining > 1 ? 's' : ''} left`,
      badge: 'badge-success',
      icon: CheckCircle,
      accent: 'border-surface-200/60',
      ring: 'ring-surface-100',
      iconColor: 'text-success-600',
      bg: 'bg-success-50',
    }
  }

  const status = getStatus()
  const StatusIcon = status.icon

  return (
    <div 
      className={`card card-hover overflow-hidden group border ${status.accent} ${selectionMode ? (isSelected ? 'ring-2 ring-brand-500' : '') : 'cursor-pointer'} relative`}
      onClick={!selectionMode ? onClick : undefined}
    >
      {/* Selection checkbox overlay */}
      {selectionMode && (
        <div className="absolute top-3 right-3 z-10">
          <button
            onClick={(e) => {
              e.stopPropagation()
              onToggleSelect()
            }}
            className={`w-6 h-6 rounded-md flex items-center justify-center transition-all ${
              isSelected 
                ? 'bg-brand-600 text-white' 
                : 'bg-white/90 backdrop-blur-sm text-surface-400 hover:bg-white hover:text-surface-600'
            } shadow-sm`}
          >
            {isSelected ? (
              <CheckSquare className="w-4 h-4" />
            ) : (
              <Square className="w-4 h-4" />
            )}
          </button>
        </div>
      )}

      {/* Image */}
      {product.image_url && (
        <div className="h-44 bg-surface-100 overflow-hidden relative">
          <img
            src={product.image_url}
            alt={product.name}
            className="w-full h-full object-cover group-hover:scale-105 transition-transform duration-500"
            onError={(e) => { e.target.style.display = 'none' }}
          />
          {/* Status badge overlay */}
          <div className="absolute top-3 left-3">
            <span className={`badge ${status.badge}`}>
              <StatusIcon className="w-3 h-3" />
              {status.label}
            </span>
          </div>
        </div>
      )}

      {/* Content */}
      <div className="p-5">
        <div className="flex items-start justify-between gap-2 mb-3">
          <h3 className="text-sm font-semibold text-surface-900 leading-snug line-clamp-2">
            {product.name}
          </h3>
          {!selectionMode && (
            <button
              onClick={(e) => {
                e.stopPropagation()
                onDelete(product.id)
              }}
              className="flex-shrink-0 w-7 h-7 rounded-lg flex items-center justify-center text-surface-300 hover:text-danger-600 hover:bg-danger-50 transition-all"
              aria-label="Delete"
            >
              <Trash2 className="w-3.5 h-3.5" />
            </button>
          )}
        </div>

        {/* Date */}
        <div className="flex items-center gap-2 text-surface-500 mb-3">
          <Calendar className="w-3.5 h-3.5 flex-shrink-0" />
          <span className="text-xs font-medium">
            {format(expirationDate, 'd MMMM yyyy', { locale: fr })}
          </span>
        </div>

        {/* Status (inline if no image) */}
        {!product.image_url && (
          <div className="mb-3">
            <span className={`badge ${status.badge}`}>
              <StatusIcon className="w-3 h-3" />
              {status.label}
            </span>
          </div>
        )}

        {/* Recommendation */}
        {product.recommendation && (
          <div className={`rounded-lg px-3 py-2.5 ${status.bg} max-h-48 overflow-y-auto`}>
            <RecommendationText 
              text={product.recommendation} 
              className="text-xs text-surface-600"
            />
          </div>
        )}
      </div>
    </div>
  )
}

export default ProductCard
