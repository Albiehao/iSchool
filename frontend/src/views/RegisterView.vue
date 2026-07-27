<template>
  <div class="register-page">
    <div class="register-card">
      <div class="card-glow" />
      <div class="register-brand">
        <span class="brand-icon">
          <svg width="22" height="22" viewBox="0 0 16 16" fill="none">
            <path d="M3 2h10a1 1 0 011 1v10a1 1 0 01-1 1H3a1 1 0 01-1-1V3a1 1 0 011-1z" fill="currentColor" opacity="0.2"/>
            <path d="M5 4.5h6M5 8h6M5 11.5h4" stroke="currentColor" stroke-width="1.3" stroke-linecap="round"/>
          </svg>
        </span>
        <h1 class="register-title">学舟</h1>
        <p class="register-subtitle">创建新账号</p>
      </div>
      <el-form ref="formRef" :model="form" :rules="rules" label-width="0" size="large" @keyup.enter="handleRegister">
        <el-form-item prop="username">
          <el-input v-model="form.username" placeholder="用户名">
            <template #prefix>
              <svg width="16" height="16" viewBox="0 0 16 16" fill="none"><circle cx="8" cy="5.5" r="2.8" stroke="currentColor" stroke-width="1.3"/><path d="M2 14c0-3.3 2.7-6 6-6s6 2.7 6 6" stroke="currentColor" stroke-width="1.3" stroke-linecap="round"/></svg>
            </template>
          </el-input>
        </el-form-item>
        <el-form-item prop="email">
          <el-input v-model="form.email" placeholder="邮箱">
            <template #prefix>
              <svg width="16" height="16" viewBox="0 0 16 16" fill="none"><rect x="2" y="4" width="12" height="8" rx="1.5" stroke="currentColor" stroke-width="1.3"/><path d="M2 4l6 5 6-5" stroke="currentColor" stroke-width="1.3" stroke-linecap="round" stroke-linejoin="round"/></svg>
            </template>
            <template #append>
              <el-button class="code-btn" :loading="sendingCode" :disabled="sendDisabled" @click="handleSendCode">
                {{ sendDisabled ? `${countdown}s` : '获取验证码' }}
              </el-button>
            </template>
          </el-input>
        </el-form-item>
        <el-form-item prop="code">
          <el-input v-model="form.code" placeholder="验证码">
            <template #prefix>
              <svg width="16" height="16" viewBox="0 0 16 16" fill="none"><rect x="3" y="7" width="10" height="7" rx="1.5" stroke="currentColor" stroke-width="1.3"/><path d="M5.5 7V4.5a2.5 2.5 0 015 0V7" stroke="currentColor" stroke-width="1.3" stroke-linecap="round"/></svg>
            </template>
          </el-input>
        </el-form-item>
        <el-form-item prop="password">
          <el-input v-model="form.password" type="password" placeholder="密码（至少4位）" show-password>
            <template #prefix>
              <svg width="16" height="16" viewBox="0 0 16 16" fill="none"><rect x="3" y="7" width="10" height="7" rx="1.5" stroke="currentColor" stroke-width="1.3"/><path d="M5.5 7V4.5a2.5 2.5 0 015 0V7" stroke="currentColor" stroke-width="1.3" stroke-linecap="round"/></svg>
            </template>
          </el-input>
        </el-form-item>
        <el-form-item>
          <el-button type="primary" :loading="loading" class="register-btn" @click="handleRegister">
            {{ loading ? '注册中...' : '注 册' }}
          </el-button>
        </el-form-item>
      </el-form>
      <p class="auth-link">已有账号？<router-link to="/login">立即登录</router-link></p>
      <p v-if="errorMsg" class="error-msg">{{ errorMsg }}</p>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, computed, onUnmounted } from 'vue'
import { useRouter } from 'vue-router'
import type { FormInstance, FormRules } from 'element-plus'
import { useAuthStore } from '@/stores/auth'

const router = useRouter()
const auth = useAuthStore()
const formRef = ref<FormInstance>()
const loading = ref(false)
const sendingCode = ref(false)
const countdown = ref(60)
const sendDisabled = computed(() => countdown.value < 60)
const errorMsg = ref('')

const form = reactive({ username: '', email: '', code: '', password: '' })
const rules: FormRules = {
  username: [{ required: true, message: '请输入用户名', trigger: 'blur' }],
  email: [{ required: true, message: '请输入邮箱', trigger: 'blur' }, { type: 'email', message: '邮箱格式不正确', trigger: 'blur' }],
  code: [{ required: true, message: '请输入验证码', trigger: 'blur' }],
  password: [{ required: true, message: '请输入密码', trigger: 'blur' }, { min: 4, message: '密码至少4位', trigger: 'blur' }],
}

let timer: ReturnType<typeof setInterval> | null = null

onUnmounted(() => { if (timer) clearInterval(timer) })

async function handleSendCode() {
  if (!form.email) { errorMsg.value = '请先输入邮箱'; return }
  sendingCode.value = true
  try {
    await auth.sendCode(form.email)
    countdown.value = 60
    timer = setInterval(() => { countdown.value--; if (countdown.value <= 0 && timer) { clearInterval(timer); timer = null } }, 1000)
  } catch (e: any) { errorMsg.value = e?.response?.data?.detail || '发送验证码失败' }
  finally { sendingCode.value = false }
}

async function handleRegister() {
  const valid = await formRef.value?.validate().catch(() => false)
  if (!valid) return
  loading.value = true; errorMsg.value = ''
  try {
    await auth.register({ username: form.username, email: form.email, code: form.code, password: form.password })
    router.replace('/')
  } catch (e: any) { errorMsg.value = e?.response?.data?.detail || '注册失败' }
  finally { loading.value = false }
}
</script>

<style scoped lang="scss">
@use '@/assets/styles/variables' as *;

.register-page {
  height: 100vh; display: flex; align-items: center; justify-content: center;
  background: $bg-color; position: relative; overflow: hidden;
  &::before {
    content: '';
    position: absolute;
    top: -20%; left: 50%; transform: translateX(-50%);
    width: 700px; height: 700px;
    background: radial-gradient(circle, rgba(201, 100, 66, 0.06) 0%, transparent 65%);
    pointer-events: none;
  }
}

.register-card {
  position: relative;
  width: 420px;
  padding: 36px 36px 32px;
  background: rgba(250, 249, 245, 0.85);
  backdrop-filter: blur(24px);
  -webkit-backdrop-filter: blur(24px);
  border-radius: $border-radius-xl;
  border: 1px solid rgba(255, 255, 255, 0.7);
  border-bottom-color: rgba(0, 0, 0, 0.04);
  box-shadow: 0 0 0 1px rgba(0, 0, 0, 0.03), 0 8px 32px rgba(0, 0, 0, 0.06);
  animation: scale-in $duration-slow $ease-spring both;
}

.card-glow {
  position: absolute;
  top: 0; left: 20%; right: 20%; height: 1px;
  background: linear-gradient(90deg, transparent, rgba(255,255,255,0.8), transparent);
}

.register-brand { text-align: center; margin-bottom: 24px; }

.brand-icon {
  display: inline-flex; width: 46px; height: 46px; border-radius: $border-radius-base;
  background: $primary-color; color: #fff;
  align-items: center; justify-content: center;
  margin-bottom: 14px;
  box-shadow: 0 0 0 1px $primary-color, 0 2px 8px rgba($primary-color, 0.15);
}

.register-title {
  font-family: $font-display; font-size: $font-size-xxl;
  font-weight: $font-weight-medium; color: $text-primary;
  letter-spacing: -0.01em; margin: 0 0 4px;
}

.register-subtitle { font-size: $font-size-sm; color: $text-secondary; margin: 0; }

.register-btn {
  width: 100%; height: 44px;
  font-size: 15px; letter-spacing: 0.08em;
  border-radius: $border-radius-base;
}

.code-btn { white-space: nowrap; }

.error-msg {
  text-align: center; color: $danger-color;
  font-size: $font-size-sm; margin: $spacing-sm 0 0;
}

.auth-link {
  text-align: center; font-size: $font-size-sm;
  color: $text-secondary; margin: 18px 0 0;
  a { color: $primary-color; font-weight: $font-weight-medium;
    &:hover { text-decoration: underline; }
  }
}
</style>
