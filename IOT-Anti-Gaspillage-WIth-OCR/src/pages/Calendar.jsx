import { useState, useEffect, useMemo } from 'react'
import {
  Calendar as CalendarIcon,
  ChevronLeft,
  ChevronRight,
  Package,
  AlertTriangle,
  Clock,
  CheckCircle,
  Grid3x3,
  CalendarDays,
  Calendar,
} from 'lucide-react'
import { format, startOfMonth, endOfMonth, eachDayOfInterval, isSameMonth, isSameDay, isToday, startOfWeek, endOfWeek, addDays, addMonths, subMonths, differenceInDays, isPast, isTomorrow, startOfDay } from 'date-fns'
import { fr } from 'date-fns/locale'
import api from '../services/api'

const VIEWS = {
  MONTH: 'month',
  WEEK: 'week',
  DAY: 'day',
}

function CalendarPage() {
  const [products, setProducts] = useState([])
  const [loading, setLoading] = useState(true)
  const [currentDate, setCurrentDate] = useState(new Date())
  const [view, setView] = useState(VIEWS.MONTH)
  const [selectedDate, setSelectedDate] = useState(new Date())

  useEffect(() => {
    loadProducts()
  }, [])

  const loadProducts = async () => {
    try {
      setLoading(true)
      const data = await api.getProducts()
      setProducts(data.products || [])
    } catch (error) {
      console.error('Error loading products:', error)
    } finally {
      setLoading(false)
    }
  }

  // Group products by expiry date
  const productsByDate = useMemo(() => {
    const grouped = {}
    products.forEach((product) => {
      const expDate = new Date(product.expiration_date)
      const dateKey = format(startOfDay(expDate), 'yyyy-MM-dd')
      if (!grouped[dateKey]) {
        grouped[dateKey] = []
      }
      grouped[dateKey].push(product)
    })
    return grouped
  }, [products])

  // Get product status for color coding
  const getProductStatus = (product) => {
    const expDate = new Date(product.expiration_date)
    const now = new Date()
    const days = differenceInDays(expDate, now)
    
    // Only mark as expired if the date is in the past (not today or tomorrow)
    const isExpired = isPast(expDate) && !isToday(expDate)
    const expiresToday = isToday(expDate)
    const expiresTomorrow = isTomorrow(expDate)
    
    if (isExpired) return 'expired'
    // Items expiring today or tomorrow, or within 3 days should show as alert (warning)
    if (expiresToday || expiresTomorrow || days <= 3) return 'alert'
    return 'valid'
  }

  const getStatusColor = (status) => {
    switch (status) {
      case 'expired':
        return 'bg-danger-100 text-danger-700 border-danger-200'
      case 'alert':
        return 'bg-warning-100 text-warning-700 border-warning-200'
      default:
        return 'bg-success-100 text-success-700 border-success-200'
    }
  }

  const getStatusIcon = (status) => {
    switch (status) {
      case 'expired':
        return AlertTriangle
      case 'alert':
        return Clock
      default:
        return CheckCircle
    }
  }

  // Navigation
  const goToPrevious = () => {
    if (view === VIEWS.MONTH) {
      setCurrentDate(subMonths(currentDate, 1))
    } else if (view === VIEWS.WEEK) {
      setCurrentDate(addDays(currentDate, -7))
    } else {
      setCurrentDate(addDays(currentDate, -1))
    }
  }

  const goToNext = () => {
    if (view === VIEWS.MONTH) {
      setCurrentDate(addMonths(currentDate, 1))
    } else if (view === VIEWS.WEEK) {
      setCurrentDate(addDays(currentDate, 7))
    } else {
      setCurrentDate(addDays(currentDate, 1))
    }
  }

  const goToToday = () => {
    const today = new Date()
    setCurrentDate(today)
    setSelectedDate(today)
  }

  // Month view
  const monthDays = useMemo(() => {
    const monthStart = startOfMonth(currentDate)
    const monthEnd = endOfMonth(currentDate)
    const calendarStart = startOfWeek(monthStart, { weekStartsOn: 1 })
    const calendarEnd = endOfWeek(monthEnd, { weekStartsOn: 1 })
    return eachDayOfInterval({ start: calendarStart, end: calendarEnd })
  }, [currentDate])

  // Week view
  const weekDays = useMemo(() => {
    const weekStart = startOfWeek(currentDate, { weekStartsOn: 1 })
    return Array.from({ length: 7 }, (_, i) => addDays(weekStart, i))
  }, [currentDate])

  // Get products for a specific date
  const getProductsForDate = (date) => {
    const dateKey = format(startOfDay(date), 'yyyy-MM-dd')
    return productsByDate[dateKey] || []
  }

  // Render month view
  const renderMonthView = () => {
    const weekDays = ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun']
    
    return (
      <div className="card overflow-hidden">
        <div className="grid grid-cols-7 border-b border-surface-200">
          {weekDays.map((day) => (
            <div key={day} className="px-4 py-3 text-center text-xs font-semibold text-surface-500 uppercase tracking-wider bg-surface-50">
              {day}
            </div>
          ))}
        </div>
        <div className="grid grid-cols-7">
          {monthDays.map((day, idx) => {
            const dayProducts = getProductsForDate(day)
            const isCurrentMonth = isSameMonth(day, currentDate)
            const isCurrentDay = isToday(day)
            const isSelected = isSameDay(day, selectedDate)

            return (
              <div
                key={idx}
                onClick={() => setSelectedDate(day)}
                className={`
                  min-h-[120px] border-r border-b border-surface-200 p-2
                  ${isCurrentMonth ? 'bg-white' : 'bg-surface-50'}
                  ${isCurrentDay ? 'ring-2 ring-brand-500' : ''}
                  ${isSelected ? 'bg-brand-50' : ''}
                  hover:bg-surface-50 cursor-pointer transition-colors
                `}
              >
                <div className={`text-sm font-medium mb-1 ${
                  isCurrentMonth ? 'text-surface-900' : 'text-surface-400'
                } ${isCurrentDay ? 'text-brand-600' : ''}`}>
                  {format(day, 'd')}
                </div>
                <div className="space-y-1">
                  {dayProducts.slice(0, 3).map((product) => {
                    const status = getProductStatus(product)
                    const StatusIcon = getStatusIcon(status)
                    return (
                      <div
                        key={product.id}
                        className={`text-xs px-2 py-1 rounded border truncate ${getStatusColor(status)}`}
                        title={product.name}
                      >
                        <div className="flex items-center gap-1">
                          <StatusIcon className="w-3 h-3 flex-shrink-0" />
                          <span className="truncate">{product.name}</span>
                        </div>
                      </div>
                    )
                  })}
                  {dayProducts.length > 3 && (
                    <div className="text-xs text-surface-500 px-2">
                      +{dayProducts.length - 3} more
                    </div>
                  )}
                </div>
              </div>
            )
          })}
        </div>
      </div>
    )
  }

  // Render week view
  const renderWeekView = () => {
    return (
      <div className="card overflow-hidden">
        <div className="grid grid-cols-7 border-b border-surface-200">
          {weekDays.map((day) => {
            const dayProducts = getProductsForDate(day)
            const isCurrentDay = isToday(day)
            const isSelected = isSameDay(day, selectedDate)

            return (
              <div
                key={format(day, 'yyyy-MM-dd')}
                onClick={() => setSelectedDate(day)}
                className={`
                  border-r border-surface-200 p-4
                  ${isCurrentDay ? 'bg-brand-50 ring-2 ring-brand-500' : ''}
                  ${isSelected && !isCurrentDay ? 'bg-surface-50' : ''}
                  hover:bg-surface-50 cursor-pointer transition-colors
                  ${day.getDay() === 0 || day.getDay() === 6 ? 'bg-surface-50/50' : ''}
                `}
              >
                <div className={`text-sm font-medium mb-2 ${
                  isCurrentDay ? 'text-brand-600' : 'text-surface-700'
                }`}>
                  {format(day, 'EEE', { locale: fr })}
                </div>
                <div className="text-lg font-bold text-surface-900 mb-3">
                  {format(day, 'd')}
                </div>
                <div className="space-y-2">
                  {dayProducts.map((product) => {
                    const status = getProductStatus(product)
                    const StatusIcon = getStatusIcon(status)
                    return (
                      <div
                        key={product.id}
                        className={`text-xs px-2 py-1.5 rounded border ${getStatusColor(status)}`}
                      >
                        <div className="flex items-center gap-1.5">
                          <StatusIcon className="w-3 h-3 flex-shrink-0" />
                          <span className="truncate font-medium">{product.name}</span>
                        </div>
                        <div className="text-[10px] mt-0.5 opacity-75">
                          {format(new Date(product.expiration_date), 'HH:mm')}
                        </div>
                      </div>
                    )
                  })}
                  {dayProducts.length === 0 && (
                    <div className="text-xs text-surface-400 text-center py-2">
                      No products
                    </div>
                  )}
                </div>
              </div>
            )
          })}
        </div>
      </div>
    )
  }

  // Render day view
  const renderDayView = () => {
    const dayProducts = getProductsForDate(selectedDate)
    const isCurrentDay = isToday(selectedDate)

    // Group products by status
    const groupedProducts = {
      expired: [],
      alert: [],
      valid: [],
    }

    dayProducts.forEach((product) => {
      const status = getProductStatus(product)
      groupedProducts[status].push(product)
    })

    return (
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Expired Products */}
        <div className="card overflow-hidden border-danger-200">
          <div className="px-6 py-4 border-b border-danger-200 bg-danger-50 flex items-center gap-2">
            <AlertTriangle className="w-5 h-5 text-danger-600" />
            <h3 className="text-sm font-semibold text-danger-900">Expired</h3>
            <span className="ml-auto text-xs font-medium text-danger-700 bg-danger-100 px-2 py-1 rounded-full">
              {groupedProducts.expired.length}
            </span>
          </div>
          <div className="p-4 space-y-2">
            {groupedProducts.expired.length > 0 ? (
              groupedProducts.expired.map((product) => (
                <div
                  key={product.id}
                  className="p-3 rounded-lg border border-danger-200 bg-danger-50"
                >
                  <div className="font-medium text-sm text-danger-900">{product.name}</div>
                  <div className="text-xs text-danger-600 mt-1">
                    Expired {format(new Date(product.expiration_date), 'd MMM yyyy', { locale: fr })}
                  </div>
                </div>
              ))
            ) : (
              <div className="text-sm text-surface-400 text-center py-4">No expired products</div>
            )}
          </div>
        </div>

        {/* Near Expiry Products */}
        <div className="card overflow-hidden border-warning-200">
          <div className="px-6 py-4 border-b border-warning-200 bg-warning-50 flex items-center gap-2">
            <Clock className="w-5 h-5 text-warning-600" />
            <h3 className="text-sm font-semibold text-warning-900">Near Expiry</h3>
            <span className="ml-auto text-xs font-medium text-warning-700 bg-warning-100 px-2 py-1 rounded-full">
              {groupedProducts.alert.length}
            </span>
          </div>
          <div className="p-4 space-y-2">
            {groupedProducts.alert.length > 0 ? (
              groupedProducts.alert.map((product) => {
                const days = differenceInDays(new Date(product.expiration_date), new Date())
                return (
                  <div
                    key={product.id}
                    className="p-3 rounded-lg border border-warning-200 bg-warning-50"
                  >
                    <div className="font-medium text-sm text-warning-900">{product.name}</div>
                    <div className="text-xs text-warning-600 mt-1">
                      {days === 0 ? 'Expires today' : `${days} day${days !== 1 ? 's' : ''} remaining`}
                    </div>
                  </div>
                )
              })
            ) : (
              <div className="text-sm text-surface-400 text-center py-4">No products near expiry</div>
            )}
          </div>
        </div>

        {/* Valid Products */}
        <div className="card overflow-hidden border-success-200">
          <div className="px-6 py-4 border-b border-success-200 bg-success-50 flex items-center gap-2">
            <CheckCircle className="w-5 h-5 text-success-600" />
            <h3 className="text-sm font-semibold text-success-900">Valid</h3>
            <span className="ml-auto text-xs font-medium text-success-700 bg-success-100 px-2 py-1 rounded-full">
              {groupedProducts.valid.length}
            </span>
          </div>
          <div className="p-4 space-y-2">
            {groupedProducts.valid.length > 0 ? (
              groupedProducts.valid.map((product) => {
                const days = differenceInDays(new Date(product.expiration_date), new Date())
                return (
                  <div
                    key={product.id}
                    className="p-3 rounded-lg border border-success-200 bg-success-50"
                  >
                    <div className="font-medium text-sm text-success-900">{product.name}</div>
                    <div className="text-xs text-success-600 mt-1">
                      {days} day{days !== 1 ? 's' : ''} remaining
                    </div>
                  </div>
                )
              })
            ) : (
              <div className="text-sm text-surface-400 text-center py-4">No valid products</div>
            )}
          </div>
        </div>
      </div>
    )
  }

  return (
    <div className="space-y-8 animate-fade-in">
      {/* Page Header */}
      <div>
        <h1 className="text-2xl lg:text-3xl font-bold text-surface-900 tracking-tight">
          Calendar View
        </h1>
        <p className="mt-1 text-surface-500 text-sm">
          View expiring products by day, week, or month
        </p>
      </div>

      {/* Controls */}
      <div className="card p-4">
        <div className="flex flex-col sm:flex-row items-start sm:items-center justify-between gap-4">
          {/* View Toggle */}
          <div className="flex items-center gap-2">
            <button
              onClick={() => setView(VIEWS.MONTH)}
              className={`btn btn-sm ${view === VIEWS.MONTH ? 'btn-primary' : 'btn-secondary'}`}
            >
              <Grid3x3 className="w-4 h-4" />
              Month
            </button>
            <button
              onClick={() => setView(VIEWS.WEEK)}
              className={`btn btn-sm ${view === VIEWS.WEEK ? 'btn-primary' : 'btn-secondary'}`}
            >
              <CalendarDays className="w-4 h-4" />
              Week
            </button>
            <button
              onClick={() => setView(VIEWS.DAY)}
              className={`btn btn-sm ${view === VIEWS.DAY ? 'btn-primary' : 'btn-secondary'}`}
            >
              <Calendar className="w-4 h-4" />
              Day
            </button>
          </div>

          {/* Date Navigation */}
          <div className="flex items-center gap-3">
            <button
              onClick={goToPrevious}
              className="btn btn-sm btn-secondary"
              aria-label="Previous"
            >
              <ChevronLeft className="w-4 h-4" />
            </button>
            <div className="text-center min-w-[200px]">
              <div className="text-sm font-semibold text-surface-900">
                {view === VIEWS.MONTH && format(currentDate, 'MMMM yyyy', { locale: fr })}
                {view === VIEWS.WEEK && (
                  <>
                    {format(weekDays[0], 'd MMM', { locale: fr })} - {format(weekDays[6], 'd MMM yyyy', { locale: fr })}
                  </>
                )}
                {view === VIEWS.DAY && format(selectedDate, 'EEEE d MMMM yyyy', { locale: fr })}
              </div>
            </div>
            <button
              onClick={goToNext}
              className="btn btn-sm btn-secondary"
              aria-label="Next"
            >
              <ChevronRight className="w-4 h-4" />
            </button>
            <button
              onClick={goToToday}
              className="btn btn-sm btn-secondary"
            >
              Today
            </button>
          </div>
        </div>
      </div>

      {/* Calendar View */}
      {loading ? (
        <div className="card p-12 text-center">
          <div className="text-surface-400">Loading calendar...</div>
        </div>
      ) : (
        <>
          {view === VIEWS.MONTH && renderMonthView()}
          {view === VIEWS.WEEK && renderWeekView()}
          {view === VIEWS.DAY && renderDayView()}
        </>
      )}

      {/* Legend */}
      <div className="card p-4">
        <div className="flex flex-wrap items-center gap-6 text-sm">
          <div className="flex items-center gap-2">
            <div className="w-4 h-4 rounded bg-danger-100 border border-danger-200"></div>
            <span className="text-surface-700">Expired</span>
          </div>
          <div className="flex items-center gap-2">
            <div className="w-4 h-4 rounded bg-warning-100 border border-warning-200"></div>
            <span className="text-surface-700">Near Expiry (≤3 days)</span>
          </div>
          <div className="flex items-center gap-2">
            <div className="w-4 h-4 rounded bg-success-100 border border-success-200"></div>
            <span className="text-surface-700">Valid</span>
          </div>
        </div>
      </div>
    </div>
  )
}

export default CalendarPage

