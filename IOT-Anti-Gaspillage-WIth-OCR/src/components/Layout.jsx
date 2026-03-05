import { useState } from 'react'
import { Link, useLocation, useNavigate } from 'react-router-dom'
import { useAuth } from '../contexts/AuthContext'
import { useSearch } from '../contexts/SearchContext'
import NotificationPanel from './NotificationPanel'
import logoImage from './logo_app.png'
import {
  LayoutDashboard,
  ScanLine,
  Package,
  Calendar as CalendarIcon,
  Settings,
  Menu,
  X,
  ChevronRight,
  Wifi,
  Search,
  LogOut,
  User,
  BarChart3,
} from 'lucide-react'

const navigation = [
  { path: '/', label: 'Dashboard', icon: LayoutDashboard },
  { path: '/scanner', label: 'Smart Scanner', icon: ScanLine },
  { path: '/products', label: 'Products', icon: Package },
  { path: '/calendar', label: 'Calendar', icon: CalendarIcon },
  { path: '/statistics', label: 'Statistics', icon: BarChart3 },
  { path: '/settings', label: 'Settings', icon: Settings },
]

function Layout({ children }) {
  const location = useLocation()
  const navigate = useNavigate()
  const { user, logout } = useAuth()
  const { searchTerm, setSearchTerm } = useSearch()
  const [sidebarOpen, setSidebarOpen] = useState(false)

  const handleSearchChange = (e) => {
    setSearchTerm(e.target.value)
    // Navigate to products page if searching from another page
    if (e.target.value && location.pathname !== '/products') {
      navigate('/products')
    }
  }

  const handleLogout = () => {
    logout()
    navigate('/login')
  }

  return (
    <div className="h-screen bg-surface-50 flex overflow-hidden">
      {/* ─── Mobile overlay ─── */}
      {sidebarOpen && (
        <div
          className="fixed inset-0 z-40 bg-surface-900/60 backdrop-blur-sm lg:hidden"
          onClick={() => setSidebarOpen(false)}
        />
      )}

      {/* ─── Sidebar ─── */}
      <aside
        className={`
          fixed inset-y-0 left-0 z-50 w-[272px] flex flex-col
          bg-surface-900 transition-transform duration-300 ease-out
          lg:translate-x-0
          ${sidebarOpen ? 'translate-x-0' : '-translate-x-full'}
        `}
      >
        {/* Brand */}
        <div className="relative flex flex-col items-center gap-2.5 px-6 py-5 border-b border-white/10 flex-shrink-0">
          <div className="flex items-center justify-center w-full">
            <img 
              src={logoImage} 
              alt="FreshTrack Logo" 
              className="h-14 w-auto object-contain drop-shadow-lg"
            />
          </div>
          <span className="text-[11px] font-semibold text-surface-300 tracking-wider uppercase">
            IoT + OCR Platform
          </span>
          {/* Mobile close */}
          <button
            onClick={() => setSidebarOpen(false)}
            className="absolute top-4 right-4 lg:hidden text-surface-400 hover:text-white transition-colors p-1 rounded-md hover:bg-white/10"
          >
            <X className="w-5 h-5" />
          </button>
        </div>

        {/* Navigation */}
        <nav className="flex-1 px-4 py-6 space-y-1 overflow-y-hidden">
          <p className="px-3 mb-3 text-[11px] font-semibold text-surface-500 uppercase tracking-widest">
            Menu
          </p>
          {navigation.map((item) => {
            const Icon = item.icon
            const isActive = location.pathname === item.path
            return (
              <Link
                key={item.path}
                to={item.path}
                onClick={() => setSidebarOpen(false)}
                className={`nav-item group ${
                  isActive ? 'nav-item-active' : 'nav-item-inactive'
                }`}
              >
                <Icon className="w-5 h-5 flex-shrink-0" />
                <span className="flex-1">{item.label}</span>
                {isActive && (
                  <ChevronRight className="w-4 h-4 opacity-60" />
                )}
              </Link>
            )
          })}
        </nav>

        {/* Sidebar footer — system status */}
        <div className="px-4 pb-6 flex-shrink-0">
          <div className="rounded-xl bg-white/5 border border-white/10 p-4">
            <div className="flex items-center gap-3 mb-3">
              <div className="relative">
                <Wifi className="w-4 h-4 text-success-400" />
                <span className="absolute -top-0.5 -right-0.5 w-2 h-2 bg-success-400 rounded-full ring-2 ring-surface-900" />
              </div>
              <span className="text-xs font-medium text-surface-300">System Online</span>
            </div>
            <div className="space-y-2">
              <div className="flex justify-between text-[11px]">
                <span className="text-surface-500">OCR Engine</span>
                <span className="text-success-400 font-medium">Active</span>
              </div>
              <div className="flex justify-between text-[11px]">
                <span className="text-surface-500">IoT Sensors</span>
                <span className="text-success-400 font-medium">Connected</span>
              </div>
            </div>
          </div>
        </div>
      </aside>

      {/* ─── Main Area ─── */}
      <div className="flex-1 flex flex-col min-w-0 lg:ml-[272px]">
        {/* Top bar */}
        <header className="sticky top-0 z-30 h-16 bg-white/80 backdrop-blur-xl border-b border-surface-200/60 flex items-center justify-between px-4 sm:px-6 lg:px-8 flex-shrink-0">
          {/* Left: mobile menu + search */}
          <div className="flex items-center gap-4">
            <button
              onClick={() => setSidebarOpen(true)}
              className="lg:hidden btn btn-ghost p-2 -ml-2"
            >
              <Menu className="w-5 h-5" />
            </button>

            <div className="hidden sm:flex items-center gap-2 bg-surface-100/80 rounded-xl px-3 py-2 w-64 lg:w-80 transition-all focus-within:bg-white focus-within:ring-2 focus-within:ring-brand-500/20 focus-within:shadow-sm">
              <Search className="w-4 h-4 text-surface-400 flex-shrink-0" />
              <input
                type="text"
                value={searchTerm}
                onChange={handleSearchChange}
                placeholder="Search products, scans..."
                className="bg-transparent text-sm text-surface-700 placeholder:text-surface-400 focus:outline-none w-full"
              />
            </div>
          </div>

          {/* Right: actions */}
          <div className="flex items-center gap-2">
            <NotificationPanel />

            <div className="hidden sm:block w-px h-6 bg-surface-200 mx-1" />

            <div className="hidden sm:flex items-center gap-3 pl-2">
              <div className="w-8 h-8 rounded-full bg-brand-100 flex items-center justify-center">
                {user?.username ? (
                  <span className="text-sm font-semibold text-brand-700">
                    {user.username.charAt(0).toUpperCase()}
                  </span>
                ) : (
                  <User className="w-4 h-4 text-brand-700" />
                )}
              </div>
              <div className="flex flex-col">
                <span className="text-sm font-medium text-surface-800 leading-tight">
                  {user?.username || 'User'}
                </span>
                <span className="text-[11px] text-surface-400 leading-tight">
                  {user?.email || ''}
                </span>
              </div>
            </div>
            <button
              onClick={handleLogout}
              className="btn btn-ghost p-2 ml-2"
              title="Logout"
            >
              <LogOut className="w-5 h-5 text-surface-500" />
            </button>
          </div>
        </header>

        {/* Page content */}
        <main className="flex-1 overflow-y-auto">
          <div className="max-w-[1440px] mx-auto px-4 sm:px-6 lg:px-8 py-6 lg:py-8">
            {children}
          </div>
        </main>
      </div>
    </div>
  )
}

export default Layout
