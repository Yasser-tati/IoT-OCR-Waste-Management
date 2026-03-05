import { BrowserRouter as Router, Routes, Route, Navigate } from 'react-router-dom'
import { AuthProvider } from './contexts/AuthContext'
import { NotificationProvider } from './contexts/NotificationContext'
import { SearchProvider } from './contexts/SearchContext'
import Layout from './components/Layout'
import ProtectedRoute from './components/ProtectedRoute'
import ToastContainer from './components/ToastNotification'
import Login from './pages/Login'
import Dashboard from './pages/Dashboard'
import Scanner from './pages/Scanner'
import Products from './pages/Products'
import Calendar from './pages/Calendar'
import Settings from './pages/Settings'
import Statistics from './pages/Statistics'

function App() {
  return (
    <AuthProvider>
      <NotificationProvider>
        <Router>
          <SearchProvider>
            <Routes>
              <Route path="/login" element={<Login />} />
              <Route
                path="/*"
                element={
                  <ProtectedRoute>
                    <Layout>
                      <Routes>
                        <Route path="/" element={<Dashboard />} />
                        <Route path="/scanner" element={<Scanner />} />
                        <Route path="/products" element={<Products />} />
                        <Route path="/calendar" element={<Calendar />} />
                        <Route path="/statistics" element={<Statistics />} />
                        <Route path="/settings" element={<Settings />} />
                        <Route path="*" element={<Navigate to="/" replace />} />
                      </Routes>
                    </Layout>
                    <ToastContainer />
                  </ProtectedRoute>
                }
              />
            </Routes>
          </SearchProvider>
        </Router>
      </NotificationProvider>
    </AuthProvider>
  )
}

export default App

