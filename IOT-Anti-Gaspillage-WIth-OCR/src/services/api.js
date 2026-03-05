import authService from './auth'

const API_BASE_URL = '/api'

class ApiService {
  async request(endpoint, options = {}) {
    const url = `${API_BASE_URL}${endpoint}`
    const authHeaders = authService.getAuthHeaders()
    const config = {
      ...options,
      headers: {
        ...authHeaders,
        ...options.headers,
      },
    }

    try {
      const response = await fetch(url, config)
      const data = await response.json()
      
      if (!response.ok) {
        throw new Error(data.error || data.message || 'Request failed')
      }
      
      return data
    } catch (error) {
      console.error('API Error:', error)
      throw error
    }
  }

  async healthCheck() {
    return this.request('/health')
  }

  async scanProduct(imageFile, productName = '') {
    const formData = new FormData()
    formData.append('image', imageFile)
    if (productName) {
      formData.append('product_name', productName)
    }

    return this.request('/scan', {
      method: 'POST',
      body: formData,
    })
  }

  async getProducts() {
    return this.request('/products')
  }

  async createProduct(productData) {
    return this.request('/products', {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
      },
      body: JSON.stringify(productData),
    })
  }

  async deleteProduct(productId) {
    return this.request(`/products/${productId}`, {
      method: 'DELETE',
    })
  }

  async getStats() {
    return this.request('/products/stats')
  }

  async getWasteTrends(days = 30) {
    return this.request(`/products/analytics/waste-trends?days=${days}`)
  }

  async getExpiryPatterns(limit = 10) {
    return this.request(`/products/analytics/expiry-patterns?limit=${limit}`)
  }

  async getMonthlyReport(months = 6) {
    return this.request(`/products/analytics/monthly-report?months=${months}`)
  }

  async getWeeklyReport(weeks = 8) {
    return this.request(`/products/analytics/weekly-report?weeks=${weeks}`)
  }

  async getTelegramSettings() {
    return this.request('/telegram/settings')
  }

  async updateTelegramSettings(chatId, enabled) {
    return this.request('/telegram/settings', {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
      },
      body: JSON.stringify({ chat_id: chatId, enabled }),
    })
  }

  async sendTelegramReminders(alertDays = 3) {
    return this.request('/telegram/send-reminders', {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
      },
      body: JSON.stringify({ alert_days: alertDays }),
    })
  }

  async sendTelegramTest() {
    return this.request('/telegram/test', {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
      },
    })
  }

  async sendProductsStatsToTelegram(productIds = []) {
    return this.request('/telegram/send-products-stats', {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
      },
      body: JSON.stringify({ product_ids: productIds }),
    })
  }

  async getSettings() {
    return this.request('/settings')
  }

  async updateSettings(settings) {
    return this.request('/settings', {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
      },
      body: JSON.stringify(settings),
    })
  }
}

export default new ApiService()

