import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { useAuth } from '../contexts/AuthContext'
import logoImage from '../components/logo_app.png'
import { 
  LogIn, 
  UserPlus, 
  AlertCircle, 
  User, 
  Mail, 
  Lock, 
  Eye, 
  EyeOff,
  Shield,
  Zap
} from 'lucide-react'

function Login() {
  const [isLogin, setIsLogin] = useState(true)
  const [username, setUsername] = useState('')
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [showPassword, setShowPassword] = useState(false)
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(false)
  const { login, register } = useAuth()
  const navigate = useNavigate()

  const handleSubmit = async (e) => {
    e.preventDefault()
    setError('')
    setLoading(true)

    try {
      if (isLogin) {
        const result = await login(username, password)
        if (result.success) {
          navigate('/')
        } else {
          setError(result.error || 'Login failed')
        }
      } else {
        if (!email) {
          setError('Email is required for registration')
          setLoading(false)
          return
        }
        const result = await register(username, email, password)
        if (result.success) {
          navigate('/')
        } else {
          setError(result.error || 'Registration failed')
        }
      }
    } catch (err) {
      setError(err.message || 'An error occurred')
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="min-h-screen bg-gradient-to-br from-surface-50 via-brand-50/40 to-surface-100 flex items-center justify-center p-4 relative overflow-hidden">
      {/* Background decorative elements */}
      <div className="absolute inset-0 overflow-hidden pointer-events-none">
        <div className="absolute -top-40 -right-40 w-80 h-80 bg-brand-200/30 rounded-full blur-3xl animate-pulse-soft" />
        <div className="absolute -bottom-40 -left-40 w-80 h-80 bg-brand-300/20 rounded-full blur-3xl animate-pulse-soft" style={{ animationDelay: '1s' }} />
        <div className="absolute top-1/2 left-1/2 -translate-x-1/2 -translate-y-1/2 w-96 h-96 bg-brand-100/20 rounded-full blur-3xl animate-pulse-soft" style={{ animationDelay: '0.5s' }} />
      </div>

      <div className="w-full max-w-md relative z-10">
        {/* Logo/Brand */}
        <div className="text-center mb-10 animate-fade-in">
          <div className="inline-flex items-center justify-center mb-6 transform transition-transform hover:scale-105">
            <img 
              src={logoImage} 
              alt="FreshTrack Logo" 
              className="h-24 w-auto object-contain drop-shadow-2xl"
            />
          </div>

          <p className="text-surface-600 text-lg font-semibold mb-1">
            {isLogin ? 'Welcome back!' : 'Join us today'}
          </p>
          <p className="text-surface-500 text-sm">
            {isLogin ? 'Sign in to continue to your dashboard' : 'Create your account to get started'}
          </p>
        </div>

        {/* Card */}
        <div className="card p-8 shadow-modal backdrop-blur-sm bg-white/95 border-surface-200/80 animate-fade-in">
          {/* Mode indicator */}
          <div className="flex items-center justify-center gap-2 mb-8">
            <div className={`flex items-center gap-2.5 px-5 py-2.5 rounded-xl transition-all duration-300 ${
              isLogin 
                ? 'bg-gradient-to-r from-brand-50 to-brand-100 text-brand-700 ring-2 ring-brand-200' 
                : 'bg-gradient-to-r from-success-50 to-success-100 text-success-700 ring-2 ring-success-200'
            }`}>
              <Shield className={`w-4 h-4 ${isLogin ? 'text-brand-600' : 'text-success-600'}`} />
              <span className="text-xs font-bold uppercase tracking-wider">
                {isLogin ? 'Sign In' : 'Create Account'}
              </span>
            </div>
          </div>

          {/* Error Message */}
          {error && (
            <div className="mb-6 flex items-start gap-3 bg-danger-50 border border-danger-200 text-danger-700 px-4 py-3 rounded-xl text-sm animate-fade-in">
              <AlertCircle className="w-5 h-5 flex-shrink-0 mt-0.5" />
              <span className="flex-1">{error}</span>
            </div>
          )}

          {/* Form */}
          <form onSubmit={handleSubmit} className="space-y-6">
            {/* Username */}
            <div className="space-y-2.5">
              <label htmlFor="username" className="flex items-center gap-2 text-sm font-semibold text-surface-700">
                <User className="w-4 h-4 text-brand-500" />
                Username
              </label>
              <div className="relative group">
                <div className="absolute left-4 top-1/2 -translate-y-1/2 text-surface-400 group-focus-within:text-brand-500 transition-colors">
                  <User className="w-5 h-5" />
                </div>
                <input
                  id="username"
                  type="text"
                  value={username}
                  onChange={(e) => setUsername(e.target.value)}
                  required
                  className="input w-full pl-12 pr-4 py-3.5 text-base transition-all"
                  placeholder="Enter your username"
                  disabled={loading}
                />
              </div>
            </div>

            {/* Email (only for registration) */}
            {!isLogin && (
              <div className="space-y-2.5 animate-fade-in">
                <label htmlFor="email" className="flex items-center gap-2 text-sm font-semibold text-surface-700">
                  <Mail className="w-4 h-4 text-brand-500" />
                  Email
                </label>
                <div className="relative group">
                  <div className="absolute left-4 top-1/2 -translate-y-1/2 text-surface-400 group-focus-within:text-brand-500 transition-colors">
                    <Mail className="w-5 h-5" />
                  </div>
                  <input
                    id="email"
                    type="email"
                    value={email}
                    onChange={(e) => setEmail(e.target.value)}
                    required
                    className="input w-full pl-12 pr-4 py-3.5 text-base transition-all"
                    placeholder="Enter your email"
                    disabled={loading}
                  />
                </div>
              </div>
            )}

            {/* Password */}
            <div className="space-y-2.5">
              <label htmlFor="password" className="flex items-center gap-2 text-sm font-semibold text-surface-700">
                <Lock className="w-4 h-4 text-brand-500" />
                Password
              </label>
              <div className="relative group">
                <div className="absolute left-4 top-1/2 -translate-y-1/2 text-surface-400 group-focus-within:text-brand-500 transition-colors">
                  <Lock className="w-5 h-5" />
                </div>
                <input
                  id="password"
                  type={showPassword ? 'text' : 'password'}
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  required
                  minLength={6}
                  className="input w-full pl-12 pr-12 py-3.5 text-base transition-all"
                  placeholder={isLogin ? "Enter your password" : "At least 6 characters"}
                  disabled={loading}
                />
                <button
                  type="button"
                  onClick={() => setShowPassword(!showPassword)}
                  className="absolute right-4 top-1/2 -translate-y-1/2 text-surface-400 hover:text-brand-600 transition-colors p-1 rounded-md hover:bg-surface-100"
                  disabled={loading}
                >
                  {showPassword ? (
                    <EyeOff className="w-5 h-5" />
                  ) : (
                    <Eye className="w-5 h-5" />
                  )}
                </button>
              </div>
              {!isLogin && (
                <p className="text-xs text-surface-500 flex items-center gap-1.5 mt-1">
                  <Zap className="w-3.5 h-3.5 text-success-500" />
                  Password must be at least 6 characters long
                </p>
              )}
            </div>

            {/* Submit Button */}
            <button
              type="submit"
              disabled={loading}
              className={`btn w-full py-4 text-base font-bold mt-8 shadow-lg hover:shadow-xl transition-all duration-200 ${
                isLogin 
                  ? 'btn-primary bg-gradient-to-r from-brand-600 to-brand-700 hover:from-brand-700 hover:to-brand-800' 
                  : 'bg-gradient-to-r from-success-600 to-success-700 hover:from-success-700 hover:to-success-800 text-white shadow-success-500/20 hover:shadow-success-500/30'
              }`}
            >
              {loading ? (
                <span className="flex items-center justify-center gap-2">
                  <div className="w-5 h-5 border-2 border-white/30 border-t-white rounded-full animate-spin" />
                  {isLogin ? 'Signing in...' : 'Creating account...'}
                </span>
              ) : (
                <span className="flex items-center justify-center gap-2.5">
                  {isLogin ? (
                    <>
                      <LogIn className="w-5 h-5" />
                      Sign In
                    </>
                  ) : (
                    <>
                      <UserPlus className="w-5 h-5" />
                      Create Account
                    </>
                  )}
                </span>
              )}
            </button>
          </form>

          {/* Divider */}
          <div className="relative my-8">
            <div className="absolute inset-0 flex items-center">
              <div className="w-full border-t border-surface-200" />
            </div>
            <div className="relative flex justify-center text-xs uppercase">
              <span className="bg-white px-3 text-surface-400 font-semibold tracking-wider">Or</span>
            </div>
          </div>

          {/* Toggle Login/Register */}
          <div className="text-center">
            <button
              type="button"
              onClick={() => {
                setIsLogin(!isLogin)
                setError('')
                setPassword('')
                setShowPassword(false)
              }}
              className="text-sm text-surface-600 hover:text-brand-600 transition-colors font-medium group"
              disabled={loading}
            >
              {isLogin ? (
                <>
                  Don't have an account?{' '}
                  <span className="font-bold text-brand-600 group-hover:text-brand-700 underline decoration-2 underline-offset-3 transition-all">
                    Sign up
                  </span>
                </>
              ) : (
                <>
                  Already have an account?{' '}
                  <span className="font-bold text-brand-600 group-hover:text-brand-700 underline decoration-2 underline-offset-3 transition-all">
                    Sign in
                  </span>
                </>
              )}
            </button>
          </div>
        </div>

        {/* Footer */}
        <div className="mt-8 text-center animate-fade-in">
          <div className="inline-flex items-center gap-2 text-xs text-surface-500">
            <Shield className="w-3.5 h-3.5 text-brand-500" />
            <span>Secure authentication powered by JWT</span>
          </div>
        </div>
      </div>
    </div>
  )
}

export default Login

