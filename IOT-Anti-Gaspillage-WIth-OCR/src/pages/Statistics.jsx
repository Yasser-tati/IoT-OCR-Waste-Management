import { useState, useEffect } from 'react'
import {
  TrendingDown,
  BarChart3,
  Package,
  Calendar,
  AlertTriangle,
  TrendingUp,
  Activity,
  Download,
  RefreshCw,
  CheckCircle2,
  Clock,
  XCircle,
} from 'lucide-react'
import {
  LineChart,
  Line,
  BarChart,
  Bar,
  PieChart,
  Pie,
  Cell,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  Legend,
  ResponsiveContainer,
  Area,
  AreaChart,
} from 'recharts'
import api from '../services/api'

function Statistics() {
  const [stats, setStats] = useState({ total: 0, expired: 0, alert: 0, valid: 0 })
  const [wasteTrends, setWasteTrends] = useState([])
  const [expiryPatterns, setExpiryPatterns] = useState([])
  const [monthlyReport, setMonthlyReport] = useState([])
  const [weeklyReport, setWeeklyReport] = useState([])
  const [analyticsLoading, setAnalyticsLoading] = useState(true)
  const [timeRange, setTimeRange] = useState('monthly')
  const [error, setError] = useState(null)

  useEffect(() => {
    loadAnalytics()
    loadStats()
  }, [])

  const loadStats = async () => {
    try {
      const response = await api.getStats()
      if (response.success) {
        setStats(response.stats)
      }
    } catch (err) {
      setError(err.message)
    }
  }

  const loadAnalytics = async () => {
    try {
      setAnalyticsLoading(true)
      setError(null)
      const [trendsRes, patternsRes, monthlyRes, weeklyRes] = await Promise.all([
        api.getWasteTrends(30),
        api.getExpiryPatterns(10),
        api.getMonthlyReport(6),
        api.getWeeklyReport(8),
      ])

      if (trendsRes.success) {
        setWasteTrends(trendsRes.trends.map(item => ({
          ...item,
          date: new Date(item.date).toLocaleDateString('en-US', { month: 'short', day: 'numeric' })
        })))
      }

      if (patternsRes.success) {
        setExpiryPatterns(patternsRes.patterns)
      }

      if (monthlyRes.success) {
        setMonthlyReport(monthlyRes.report)
      }

      if (weeklyRes.success) {
        setWeeklyReport(weeklyRes.report)
      }
    } catch (err) {
      console.error('Error loading analytics:', err)
      setError(err.message)
    } finally {
      setAnalyticsLoading(false)
    }
  }

  const wastePreventedPercent = stats.total > 0
    ? Math.round(((stats.total - stats.expired) / stats.total) * 100)
    : 0

  const totalExpired = wasteTrends.reduce((sum, item) => sum + item.expired, 0)
  const avgDailyWaste = wasteTrends.length > 0 ? (totalExpired / wasteTrends.length).toFixed(1) : 0

  // Skeleton loader
  if (analyticsLoading) {
    return (
      <div className="space-y-6 animate-fade-in">
        <div className="skeleton h-10 w-64 mb-2" />
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
          {[1, 2, 3, 4].map((i) => (
            <div key={i} className="card p-6">
              <div className="skeleton h-4 w-24 mb-3" />
              <div className="skeleton h-8 w-16" />
            </div>
          ))}
        </div>
        <div className="card p-6">
          <div className="skeleton h-6 w-48 mb-6" />
          <div className="skeleton h-80 w-full rounded-lg" />
        </div>
      </div>
    )
  }

  return (
    <div className="space-y-6 animate-fade-in">
      {/* ─── Page Header ─── */}
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4 pb-4 border-b border-surface-200">
        <div>
          <h1 className="text-3xl font-bold text-surface-900 tracking-tight">Analytics & Reports</h1>
          <p className="mt-2 text-sm text-surface-600">
            Comprehensive insights into product expiry management and waste reduction metrics
          </p>
        </div>
        <div className="flex items-center gap-3">
          <button
            onClick={loadAnalytics}
            className="btn btn-ghost btn-sm gap-2 text-surface-600 hover:text-surface-900"
            title="Refresh data"
          >
            <RefreshCw className="w-4 h-4" />
            Refresh
          </button>
          <button
            className="btn btn-outline btn-sm gap-2 text-surface-700 border-surface-300 hover:bg-surface-50"
            title="Export report"
          >
            <Download className="w-4 h-4" />
            Export
          </button>
        </div>
      </div>

      {/* ─── Error ─── */}
      {error && (
        <div className="flex items-center gap-3 bg-danger-50 border border-danger-200 text-danger-700 px-4 py-3 rounded-lg text-sm">
          <AlertTriangle className="w-4 h-4 flex-shrink-0" />
          <span>Error loading data: {error}</span>
          <button onClick={loadAnalytics} className="ml-auto btn btn-sm btn-ghost text-danger-700 hover:bg-danger-100">
            Retry
          </button>
        </div>
      )}

      {/* ─── Key Performance Indicators ─── */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
        <div className="bg-white rounded-xl border border-surface-200 p-6 shadow-sm hover:shadow-md transition-shadow">
          <div className="flex items-center justify-between mb-3">
            <span className="text-xs font-semibold text-surface-500 uppercase tracking-wider">Total Products</span>
            <div className="w-10 h-10 rounded-lg bg-brand-50 flex items-center justify-center">
              <Package className="w-5 h-5 text-brand-600" />
            </div>
          </div>
          <div className="flex items-baseline gap-2">
            <span className="text-3xl font-bold text-surface-900">{stats.total}</span>
            <span className="text-sm text-surface-500">items tracked</span>
          </div>
        </div>

        <div className="bg-white rounded-xl border border-surface-200 p-6 shadow-sm hover:shadow-md transition-shadow">
          <div className="flex items-center justify-between mb-3">
            <span className="text-xs font-semibold text-surface-500 uppercase tracking-wider">Waste Prevented</span>
            <div className="w-10 h-10 rounded-lg bg-success-50 flex items-center justify-center">
              <TrendingUp className="w-5 h-5 text-success-600" />
            </div>
          </div>
          <div className="flex items-baseline gap-2">
            <span className="text-3xl font-bold text-success-600">{wastePreventedPercent}%</span>
            <span className="text-sm text-surface-500">efficiency rate</span>
          </div>
        </div>

        <div className="bg-white rounded-xl border border-surface-200 p-6 shadow-sm hover:shadow-md transition-shadow">
          <div className="flex items-center justify-between mb-3">
            <span className="text-xs font-semibold text-surface-500 uppercase tracking-wider">Avg Daily Waste</span>
            <div className="w-10 h-10 rounded-lg bg-danger-50 flex items-center justify-center">
              <TrendingDown className="w-5 h-5 text-danger-600" />
            </div>
          </div>
          <div className="flex items-baseline gap-2">
            <span className="text-3xl font-bold text-danger-600">{avgDailyWaste}</span>
            <span className="text-sm text-surface-500">items/day</span>
          </div>
        </div>

        <div className="bg-white rounded-xl border border-surface-200 p-6 shadow-sm hover:shadow-md transition-shadow">
          <div className="flex items-center justify-between mb-3">
            <span className="text-xs font-semibold text-surface-500 uppercase tracking-wider">Active Alerts</span>
            <div className="w-10 h-10 rounded-lg bg-warning-50 flex items-center justify-center">
              <AlertTriangle className="w-5 h-5 text-warning-600" />
            </div>
          </div>
          <div className="flex items-baseline gap-2">
            <span className="text-3xl font-bold text-warning-600">{stats.alert || 0}</span>
            <span className="text-sm text-surface-500">require attention</span>
          </div>
        </div>
      </div>

      {/* ─── Waste Trends Analysis ─── */}
      <div className="bg-white rounded-xl border border-surface-200 shadow-sm">
        <div className="p-6 border-b border-surface-100">
          <div className="flex items-center justify-between">
            <div>
              <h2 className="text-lg font-semibold text-surface-900 flex items-center gap-2">
                <Activity className="w-5 h-5 text-brand-600" />
                Waste Trends Analysis
              </h2>
              <p className="text-sm text-surface-500 mt-1">30-day historical view of expired products</p>
            </div>
          </div>
        </div>
        <div className="p-6">
          {wasteTrends.length > 0 ? (
            <ResponsiveContainer width="100%" height={380}>
              <AreaChart data={wasteTrends} margin={{ top: 10, right: 30, left: 0, bottom: 0 }}>
                <defs>
                  <linearGradient id="colorExpired" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="5%" stopColor="#ef4444" stopOpacity={0.3} />
                    <stop offset="95%" stopColor="#ef4444" stopOpacity={0} />
                  </linearGradient>
                </defs>
                <CartesianGrid strokeDasharray="3 3" stroke="#f3f4f6" vertical={false} />
                <XAxis
                  dataKey="date"
                  stroke="#9ca3af"
                  style={{ fontSize: '11px', fontWeight: 500 }}
                  tickLine={false}
                  axisLine={false}
                />
                <YAxis
                  stroke="#9ca3af"
                  style={{ fontSize: '11px', fontWeight: 500 }}
                  tickLine={false}
                  axisLine={false}
                />
                <Tooltip
                  contentStyle={{
                    backgroundColor: '#fff',
                    border: '1px solid #e5e7eb',
                    borderRadius: '8px',
                    boxShadow: '0 4px 6px -1px rgba(0, 0, 0, 0.1)',
                  }}
                  labelStyle={{ fontWeight: 600, color: '#111827' }}
                />
                <Area
                  type="monotone"
                  dataKey="expired"
                  stroke="#ef4444"
                  strokeWidth={2.5}
                  fillOpacity={1}
                  fill="url(#colorExpired)"
                  name="Expired Products"
                />
              </AreaChart>
            </ResponsiveContainer>
          ) : (
            <div className="h-80 flex flex-col items-center justify-center text-surface-400">
              <TrendingDown className="w-12 h-12 mb-3 opacity-50" />
              <p className="text-sm">No waste trend data available</p>
            </div>
          )}
        </div>
      </div>

      {/* ─── Charts Grid ─── */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Product Status Distribution */}
        <div className="bg-white rounded-xl border border-surface-200 shadow-sm">
          <div className="p-6 border-b border-surface-100">
            <h3 className="text-lg font-semibold text-surface-900 flex items-center gap-2">
              <CheckCircle2 className="w-5 h-5 text-success-600" />
              Product Status Distribution
            </h3>
            <p className="text-sm text-surface-500 mt-1">Current inventory status breakdown</p>
          </div>
          <div className="p-6">
            {stats.total > 0 ? (
              <div className="space-y-6">
                <ResponsiveContainer width="100%" height={280}>
                  <PieChart>
                    <Pie
                      data={[
                        { name: 'Valid', value: stats.valid || 0, color: '#10b981' },
                        { name: 'Near Expiry', value: stats.alert || 0, color: '#f59e0b' },
                        { name: 'Expired', value: stats.expired || 0, color: '#ef4444' },
                      ]}
                      cx="50%"
                      cy="50%"
                      innerRadius={60}
                      outerRadius={100}
                      paddingAngle={2}
                      dataKey="value"
                    >
                      {[
                        { name: 'Valid', value: stats.valid || 0, color: '#10b981' },
                        { name: 'Near Expiry', value: stats.alert || 0, color: '#f59e0b' },
                        { name: 'Expired', value: stats.expired || 0, color: '#ef4444' },
                      ].map((entry, index) => (
                        <Cell key={`cell-${index}`} fill={entry.color} />
                      ))}
                    </Pie>
                    <Tooltip
                      contentStyle={{
                        backgroundColor: '#fff',
                        border: '1px solid #e5e7eb',
                        borderRadius: '8px',
                        boxShadow: '0 4px 6px -1px rgba(0, 0, 0, 0.1)',
                      }}
                    />
                  </PieChart>
                </ResponsiveContainer>
                <div className="grid grid-cols-3 gap-4 pt-4 border-t border-surface-100">
                  <div className="text-center">
                    <div className="flex items-center justify-center gap-2 mb-1">
                      <div className="w-3 h-3 rounded-full bg-success-500" />
                      <span className="text-xs font-medium text-surface-600">Valid</span>
                    </div>
                    <p className="text-xl font-bold text-surface-900">{stats.valid || 0}</p>
                  </div>
                  <div className="text-center">
                    <div className="flex items-center justify-center gap-2 mb-1">
                      <div className="w-3 h-3 rounded-full bg-warning-500" />
                      <span className="text-xs font-medium text-surface-600">Near Expiry</span>
                    </div>
                    <p className="text-xl font-bold text-surface-900">{stats.alert || 0}</p>
                  </div>
                  <div className="text-center">
                    <div className="flex items-center justify-center gap-2 mb-1">
                      <div className="w-3 h-3 rounded-full bg-danger-500" />
                      <span className="text-xs font-medium text-surface-600">Expired</span>
                    </div>
                    <p className="text-xl font-bold text-surface-900">{stats.expired || 0}</p>
                  </div>
                </div>
              </div>
            ) : (
              <div className="h-80 flex flex-col items-center justify-center text-surface-400">
                <Package className="w-12 h-12 mb-3 opacity-50" />
                <p className="text-sm">No status data available</p>
              </div>
            )}
          </div>
        </div>

        {/* Top Expiring Products */}
        <div className="bg-white rounded-xl border border-surface-200 shadow-sm">
          <div className="p-6 border-b border-surface-100">
            <h3 className="text-lg font-semibold text-surface-900 flex items-center gap-2">
              <BarChart3 className="w-5 h-5 text-warning-600" />
              Top Expiring Products
            </h3>
            <p className="text-sm text-surface-500 mt-1">Most frequently scanned products</p>
          </div>
          <div className="p-6">
            {expiryPatterns.length > 0 ? (
              <ResponsiveContainer width="100%" height={350}>
                <BarChart
                  data={expiryPatterns.slice(0, 8)}
                  layout="vertical"
                  margin={{ top: 5, right: 30, left: 80, bottom: 5 }}
                >
                  <CartesianGrid strokeDasharray="3 3" stroke="#f3f4f6" horizontal={true} vertical={false} />
                  <XAxis type="number" stroke="#9ca3af" style={{ fontSize: '11px' }} tickLine={false} axisLine={false} />
                  <YAxis
                    type="category"
                    dataKey="name"
                    stroke="#9ca3af"
                    style={{ fontSize: '11px', fontWeight: 500 }}
                    tickLine={false}
                    axisLine={false}
                    width={70}
                  />
                  <Tooltip
                    contentStyle={{
                      backgroundColor: '#fff',
                      border: '1px solid #e5e7eb',
                      borderRadius: '8px',
                      boxShadow: '0 4px 6px -1px rgba(0, 0, 0, 0.1)',
                    }}
                  />
                  <Bar
                    dataKey="count"
                    fill="#f59e0b"
                    name="Scan Count"
                    radius={[0, 8, 8, 0]}
                  />
                </BarChart>
              </ResponsiveContainer>
            ) : (
              <div className="h-80 flex flex-col items-center justify-center text-surface-400">
                <BarChart3 className="w-12 h-12 mb-3 opacity-50" />
                <p className="text-sm">No expiry pattern data available</p>
              </div>
            )}
          </div>
        </div>
      </div>

      {/* ─── Time-Based Performance Report ─── */}
      <div className="bg-white rounded-xl border border-surface-200 shadow-sm">
        <div className="p-6 border-b border-surface-100">
          <div className="flex items-center justify-between">
            <div>
              <h3 className="text-lg font-semibold text-surface-900 flex items-center gap-2">
                <Calendar className="w-5 h-5 text-brand-600" />
                Performance Report
              </h3>
              <p className="text-sm text-surface-500 mt-1">
                {timeRange === 'monthly' ? '6-month' : '8-week'} trend analysis
              </p>
            </div>
            <div className="flex gap-2 bg-surface-50 p-1 rounded-lg">
              <button
                onClick={() => setTimeRange('monthly')}
                className={`px-4 py-2 rounded-md text-sm font-medium transition-all ${
                  timeRange === 'monthly'
                    ? 'bg-white text-brand-600 shadow-sm'
                    : 'text-surface-600 hover:text-surface-900'
                }`}
              >
                Monthly
              </button>
              <button
                onClick={() => setTimeRange('weekly')}
                className={`px-4 py-2 rounded-md text-sm font-medium transition-all ${
                  timeRange === 'weekly'
                    ? 'bg-white text-brand-600 shadow-sm'
                    : 'text-surface-600 hover:text-surface-900'
                }`}
              >
                Weekly
              </button>
            </div>
          </div>
        </div>
        <div className="p-6">
          {(timeRange === 'monthly' ? monthlyReport : weeklyReport).length > 0 ? (
            <ResponsiveContainer width="100%" height={400}>
              <BarChart
                data={timeRange === 'monthly' ? monthlyReport : weeklyReport}
                margin={{ top: 20, right: 30, left: 20, bottom: 60 }}
              >
                <CartesianGrid strokeDasharray="3 3" stroke="#f3f4f6" vertical={false} />
                <XAxis
                  dataKey={timeRange === 'monthly' ? 'label' : 'date_range'}
                  stroke="#9ca3af"
                  style={{ fontSize: '11px', fontWeight: 500 }}
                  angle={-45}
                  textAnchor="end"
                  height={80}
                  tickLine={false}
                  axisLine={false}
                />
                <YAxis
                  stroke="#9ca3af"
                  style={{ fontSize: '11px', fontWeight: 500 }}
                  tickLine={false}
                  axisLine={false}
                />
                <Tooltip
                  contentStyle={{
                    backgroundColor: '#fff',
                    border: '1px solid #e5e7eb',
                    borderRadius: '8px',
                    boxShadow: '0 4px 6px -1px rgba(0, 0, 0, 0.1)',
                  }}
                  labelStyle={{ fontWeight: 600, color: '#111827' }}
                />
                <Legend
                  wrapperStyle={{ paddingTop: '20px' }}
                  iconType="circle"
                />
                <Bar dataKey="valid" stackId="a" fill="#10b981" name="Valid" radius={[0, 0, 0, 0]} />
                <Bar dataKey="alert" stackId="a" fill="#f59e0b" name="Near Expiry" radius={[0, 0, 0, 0]} />
                <Bar dataKey="expired" stackId="a" fill="#ef4444" name="Expired" radius={[8, 8, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          ) : (
            <div className="h-80 flex flex-col items-center justify-center text-surface-400">
              <Calendar className="w-12 h-12 mb-3 opacity-50" />
              <p className="text-sm">No {timeRange} report data available</p>
            </div>
          )}
        </div>
      </div>
    </div>
  )
}

export default Statistics
