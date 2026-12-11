const API_BASE = window.location.origin.includes('localhost') ? 'http://localhost:8000' : 'https://cinesport-backend.onrender.com';

class CineSportAPI {
  static getToken() {
    return localStorage.getItem('csh_token');
  }

  static setToken(token) {
    if(token) localStorage.setItem('csh_token', token);
    else localStorage.removeItem('csh_token');
  }

  static async request(endpoint, options = {}) {
    const headers = options.headers || {};
    const token = this.getToken();
    if(token) {
      headers['Authorization'] = `Bearer ${token}`;
    }
    if(!(options.body instanceof FormData) && options.body && typeof options.body === 'object') {
      headers['Content-Type'] = 'application/json';
      options.body = JSON.stringify(options.body);
    }
    options.headers = headers;

    const res = await fetch(`${API_BASE}${endpoint}`, options);
    if(res.status === 401) {
      this.setToken(null);
    }
    if(!res.ok) {
      const errData = await res.json().catch(() => ({}));
      throw new Error(errData.detail || `API request failed with status ${res.status}`);
    }
    return res.json();
  }

  static async login(email, password) {
    const formData = new URLSearchParams();
    formData.append('username', email);
    formData.append('password', password);
    const data = await this.request('/api/auth/login', {
      method: 'POST',
      headers: {'Content-Type': 'application/x-www-form-urlencoded'},
      body: formData
    });
    this.setToken(data.access_token);
    return data;
  }

  static async register(email, password) {
    const data = await this.request('/api/auth/register', {
      method: 'POST',
      body: { email, password }
    });
    this.setToken(data.access_token);
    return data;
  }

  static async getProfiles() {
    return this.request('/api/profiles');
  }

  static async getWatchlist(profileId) {
    return this.request(`/api/watchlist/${profileId}`);
  }

  static async addToWatchlist(profileId, item) {
    return this.request(`/api/watchlist/${profileId}`, {
      method: 'POST',
      body: item
    });
  }

  static async removeFromWatchlist(profileId, titleId) {
    return this.request(`/api/watchlist/${profileId}/${titleId}`, {
      method: 'DELETE'
    });
  }

  static async getHistory(profileId) {
    return this.request(`/api/history/${profileId}`);
  }

  static async updateHistory(profileId, historyItem) {
    return this.request(`/api/history/${profileId}`, {
      method: 'POST',
      body: historyItem
    });
  }
}
