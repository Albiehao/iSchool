import axios from 'axios'
import type { AxiosInstance, AxiosResponse, AxiosError } from 'axios'
import { ElMessage } from 'element-plus'

const api: AxiosInstance = axios.create({
  baseURL: '/api/v1',
  timeout: 30000,
})

api.interceptors.request.use(
  (config) => {
    const token = localStorage.getItem('ischool_access_token')
    if (token) config.headers.Authorization = `Bearer ${token}`
    return config
  },
  (error: AxiosError) => Promise.reject(error)
)

api.interceptors.response.use(
  (response: AxiosResponse) => response.data,
  (error: AxiosError) => {
    const status = error.response?.status
    const data = error.response?.data as any
    const message = data?.message || data?.detail || '请求失败'

    if (status === 401) {
      localStorage.removeItem('ischool_access_token')
      localStorage.removeItem('ischool_user_info')
      if (window.location.pathname !== '/login') {
        window.location.href = '/login'
      }
    }

    if (status && status >= 500) {
      ElMessage.error('服务器错误，请稍后重试')
    }

    return Promise.reject(error)
  }
)

export default api