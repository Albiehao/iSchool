import { defineStore } from 'pinia'
import { ref, computed } from 'vue'
import type { UserInfo, LoginRequest, PasswordLoginRequest } from '@/types'
import * as authApi from '@/api/auth'

const TOKEN_KEY = 'ischool_access_token'
const USER_KEY = 'ischool_user_info'

export const useAuthStore = defineStore('auth', () => {
  const token = ref<string | null>(localStorage.getItem(TOKEN_KEY))
  const user = ref<UserInfo | null>(_loadUser())

  function _loadUser(): UserInfo | null {
    try {
      const raw = localStorage.getItem(USER_KEY)
      return raw ? JSON.parse(raw) : null
    } catch { return null }
  }

  function _save(tokenVal: string, userVal: UserInfo) {
    token.value = tokenVal
    user.value = userVal
    localStorage.setItem(TOKEN_KEY, tokenVal)
    localStorage.setItem(USER_KEY, JSON.stringify(userVal))
  }

  function _clear() {
    token.value = null
    user.value = null
    localStorage.removeItem(TOKEN_KEY)
    localStorage.removeItem(USER_KEY)
  }

  const isLoggedIn = computed(() => !!token.value && !!user.value)
  const isAdmin = computed(() => user.value?.role === 'admin')
  const displayName = computed(() => user.value?.display_name || user.value?.username || '')
  const avatarUrl = computed(() => user.value?.avatar_url || null)

  async function login(req: LoginRequest): Promise<UserInfo> {
    const res = await authApi.login(req)
    _save(res.access_token, res.user)
    return res.user
  }

  async function passwordLogin(req: PasswordLoginRequest): Promise<UserInfo> {
    const res = await authApi.passwordLogin(req)
    _save(res.access_token, res.user)
    return res.user
  }

  function acceptLogin(accessToken: string, userInfo: UserInfo): UserInfo {
    _save(accessToken, userInfo)
    return userInfo
  }

  function logout() { _clear() }

  async function fetchMe(): Promise<UserInfo | null> {
    if (!token.value) return null
    try {
      const userInfo = await authApi.getMe()
      user.value = userInfo
      localStorage.setItem(USER_KEY, JSON.stringify(userInfo))
      return userInfo
    } catch { _clear(); return null }
  }

  async function changePassword(oldPassword: string, newPassword: string, totpCode: string) {
    await authApi.changePassword({ old_password: oldPassword, new_password: newPassword, totp_code: totpCode })
  }

  async function sendCode(email: string) {
    await authApi.sendCode({ email })
  }

  async function register(data: { username: string; email: string; code: string; password: string }) {
    const res = await authApi.register(data)
    _save(res.access_token, res.user)
    return res.user
  }

  return { token, user, isLoggedIn, isAdmin, displayName, avatarUrl, login, passwordLogin, acceptLogin, logout, fetchMe, changePassword, sendCode, register }
})
