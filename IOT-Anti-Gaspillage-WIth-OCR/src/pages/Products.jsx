import { useState, useEffect, useRef } from 'react'
import { useNavigate, useSearchParams } from 'react-router-dom'
import { differenceInDays, isPast, isToday, isTomorrow, format } from 'date-fns'
import {
  Search,
  SlidersHorizontal,
  AlertCircle,
  Package,
  CheckCircle,
  Clock,
  AlertTriangle,
  LayoutGrid,
  Square,
  CheckSquare,
  Trash2,
  X,
  Download,
  FileText,
  FileSpreadsheet,
  Send,
} from 'lucide-react'
import jsPDF from 'jspdf'
import autoTable from 'jspdf-autotable'
import ProductCard from '../components/ProductCard'
import ProductModal from '../components/ProductModal'
import ConfirmDialog from '../components/ConfirmDialog'
import api from '../services/api'
import { useNotifications } from '../contexts/NotificationContext'
import { useSearch } from '../contexts/SearchContext'

const filterOptions = [
  { value: 'all', label: 'All Products', icon: Package },
  { value: 'valid', label: 'Valid', icon: CheckCircle },
  { value: 'alert', label: 'Near Expiry', icon: Clock },
  { value: 'expired', label: 'Expired', icon: AlertTriangle },
]

function Products() {
  const [products, setProducts] = useState([])
  const [filteredProducts, setFilteredProducts] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState(null)
  const { searchTerm, setSearchTerm } = useSearch()
  const [searchParams, setSearchParams] = useSearchParams()
  const filterParam = searchParams.get('filter') || 'all'
  const [filter, setFilter] = useState(filterParam)
  const [selectedProduct, setSelectedProduct] = useState(null)
  const [isModalOpen, setIsModalOpen] = useState(false)
  const [selectionMode, setSelectionMode] = useState(false)
  const [selectedIds, setSelectedIds] = useState(new Set())
  const [confirmDialog, setConfirmDialog] = useState({ isOpen: false, type: null, data: null })
  const { addNotification } = useNotifications()
  const navigate = useNavigate()
  const notifiedProductsRef = useRef(new Set())

  // Sync filter with URL params
  useEffect(() => {
    const urlFilter = searchParams.get('filter') || 'all'
    setFilter(urlFilter)
  }, [searchParams])

  useEffect(() => { loadProducts() }, [])
  useEffect(() => { filterProducts() }, [products, searchTerm, filter])
  
  // Check for expired and near-expiry products and create notifications
  useEffect(() => {
    if (products.length === 0 || loading) return

    const now = new Date()
    const expiredProducts = []
    const nearExpiryProducts = []

    products.forEach((product) => {
      const expDate = new Date(product.expiration_date)
      const days = differenceInDays(expDate, now)
      const isExpired = isPast(expDate) && !isToday(expDate)
      const expiresToday = isToday(expDate)
      const expiresTomorrow = isTomorrow(expDate)
      const nearExpiry = !isExpired && days <= 3

      // Only notify if we haven't notified for this product yet
      if (!notifiedProductsRef.current.has(product.id)) {
        if (isExpired) {
          expiredProducts.push({ ...product, days })
        } else if (nearExpiry || expiresToday || expiresTomorrow) {
          nearExpiryProducts.push({ ...product, days, expiresToday, expiresTomorrow })
        }
      }
    })

    // Create notifications for expired products
    expiredProducts.forEach((product) => {
      notifiedProductsRef.current.add(product.id)
      addNotification({
        type: 'expired',
        title: 'Product Expired',
        message: `${product.name} has expired. Please dispose of it safely.`,
        onClick: () => navigate('/products'),
        productId: product.id, // Add productId to prevent duplicates
      })
    })

    // Create notifications for near-expiry products (only once per day)
    nearExpiryProducts.forEach((product) => {
      const notificationKey = `${product.id}-${now.toDateString()}`
      if (!notifiedProductsRef.current.has(notificationKey)) {
        notifiedProductsRef.current.add(notificationKey)
        const message = product.expiresToday
          ? `${product.name} expires today!`
          : product.expiresTomorrow
          ? `${product.name} expires tomorrow`
          : `${product.name} expires in ${product.days} day${product.days > 1 ? 's' : ''}`
        
        addNotification({
          type: 'alert',
          title: 'Product Expiring Soon',
          message,
          onClick: () => navigate('/products'),
          productId: product.id, // Add productId to prevent duplicates
        })
      }
    })
  }, [products, loading, addNotification, navigate])

  const loadProducts = async () => {
    try {
      setLoading(true)
      setError(null)
      const response = await api.getProducts()
      if (response.success) {
        const sorted = response.products.sort((a, b) => {
          const dateA = new Date(a.expiration_date)
          const dateB = new Date(b.expiration_date)
          const expiredA = isPast(dateA) && !isToday(dateA)
          const expiredB = isPast(dateB) && !isToday(dateB)
          if (expiredA && !expiredB) return -1
          if (!expiredA && expiredB) return 1
          return dateA - dateB
        })
        setProducts(sorted)
      }
    } catch (err) {
      setError(err.message)
    } finally {
      setLoading(false)
    }
  }

  const filterProducts = () => {
    let filtered = [...products]
    if (searchTerm) {
      filtered = filtered.filter((p) =>
        p.name.toLowerCase().includes(searchTerm.toLowerCase())
      )
    }
    if (filter !== 'all') {
      filtered = filtered.filter((p) => {
        const date = new Date(p.expiration_date)
        const days = differenceInDays(date, new Date())
        const expired = isPast(date) && !isToday(date)
        switch (filter) {
          case 'expired': return expired
          case 'alert': return !expired && days <= 3
          case 'valid': return !expired && days > 3
          default: return true
        }
      })
    }
    setFilteredProducts(filtered)
  }

  const handleDelete = (productId) => {
    setConfirmDialog({
      isOpen: true,
      type: 'single',
      data: { productId },
    })
  }

  const confirmDelete = async (productId) => {
    try {
      await api.deleteProduct(productId)
      setProducts(products.filter((p) => p.id !== productId))
      // Remove from notified products
      notifiedProductsRef.current.delete(productId)
      // Close modal if deleted product was selected
      if (selectedProduct?.id === productId) {
        setIsModalOpen(false)
        setSelectedProduct(null)
      }
      // Show success notification
      addNotification({
        type: 'success',
        isToast: true,
        title: 'Product Deleted',
        message: 'Product has been removed successfully',
      })
    } catch (err) {
      setError(err.message)
      addNotification({
        type: 'error',
        isToast: true,
        title: 'Error',
        message: err.message || 'Failed to delete product',
      })
    }
  }

  const handleProductClick = (product) => {
    setSelectedProduct(product)
    setIsModalOpen(true)
  }

  const handleCloseModal = () => {
    setIsModalOpen(false)
    setSelectedProduct(null)
  }

  const handleToggleSelection = (productId) => {
    setSelectedIds(prev => {
      const newSet = new Set(prev)
      if (newSet.has(productId)) {
        newSet.delete(productId)
      } else {
        newSet.add(productId)
      }
      return newSet
    })
  }

  const handleSelectAll = () => {
    if (selectedIds.size === filteredProducts.length) {
      setSelectedIds(new Set())
    } else {
      setSelectedIds(new Set(filteredProducts.map(p => p.id)))
    }
  }

  const handleBulkDelete = () => {
    const count = selectedIds.size
    setConfirmDialog({
      isOpen: true,
      type: 'bulk',
      data: { count, ids: Array.from(selectedIds) },
    })
  }

  const confirmBulkDelete = async (ids) => {
    try {
      const deletePromises = ids.map(id => api.deleteProduct(id))
      await Promise.all(deletePromises)
      
      // Remove from notified products
      ids.forEach(id => notifiedProductsRef.current.delete(id))
      
      setProducts(products.filter((p) => !ids.includes(p.id)))
      setSelectedIds(new Set())
      setSelectionMode(false)
      
      // Close modal if deleted product was selected
      if (selectedProduct && ids.includes(selectedProduct.id)) {
        setIsModalOpen(false)
        setSelectedProduct(null)
      }
      
      // Show success notification
      addNotification({
        type: 'success',
        isToast: true,
        title: 'Products Deleted',
        message: `${ids.length} product${ids.length > 1 ? 's' : ''} deleted successfully`,
      })
    } catch (err) {
      setError(err.message)
      addNotification({
        type: 'error',
        isToast: true,
        title: 'Error',
        message: err.message || 'Failed to delete products',
      })
    }
  }

  const handleExitSelectionMode = () => {
    setSelectionMode(false)
    setSelectedIds(new Set())
  }

  // Export functions
  const exportToCSV = () => {
    if (filteredProducts.length === 0) {
      addNotification({
        type: 'error',
        isToast: true,
        title: 'Export Error',
        message: 'No products to export',
      })
      return
    }

    try {
      // Prepare CSV headers
      const headers = ['Name', 'Expiration Date', 'Status', 'Days Until Expiry', 'Scanned At']
      
      // Prepare CSV rows
      const rows = filteredProducts.map(product => {
        const expDate = new Date(product.expiration_date)
        const days = differenceInDays(expDate, new Date())
        const expired = isPast(expDate) && !isToday(expDate)
        let status = 'Valid'
        if (expired) {
          status = 'Expired'
        } else if (days <= 3) {
          status = 'Near Expiry'
        }
        
        const scannedAt = product.scanned_at 
          ? format(new Date(product.scanned_at), 'yyyy-MM-dd HH:mm:ss')
          : 'N/A'
        
        return [
          product.name || 'N/A',
          format(expDate, 'yyyy-MM-dd'),
          status,
          expired ? 'Expired' : days.toString(),
          scannedAt,
        ]
      })

      // Convert to CSV format
      const csvContent = [
        headers.join(','),
        ...rows.map(row => row.map(cell => `"${cell}"`).join(','))
      ].join('\n')

      // Create blob and download
      const blob = new Blob([csvContent], { type: 'text/csv;charset=utf-8;' })
      const link = document.createElement('a')
      const url = URL.createObjectURL(blob)
      link.setAttribute('href', url)
      link.setAttribute('download', `products_export_${format(new Date(), 'yyyy-MM-dd_HH-mm-ss')}.csv`)
      link.style.visibility = 'hidden'
      document.body.appendChild(link)
      link.click()
      document.body.removeChild(link)

      addNotification({
        type: 'success',
        isToast: true,
        title: 'Export Successful',
        message: `Exported ${filteredProducts.length} products to CSV`,
      })
    } catch (err) {
      addNotification({
        type: 'error',
        isToast: true,
        title: 'Export Error',
        message: err.message || 'Failed to export CSV',
      })
    }
  }

  const exportToPDF = () => {
    if (filteredProducts.length === 0) {
      addNotification({
        type: 'error',
        isToast: true,
        title: 'Export Error',
        message: 'No products to export',
      })
      return
    }

    try {
      const doc = new jsPDF()
      
      // Add title
      doc.setFontSize(18)
      doc.text('Products Export', 14, 22)
      doc.setFontSize(11)
      doc.setTextColor(100, 100, 100)
      doc.text(`Generated on ${format(new Date(), 'yyyy-MM-dd HH:mm:ss')}`, 14, 30)
      doc.text(`Total Products: ${filteredProducts.length}`, 14, 36)
      
      // Prepare table data
      const tableData = filteredProducts.map(product => {
        const expDate = new Date(product.expiration_date)
        const days = differenceInDays(expDate, new Date())
        const expired = isPast(expDate) && !isToday(expDate)
        let status = 'Valid'
        if (expired) {
          status = 'Expired'
        } else if (days <= 3) {
          status = 'Near Expiry'
        }
        
        const scannedAt = product.scanned_at 
          ? format(new Date(product.scanned_at), 'yyyy-MM-dd HH:mm')
          : 'N/A'
        
        return [
          product.name || 'N/A',
          format(expDate, 'yyyy-MM-dd'),
          status,
          expired ? 'Expired' : days.toString(),
          scannedAt,
        ]
      })

      // Add table
      autoTable(doc, {
        startY: 42,
        head: [['Name', 'Expiration Date', 'Status', 'Days Until Expiry', 'Scanned At']],
        body: tableData,
        theme: 'striped',
        headStyles: { fillColor: [66, 139, 202], textColor: 255, fontStyle: 'bold' },
        alternateRowStyles: { fillColor: [245, 245, 245] },
        styles: { fontSize: 9, cellPadding: 3 },
        margin: { top: 42, left: 14, right: 14 },
      })

      // Save PDF
      doc.save(`products_export_${format(new Date(), 'yyyy-MM-dd_HH-mm-ss')}.pdf`)

      addNotification({
        type: 'success',
        isToast: true,
        title: 'Export Successful',
        message: `Exported ${filteredProducts.length} products to PDF`,
      })
    } catch (err) {
      addNotification({
        type: 'error',
        isToast: true,
        title: 'Export Error',
        message: err.message || 'Failed to export PDF',
      })
    }
  }

  const [sendingToTelegram, setSendingToTelegram] = useState(false)

  const handleSendToTelegram = async () => {
    // Determine which products to send: selected ones if in selection mode, otherwise all filtered
    const productsToSend = selectionMode && selectedIds.size > 0
      ? Array.from(selectedIds)
      : filteredProducts.map(p => p.id)
    
    if (productsToSend.length === 0) {
      addNotification({
        type: 'error',
        isToast: true,
        title: 'Send Error',
        message: 'No products to send',
      })
      return
    }

    setSendingToTelegram(true)
    try {
      const response = await api.sendProductsStatsToTelegram(productsToSend)
      if (response.success) {
        addNotification({
          type: 'success',
          isToast: true,
          title: 'Sent to Telegram',
          message: response.message || `Successfully sent ${response.products_count || productsToSend.length} product(s) to Telegram`,
        })
        // Exit selection mode if we were in it
        if (selectionMode) {
          setSelectionMode(false)
          setSelectedIds(new Set())
        }
      } else {
        addNotification({
          type: 'error',
          isToast: true,
          title: 'Send Error',
          message: response.error || 'Failed to send products to Telegram',
        })
      }
    } catch (err) {
      addNotification({
        type: 'error',
        isToast: true,
        title: 'Send Error',
        message: err.message || 'Failed to send products to Telegram',
      })
    } finally {
      setSendingToTelegram(false)
    }
  }

  // Count helpers
  const counts = {
    all: products.length,
    valid: products.filter((p) => {
      const d = new Date(p.expiration_date)
      return !(isPast(d) && !isToday(d)) && differenceInDays(d, new Date()) > 3
    }).length,
    alert: products.filter((p) => {
      const d = new Date(p.expiration_date)
      return !(isPast(d) && !isToday(d)) && differenceInDays(d, new Date()) <= 3
    }).length,
    expired: products.filter((p) => {
      const d = new Date(p.expiration_date)
      return isPast(d) && !isToday(d)
    }).length,
  }

  return (
    <div className="space-y-6 animate-fade-in">
      {/* ─── Page Header ─── */}
      <div className="flex flex-col sm:flex-row sm:items-end sm:justify-between gap-4">
        <div>
          <h1 className="text-2xl lg:text-3xl font-bold text-surface-900 tracking-tight">
            Products
          </h1>
          <p className="mt-1 text-surface-500 text-sm">
            Track and manage all scanned products and their expiry status
          </p>
        </div>
        <div className="flex items-center gap-3">
          {filteredProducts.length > 0 && !selectionMode && (
            <div className="flex items-center gap-2">
              <button
                onClick={exportToCSV}
                className="btn btn-sm btn-secondary flex items-center gap-2"
                title="Export to CSV"
              >
                <FileSpreadsheet className="w-4 h-4" />
                <span className="hidden sm:inline">CSV</span>
              </button>
              <button
                onClick={exportToPDF}
                className="btn btn-sm btn-secondary flex items-center gap-2"
                title="Export to PDF"
              >
                <FileText className="w-4 h-4" />
                <span className="hidden sm:inline">PDF</span>
              </button>
              <button
                onClick={handleSendToTelegram}
                disabled={sendingToTelegram}
                className="btn btn-sm btn-brand flex items-center gap-2"
                title="Send to Telegram"
              >
                <Send className="w-4 h-4" />
                <span className="hidden sm:inline">
                  {sendingToTelegram ? 'Sending...' : 'Telegram'}
                </span>
              </button>
            </div>
          )}
          <div className="flex items-center gap-2">
            <LayoutGrid className="w-4 h-4 text-surface-400" />
            <span className="text-sm text-surface-500">
              {filteredProducts.length} of {products.length} products
            </span>
          </div>
        </div>
      </div>

      {/* ─── Error ─── */}
      {error && (
        <div className="flex items-center gap-3 bg-danger-50 border border-danger-200 text-danger-700 px-4 py-3 rounded-xl text-sm">
          <AlertCircle className="w-4 h-4 flex-shrink-0" />
          <span>Error: {error}</span>
        </div>
      )}

      {/* ─── Bulk Actions Bar (when in selection mode) ─── */}
      {selectionMode && (
        <div className="card p-4 bg-brand-50 border-brand-200">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-4">
              <button
                onClick={handleSelectAll}
                className="flex items-center gap-2 text-sm font-medium text-surface-700 hover:text-brand-700 transition-colors"
              >
                {selectedIds.size === filteredProducts.length ? (
                  <CheckSquare className="w-4 h-4" />
                ) : (
                  <Square className="w-4 h-4" />
                )}
                {selectedIds.size === filteredProducts.length ? 'Deselect All' : 'Select All'}
              </button>
              <span className="text-sm text-surface-600">
                {selectedIds.size} of {filteredProducts.length} selected
              </span>
            </div>
            <div className="flex items-center gap-2">
              <button
                onClick={handleSendToTelegram}
                disabled={selectedIds.size === 0 || sendingToTelegram}
                className="btn btn-sm btn-brand disabled:opacity-50 disabled:cursor-not-allowed"
              >
                <Send className="w-4 h-4" />
                {sendingToTelegram ? 'Sending...' : `Send to Telegram ${selectedIds.size > 0 ? `(${selectedIds.size})` : ''}`}
              </button>
              <button
                onClick={handleBulkDelete}
                disabled={selectedIds.size === 0}
                className="btn btn-sm btn-danger disabled:opacity-50 disabled:cursor-not-allowed"
              >
                <Trash2 className="w-4 h-4" />
                Delete {selectedIds.size > 0 ? `(${selectedIds.size})` : ''}
              </button>
              <button
                onClick={handleExitSelectionMode}
                className="btn btn-sm btn-secondary"
              >
                <X className="w-4 h-4" />
                Cancel
              </button>
            </div>
          </div>
        </div>
      )}

      {/* ─── Filters Bar ─── */}
      <div className="card p-4">
        <div className="flex flex-col md:flex-row gap-4">
          {/* Search */}
          <div className="relative flex-1">
            <Search className="absolute left-3.5 top-1/2 -translate-y-1/2 w-4 h-4 text-surface-400" />
            <input
              type="text"
              value={searchTerm}
              onChange={(e) => setSearchTerm(e.target.value)}
              placeholder="Search products..."
              className="input pl-10"
              disabled={selectionMode}
            />
          </div>

          {/* Filter pills */}
          <div className="flex items-center gap-2 overflow-x-auto scrollbar-hide pb-0.5">
            <SlidersHorizontal className="w-4 h-4 text-surface-400 flex-shrink-0 hidden md:block" />
            {filterOptions.map((opt) => {
              const Icon = opt.icon
              const active = filter === opt.value
              return (
                <button
                  key={opt.value}
                  onClick={() => {
                    setFilter(opt.value)
                    setSearchParams({ filter: opt.value })
                  }}
                  disabled={selectionMode}
                  className={`flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-medium whitespace-nowrap transition-all duration-200 ${
                    active
                      ? 'bg-brand-600 text-white shadow-sm'
                      : 'bg-surface-100 text-surface-600 hover:bg-surface-200'
                  } ${selectionMode ? 'opacity-50 cursor-not-allowed' : ''}`}
                >
                  <Icon className="w-3.5 h-3.5" />
                  {opt.label}
                  <span className={`ml-0.5 px-1.5 py-0.5 rounded-md text-[10px] font-bold ${
                    active ? 'bg-white/20 text-white' : 'bg-surface-200 text-surface-500'
                  }`}>
                    {counts[opt.value]}
                  </span>
                </button>
              )
            })}
            {!selectionMode && filteredProducts.length > 0 && (
              <button
                onClick={() => setSelectionMode(true)}
                className="flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-medium whitespace-nowrap transition-all duration-200 bg-surface-100 text-surface-600 hover:bg-surface-200 ml-2"
              >
                <CheckSquare className="w-3.5 h-3.5" />
                Select
              </button>
            )}
          </div>
        </div>
      </div>

      {/* ─── Content ─── */}
      {loading ? (
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4 gap-5">
          {[1, 2, 3, 4, 5, 6, 7, 8].map((i) => (
            <div key={i} className="card overflow-hidden">
              <div className="skeleton h-44 rounded-none" />
              <div className="p-5 space-y-3">
                <div className="skeleton h-4 w-3/4" />
                <div className="skeleton h-3 w-1/2" />
                <div className="skeleton h-6 w-24 rounded-full" />
              </div>
            </div>
          ))}
        </div>
      ) : filteredProducts.length === 0 ? (
        <div className="card py-16 text-center">
          <div className="w-16 h-16 rounded-2xl bg-surface-100 flex items-center justify-center mx-auto mb-4">
            <Package className="w-7 h-7 text-surface-400" />
          </div>
          <h3 className="text-sm font-semibold text-surface-700 mb-1">
            {products.length === 0
              ? 'No products yet'
              : 'No matching products'}
          </h3>
          <p className="text-xs text-surface-400 max-w-[280px] mx-auto">
            {products.length === 0
              ? 'Start by scanning your first product using the Smart Scanner'
              : 'Try adjusting your search or filter criteria'}
          </p>
        </div>
      ) : (
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4 gap-5">
          {filteredProducts.map((product, idx) => (
            <div
              key={product.id}
              className="animate-fade-in"
              style={{ animationDelay: `${Math.min(idx * 50, 400)}ms` }}
            >
              <ProductCard 
                product={product} 
                onDelete={handleDelete}
                onClick={() => {
                  if (!selectionMode) {
                    handleProductClick(product)
                  } else {
                    handleToggleSelection(product.id)
                  }
                }}
                selectionMode={selectionMode}
                isSelected={selectedIds.has(product.id)}
                onToggleSelect={() => handleToggleSelection(product.id)}
              />
            </div>
          ))}
        </div>
      )}

      {/* Product Modal */}
      <ProductModal
        product={selectedProduct}
        isOpen={isModalOpen}
        onClose={handleCloseModal}
      />

      {/* Confirm Dialog */}
      <ConfirmDialog
        isOpen={confirmDialog.isOpen}
        onClose={() => setConfirmDialog({ isOpen: false, type: null, data: null })}
        onConfirm={() => {
          if (confirmDialog.type === 'single') {
            confirmDelete(confirmDialog.data.productId)
          } else if (confirmDialog.type === 'bulk') {
            confirmBulkDelete(confirmDialog.data.ids)
          }
        }}
        title={confirmDialog.type === 'bulk' 
          ? `Delete ${confirmDialog.data?.count || 0} Products?`
          : 'Delete Product?'}
        message={confirmDialog.type === 'bulk'
          ? `Are you sure you want to delete ${confirmDialog.data?.count || 0} product${confirmDialog.data?.count > 1 ? 's' : ''}? This action cannot be undone.`
          : 'Are you sure you want to delete this product? This action cannot be undone.'}
        confirmText="Delete"
        cancelText="Cancel"
        variant="danger"
      />
    </div>
  )
}

export default Products
