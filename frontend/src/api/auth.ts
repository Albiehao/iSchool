import api from './index'
import type { LoginRequest, LoginResponse, UserInfo, ChangePasswordRequest, SendCodeRequest, RegisterRequest, PasswordLoginRequest } from '@/types'

export async function login(data: LoginRequest): Promise<LoginResponse> {
  return await api.post('/auth/login', data) as any
}

export async function sendLoginCode(email: string): Promise<void> {
  await api.post('/auth/login/send-code', { email })
}

export async function passwordLogin(data: PasswordLoginRequest): Promise<LoginResponse> {
  return await api.post('/auth/password-login', data) as any
}

export async function getMe(): Promise<UserInfo> {
  return await api.get('/auth/me') as any
}

export async function changePassword(data: ChangePasswordRequest): Promise<void> {
  await api.put('/auth/password', data)
}

export async function sendCode(data: SendCodeRequest): Promise<void> {
  await api.post('/auth/send-code', data)
}

export async function register(data: RegisterRequest): Promise<LoginResponse> {
  return await api.post('/auth/register', data) as any
}

export async function uploadAvatar(file: File): Promise<{ avatar_url: string }> {
  const formData = new FormData()
  formData.append('file', file)
  const res = await api.post('/auth/avatar', formData, {
    headers: { 'Content-Type': 'multipart/form-data' }
  }) as any
  return res?.data || res
}

/** 获取注视校准数据（三距离模式） */
export async function getGazeCalibration(): Promise<{ data: string | null }> {
  return await api.get('/auth/gaze-calibration') as any
}

/** 保存注视校准数据（三距离模式） */
export async function saveGazeCalibration(data: string): Promise<void> {
  await api.put('/auth/gaze-calibration', { data })
}

export interface TotpStatus {
  enabled: boolean
  pending_setup: boolean
  remaining_recovery_codes: number
}

export interface TotpSetupResult {
  secret: string
  provisioning_uri: string
  qr_code_data_url: string
}

export async function getTotpStatus(): Promise<TotpStatus> {
  return await api.get('/auth/totp/status') as any
}

export async function setupTotp(currentPassword: string): Promise<TotpSetupResult> {
  return await api.post('/auth/totp/setup', { current_password: currentPassword }) as any
}

export async function enableTotp(code: string): Promise<{ enabled: boolean; recovery_codes: string[] }> {
  return await api.post('/auth/totp/enable', { code }) as any
}

export async function disableTotp(currentPassword: string, code: string): Promise<void> {
  await api.delete('/auth/totp', { data: { current_password: currentPassword, code } })
}

export async function sendChangeEmailCode(email: string, totpCode: string): Promise<void> {
  await api.post('/auth/email/send-code', { email, totp_code: totpCode })
}

export async function changeEmail(data: {
  new_email: string
  email_code: string
  current_password: string
  totp_code: string
}): Promise<void> {
  await api.put('/auth/email', data)
}
