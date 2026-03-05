const API_BASE_URL = '/api'

class AuthService {
  getToken() {
    return localStorage.getItem('auth_token')
  }

  setToken(token) {
    localStorage.setItem('auth_token', token)
  }

  removeToken() {
    localStorage.removeItem('auth_token')
  }

  getAuthHeaders() {
    const token = this.getToken()
    return token ? { 'Authorization': `Bearer ${token}` } : {}
  }

  async register(username, email, password) {
    const response = await fetch(`${API_BASE_URL}/auth/register`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
      },
      body: JSON.stringify({ username, email, password }),
    })

    const data = await response.json()
    
    if (!response.ok) {
      throw new Error(data.error || 'Registration failed')
    }

    return data
  }

  async login(username, password) {
    const response = await fetch(`${API_BASE_URL}/auth/login`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
      },
      body: JSON.stringify({ username, password }),
    })

    const data = await response.json()
    
    if (!response.ok) {
      throw new Error(data.error || 'Login failed')
    }

    if (data.success && data.token) {
      this.setToken(data.token)
    }

    return data
  }

  async getCurrentUser() {
    const token = this.getToken()
    if (!token) {
      return null
    }

    try {
      const response = await fetch(`${API_BASE_URL}/auth/me`, {
        headers: this.getAuthHeaders(),
      })

      const data = await response.json()
      
      if (!response.ok) {
        this.removeToken()
        return null
      }

      return data.user
    } catch (error) {
      this.removeToken()
      return null
    }
  }

  logout() {
    this.removeToken()
  }

  isAuthenticated() {
    return !!this.getToken()
  }
}

export default new AuthService()

