import { useState, useEffect } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import {
  ScanLine,
  Package,
  AlertTriangle,
  CheckCircle,
  TrendingUp,
  ShieldCheck,
  ArrowUpRight,
  Clock,
  Leaf,
  BarChart3,
  Zap,
  ChevronRight,
} from 'lucide-react'
import api from '../services/api'

function Dashboard() {
  const [stats, setStats] = useState({ total: 0, expired: 0, alert: 0, valid: 0 })
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState(null)
  const navigate = useNavigate()

  useEffect(() => {
    loadStats()
  }, [])

  const loadStats = async () => {
    try {
      setLoading(true)
      setError(null)
      const response = await api.getStats()
      if (response.success) {
        setStats(response.stats)
      }
    } catch (err) {
      setError(err.message)
    } finally {
      setLoading(false)
    }
  }

  const wastePreventedPercent =
    stats.total > 0
      ? Math.round(((stats.total - stats.expired) / stats.total) * 100)
      : 0

  const kpiCards = [
    {
      label: 'Total Scanned',
      value: stats.total,
      icon: Package,
      trend: '+12%',
      trendUp: true,
      bg: 'bg-brand-50',
      iconBg: 'bg-brand-100',
      iconColor: 'text-brand-600',
      accent: 'ring-brand-200',
      filter: 'all',
    },
    {
      label: 'Expired Detected',
      value: stats.expired || 0,
      icon: AlertTriangle,
      trend: stats.expired > 0 ? 'Action needed' : 'All clear',
      trendUp: false,
      bg: 'bg-danger-50',
      iconBg: 'bg-danger-100',
      iconColor: 'text-danger-600',
      accent: 'ring-danger-200',
      filter: 'expired',
    },
    {
      label: 'Near Expiry',
      value: stats.alert || 0,
      icon: Clock,
      trend: 'Monitoring',
      trendUp: null,
      bg: 'bg-warning-50',
      iconBg: 'bg-warning-100',
      iconColor: 'text-warning-600',
      accent: 'ring-warning-200',
      filter: 'alert',
    },
    {
      label: 'Waste Prevented',
      value: `${wastePreventedPercent}%`,
      icon: Leaf,
      trend: 'Efficiency',
      trendUp: true,
      bg: 'bg-success-50',
      iconBg: 'bg-success-100',
      iconColor: 'text-success-600',
      accent: 'ring-success-200',
      filter: 'all',
    },
  ]

  // Skeleton loader
  if (loading) {
    return (
      <div className="space-y-8 animate-fade-in">
        {/* Header skeleton */}
        <div>
          <div className="skeleton h-8 w-48 mb-2" />
          <div className="skeleton h-4 w-80" />
        </div>
        {/* KPI skeletons */}
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-5">
          {[1, 2, 3, 4].map((i) => (
            <div key={i} className="card p-6">
              <div className="flex items-start gap-4">
                <div className="skeleton w-11 h-11 rounded-xl" />
                <div className="flex-1 space-y-2">
                  <div className="skeleton h-3 w-20" />
                  <div className="skeleton h-7 w-16" />
                  <div className="skeleton h-3 w-24" />
                </div>
              </div>
            </div>
          ))}
        </div>
        {/* Panel skeletons */}
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
          <div className="lg:col-span-2 card p-6">
            <div className="skeleton h-5 w-40 mb-4" />
            <div className="skeleton h-48 w-full rounded-xl" />
          </div>
          <div className="card p-6">
            <div className="skeleton h-5 w-32 mb-4" />
            <div className="space-y-3">
              {[1, 2, 3].map((i) => (
                <div key={i} className="skeleton h-12 w-full rounded-lg" />
              ))}
            </div>
          </div>
        </div>
      </div>
    )
  }

  return (
    <div className="space-y-8 animate-fade-in">
      {/* ─── Page Header ─── */}
      <div className="flex flex-col sm:flex-row sm:items-end sm:justify-between gap-4">
        <div>
          <h1 className="text-2xl lg:text-3xl font-bold text-surface-900 tracking-tight">
            Dashboard
          </h1>
          <p className="mt-1 text-surface-500 text-sm">
            Real-time overview of your product expiry management pipeline
          </p>
        </div>
        <Link
          to="/scanner"
          className="btn btn-primary btn-lg group shadow-glow-brand"
        >
          <ScanLine className="w-5 h-5" />
          Scan Product
          <ArrowUpRight className="w-4 h-4 opacity-60 group-hover:translate-x-0.5 group-hover:-translate-y-0.5 transition-transform" />
        </Link>
      </div>

      {/* ─── Error ─── */}
      {error && (
        <div className="flex items-center gap-3 bg-danger-50 border border-danger-200 text-danger-700 px-4 py-3 rounded-xl text-sm">
          <AlertTriangle className="w-4 h-4 flex-shrink-0" />
          <span>Error loading data: {error}</span>
          <button onClick={loadStats} className="ml-auto btn btn-sm btn-ghost text-danger-700 hover:bg-danger-100">
            Retry
          </button>
        </div>
      )}

      {/* ─── KPI Cards ─── */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-5">
        {kpiCards.map((kpi, idx) => {
          const Icon = kpi.icon
          return (
            <div
              key={kpi.label}
              className="stat-card card cursor-pointer hover:shadow-lg transition-all duration-200 hover:scale-[1.02]"
              style={{ animationDelay: `${idx * 80}ms` }}
              onClick={() => navigate(`/products?filter=${kpi.filter}`)}
            >
              <div className="flex items-start gap-4">
                <div className={`w-11 h-11 rounded-xl ${kpi.iconBg} flex items-center justify-center flex-shrink-0`}>
                  <Icon className={`w-5 h-5 ${kpi.iconColor}`} />
                </div>
                <div className="flex-1 min-w-0">
                  <p className="text-xs font-medium text-surface-500 uppercase tracking-wider">
                    {kpi.label}
                  </p>
                  <p className="text-2xl font-bold text-surface-900 mt-1 tracking-tight">
                    {kpi.value}
                  </p>
                  <div className="flex items-center gap-1.5 mt-1.5">
                    {kpi.trendUp === true && (
                      <TrendingUp className="w-3.5 h-3.5 text-success-500" />
                    )}
                    {kpi.trendUp === false && kpi.label === 'Expired Detected' && stats.expired > 0 && (
                      <AlertTriangle className="w-3.5 h-3.5 text-danger-500" />
                    )}
                    <span className={`text-xs font-medium ${
                      kpi.trendUp === true ? 'text-success-600' :
                      kpi.trendUp === false && stats.expired > 0 ? 'text-danger-600' :
                      'text-surface-400'
                    }`}>
                      {kpi.trend}
                    </span>
                  </div>
                </div>
              </div>
            </div>
          )
        })}
      </div>

      {/* ─── Main Content Grid ─── */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Status Overview Panel */}
        <div className="lg:col-span-2 card p-6">
          <div className="flex items-center justify-between mb-6">
            <div className="flex items-center gap-2">
              <BarChart3 className="w-5 h-5 text-surface-400" />
              <h2 className="section-title">Status Overview</h2>
            </div>
            <span className="badge badge-neutral">Live</span>
          </div>

          {/* Visual bar chart */}
          <div className="space-y-5">
            {/* Valid products */}
            <div className="space-y-2">
              <div className="flex items-center justify-between">
                <div className="flex items-center gap-2">
                  <div className="w-2.5 h-2.5 rounded-full bg-success-500" />
                  <span className="text-sm font-medium text-surface-700">Valid Products</span>
                </div>
                <span className="text-sm font-bold text-surface-900">{stats.valid || 0}</span>
              </div>
              <div className="h-3 bg-surface-100 rounded-full overflow-hidden">
                <div
                  className="h-full bg-gradient-to-r from-success-500 to-success-400 rounded-full transition-all duration-1000 ease-out"
                  style={{ width: stats.total > 0 ? `${((stats.valid || 0) / stats.total) * 100}%` : '0%' }}
                />
              </div>
            </div>

            {/* Near expiry */}
            <div className="space-y-2">
              <div className="flex items-center justify-between">
                <div className="flex items-center gap-2">
                  <div className="w-2.5 h-2.5 rounded-full bg-warning-500" />
                  <span className="text-sm font-medium text-surface-700">Near Expiry</span>
                </div>
                <span className="text-sm font-bold text-surface-900">{stats.alert || 0}</span>
              </div>
              <div className="h-3 bg-surface-100 rounded-full overflow-hidden">
                <div
                  className="h-full bg-gradient-to-r from-warning-500 to-warning-400 rounded-full transition-all duration-1000 ease-out"
                  style={{ width: stats.total > 0 ? `${((stats.alert || 0) / stats.total) * 100}%` : '0%' }}
                />
              </div>
            </div>

            {/* Expired */}
            <div className="space-y-2">
              <div className="flex items-center justify-between">
                <div className="flex items-center gap-2">
                  <div className="w-2.5 h-2.5 rounded-full bg-danger-500" />
                  <span className="text-sm font-medium text-surface-700">Expired</span>
                </div>
                <span className="text-sm font-bold text-surface-900">{stats.expired || 0}</span>
              </div>
              <div className="h-3 bg-surface-100 rounded-full overflow-hidden">
                <div
                  className="h-full bg-gradient-to-r from-danger-500 to-danger-400 rounded-full transition-all duration-1000 ease-out"
                  style={{ width: stats.total > 0 ? `${((stats.expired || 0) / stats.total) * 100}%` : '0%' }}
                />
              </div>
            </div>
          </div>

          {/* Summary strip */}
          <div className="mt-6 pt-5 border-t border-surface-100 grid grid-cols-3 gap-4">
            <div className="text-center">
              <p className="text-2xl font-bold text-surface-900">{stats.total}</p>
              <p className="text-xs text-surface-500 mt-0.5">Total Tracked</p>
            </div>
            <div className="text-center border-x border-surface-100">
              <p className="text-2xl font-bold text-success-600">{wastePreventedPercent}%</p>
              <p className="text-xs text-surface-500 mt-0.5">Save Rate</p>
            </div>
            <div className="text-center">
              <p className="text-2xl font-bold text-brand-600">{stats.valid || 0}</p>
              <p className="text-xs text-surface-500 mt-0.5">Safe to Sell</p>
            </div>
          </div>
        </div>

        {/* Right column */}
        <div className="space-y-6">
          {/* Quick Actions */}
          <div className="card p-6">
            <div className="flex items-center gap-2 mb-5">
              <Zap className="w-5 h-5 text-surface-400" />
              <h2 className="section-title">Quick Actions</h2>
            </div>
            <div className="space-y-2.5">
              <Link
                to="/scanner"
                className="flex items-center gap-3 p-3 rounded-xl bg-brand-50 hover:bg-brand-100 transition-colors group"
              >
                <div className="w-9 h-9 rounded-lg bg-brand-600 flex items-center justify-center flex-shrink-0">
                  <ScanLine className="w-4 h-4 text-white" />
                </div>
                <div className="flex-1 min-w-0">
                  <p className="text-sm font-medium text-surface-900">Scan New Product</p>
                  <p className="text-xs text-surface-500">Camera or upload</p>
                </div>
                <ChevronRight className="w-4 h-4 text-surface-400 group-hover:translate-x-0.5 transition-transform" />
              </Link>

              <Link
                to="/products"
                className="flex items-center gap-3 p-3 rounded-xl bg-surface-50 hover:bg-surface-100 transition-colors group"
              >
                <div className="w-9 h-9 rounded-lg bg-surface-700 flex items-center justify-center flex-shrink-0">
                  <Package className="w-4 h-4 text-white" />
                </div>
                <div className="flex-1 min-w-0">
                  <p className="text-sm font-medium text-surface-900">View All Products</p>
                  <p className="text-xs text-surface-500">{stats.total} items tracked</p>
                </div>
                <ChevronRight className="w-4 h-4 text-surface-400 group-hover:translate-x-0.5 transition-transform" />
              </Link>

              {(stats.expired > 0 || stats.alert > 0) && (
                <Link
                  to="/products"
                  className="flex items-center gap-3 p-3 rounded-xl bg-danger-50 hover:bg-danger-100 transition-colors group"
                >
                  <div className="w-9 h-9 rounded-lg bg-danger-600 flex items-center justify-center flex-shrink-0">
                    <AlertTriangle className="w-4 h-4 text-white" />
                  </div>
                  <div className="flex-1 min-w-0">
                    <p className="text-sm font-medium text-surface-900">Review Alerts</p>
                    <p className="text-xs text-danger-600 font-medium">
                      {(stats.expired || 0) + (stats.alert || 0)} items need attention
                    </p>
                  </div>
                  <ChevronRight className="w-4 h-4 text-surface-400 group-hover:translate-x-0.5 transition-transform" />
                </Link>
              )}
            </div>
          </div>

          {/* How It Works */}
          <div className="card p-6">
            <div className="flex items-center gap-2 mb-5">
              <ShieldCheck className="w-5 h-5 text-surface-400" />
              <h2 className="section-title">How It Works</h2>
            </div>
            <div className="space-y-4">
              {[
                {
                  step: '01',
                  title: 'Scan',
                  desc: 'Capture product packaging via camera or image upload',
                  color: 'text-brand-600 bg-brand-50',
                },
                {
                  step: '02',
                  title: 'Extract',
                  desc: 'AI-powered OCR extracts expiry dates automatically',
                  color: 'text-warning-600 bg-warning-50',
                },
                {
                  step: '03',
                  title: 'Classify',
                  desc: 'Products are classified as Valid, Near Expiry, or Expired',
                  color: 'text-success-600 bg-success-50',
                },
              ].map((item) => (
                <div key={item.step} className="flex items-start gap-3">
                  <span className={`text-xs font-bold ${item.color} px-2 py-1 rounded-lg flex-shrink-0`}>
                    {item.step}
                  </span>
                  <div>
                    <p className="text-sm font-semibold text-surface-900">{item.title}</p>
                    <p className="text-xs text-surface-500 mt-0.5 leading-relaxed">{item.desc}</p>
                  </div>
                </div>
              ))}
            </div>
          </div>
        </div>
      </div>
    </div>
  )
}

export default Dashboard
