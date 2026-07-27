<template>
  <main class="login-page">
    <section class="login-shell">
      <div class="brand-panel">
        <div class="brand-mark">学</div>
        <p class="eyebrow">ISCHOOL LEARNING STUDIO</p>
        <h1>把今天的学习，稳稳向前推进。</h1>
        <p class="brand-copy">课程、计划、任务和学习数据，放在一个安静清楚的工作台里。</p>
        <div class="brand-note"><span /> 手机令牌仅用于高风险操作</div>
      </div>

      <div class="login-card">
        <div class="card-heading">
          <p>欢迎回来</p>
          <h2>登录 iSchool</h2>
        </div>

        <div class="mode-switch" role="tablist" aria-label="登录方式">
          <button type="button" :class="{ active: mode === 'code' }" @click="mode = 'code'">验证码登录</button>
          <button type="button" :class="{ active: mode === 'password' }" @click="mode = 'password'">账号密码</button>
        </div>

        <el-form
          v-if="mode === 'code'"
          ref="codeFormRef"
          :model="codeForm"
          :rules="codeRules"
          label-width="0"
          size="large"
          @keyup.enter="handleCodeLogin"
        >
          <el-form-item prop="email">
            <el-input v-model="codeForm.email" type="email" placeholder="已绑定邮箱" autocomplete="email" />
          </el-form-item>
          <el-form-item prop="code">
            <div class="code-row">
              <el-input v-model="codeForm.code" placeholder="6 位邮箱验证码" maxlength="6" inputmode="numeric" autocomplete="one-time-code" />
              <el-button :disabled="codeCountdown > 0" :loading="sendingCode" @click="handleSendCode">
                {{ codeCountdown > 0 ? `${codeCountdown}s` : '发送验证码' }}
              </el-button>
            </div>
          </el-form-item>
          <el-button type="primary" :loading="loading" class="primary-btn" @click="handleCodeLogin">
            {{ loading ? '正在登录' : '登录' }}
          </el-button>
        </el-form>

        <el-form
          v-else
          ref="passwordFormRef"
          :model="passwordForm"
          :rules="passwordRules"
          label-width="0"
          size="large"
          @keyup.enter="handlePasswordLogin"
        >
          <el-form-item prop="username">
            <el-input v-model="passwordForm.username" placeholder="用户名" autocomplete="username" />
          </el-form-item>
          <el-form-item prop="password">
            <el-input v-model="passwordForm.password" type="password" show-password placeholder="密码" autocomplete="current-password" />
          </el-form-item>
          <el-button type="primary" :loading="loading" class="primary-btn" @click="handlePasswordLogin">
            {{ loading ? '正在登录' : '登录' }}
          </el-button>
        </el-form>

        <p v-if="errorMsg" class="error-msg">{{ errorMsg }}</p>
        <p class="login-help">修改密码、换绑邮箱需要手机令牌二次确认；普通登录不需要令牌。</p>
        <p class="auth-link">还没有账号？<router-link to="/register">注册新账号</router-link></p>
      </div>
    </section>
  </main>
</template>

<script setup lang="ts">
import { onBeforeUnmount, reactive, ref } from 'vue'
import { useRouter } from 'vue-router'
import type { FormInstance, FormRules } from 'element-plus'
import { sendLoginCode } from '@/api/auth'
import { useAuthStore } from '@/stores/auth'

const router = useRouter()
const auth = useAuthStore()
const mode = ref<'code' | 'password'>('password')
const codeFormRef = ref<FormInstance>()
const passwordFormRef = ref<FormInstance>()
const loading = ref(false)
const sendingCode = ref(false)
const errorMsg = ref('')
const codeCountdown = ref(0)
const codeForm = reactive({ email: '', code: '' })
const passwordForm = reactive({ username: 'admin', password: '' })
const codeRules: FormRules = {
  email: [{ required: true, message: '请输入邮箱', trigger: 'blur' }, { type: 'email', message: '邮箱格式不正确', trigger: 'blur' }],
  code: [{ required: true, message: '请输入验证码', trigger: 'blur' }, { pattern: /^\d{6}$/, message: '请输入 6 位数字验证码', trigger: 'blur' }],
}
const passwordRules: FormRules = {
  username: [{ required: true, message: '请输入用户名', trigger: 'blur' }],
  password: [{ required: true, message: '请输入密码', trigger: 'blur' }],
}
let countdownTimer: number | undefined

function detailMessage(error: any, fallback: string) {
  const detail = error?.response?.data?.detail
  return typeof detail === 'string' ? detail : detail?.message || fallback
}

function clearTimer() {
  if (countdownTimer) window.clearInterval(countdownTimer)
  countdownTimer = undefined
}

async function handleSendCode() {
  if (!codeForm.email.trim()) {
    errorMsg.value = '请先输入邮箱'
    return
  }
  sendingCode.value = true
  errorMsg.value = ''
  try {
    await sendLoginCode(codeForm.email.trim())
    codeCountdown.value = 60
    clearTimer()
    countdownTimer = window.setInterval(() => {
      codeCountdown.value -= 1
      if (codeCountdown.value <= 0) clearTimer()
    }, 1000)
  } catch (error: any) {
    errorMsg.value = detailMessage(error, '验证码发送失败')
  } finally {
    sendingCode.value = false
  }
}

async function handleCodeLogin() {
  const valid = await codeFormRef.value?.validate().catch(() => false)
  if (!valid) return
  loading.value = true
  errorMsg.value = ''
  try {
    await auth.login({ email: codeForm.email.trim(), code: codeForm.code.trim() })
    router.replace('/')
  } catch (error: any) {
    errorMsg.value = detailMessage(error, '登录失败，请检查邮箱和验证码')
  } finally {
    loading.value = false
  }
}

async function handlePasswordLogin() {
  const valid = await passwordFormRef.value?.validate().catch(() => false)
  if (!valid) return
  loading.value = true
  errorMsg.value = ''
  try {
    await auth.passwordLogin({
      username: passwordForm.username.trim(),
      password: passwordForm.password,
    })
    router.replace('/')
  } catch (error: any) {
    errorMsg.value = detailMessage(error, '登录失败，请检查账号和密码')
  } finally {
    loading.value = false
  }
}

onBeforeUnmount(clearTimer)
</script>

<style scoped lang="scss">
@use '@/assets/styles/variables' as *;

.login-page {
  min-height: 100vh;
  display: grid;
  place-items: center;
  padding: 28px;
  color: #18362d;
  background:
    linear-gradient(135deg, rgba(255, 255, 255, .72), rgba(237, 241, 236, .9)),
    #edf1ec;
}

.login-shell {
  width: min(920px, 100%);
  min-height: 560px;
  display: grid;
  grid-template-columns: 1fr 1fr;
  overflow: hidden;
  border: 1px solid #d9dfd7;
  border-radius: 12px;
  box-shadow: 0 18px 52px rgba(35, 57, 47, .12);
}

.brand-panel {
  position: relative;
  display: flex;
  flex-direction: column;
  justify-content: center;
  padding: 60px;
  color: #f8f3e9;
  background:
    linear-gradient(150deg, rgba(18, 58, 45, .96), rgba(35, 73, 61, .94)),
    repeating-linear-gradient(45deg, transparent 0 18px, rgba(255, 255, 255, .04) 18px 19px);
}

.brand-mark {
  width: 46px;
  height: 46px;
  display: grid;
  place-items: center;
  border: 1px solid rgba(255, 255, 255, .35);
  border-radius: 8px;
  font: 600 22px/1 Georgia, serif;
}

.eyebrow {
  margin: 36px 0 14px;
  color: #d7aa83;
  font-size: 11px;
  letter-spacing: .18em;
}

.brand-panel h1 {
  max-width: 360px;
  margin: 0;
  font: 500 36px/1.35 Georgia, 'Noto Serif SC', serif;
}

.brand-copy {
  max-width: 330px;
  margin: 20px 0 0;
  color: rgba(255, 255, 255, .72);
  line-height: 1.8;
}

.brand-note {
  position: absolute;
  left: 60px;
  bottom: 42px;
  display: flex;
  gap: 9px;
  align-items: center;
  color: rgba(255, 255, 255, .66);
  font-size: 12px;
}

.brand-note span {
  width: 7px;
  height: 7px;
  border-radius: 50%;
  background: #79d19d;
}

.login-card {
  padding: 52px 46px 36px;
  background: #fffdf8;
}

.card-heading p {
  margin: 0 0 8px;
  color: #996548;
  font-size: 13px;
  letter-spacing: .1em;
}

.card-heading h2 {
  margin: 0;
  font: 600 28px/1.2 Georgia, 'Noto Serif SC', serif;
}

.mode-switch {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 0;
  margin: 30px 0 24px;
  border: 1px solid #d9dfd7;
  border-radius: 8px;
  overflow: hidden;
}

.mode-switch button {
  height: 42px;
  border: 0;
  color: #66746d;
  background: #f5f6f2;
  cursor: pointer;
}

.mode-switch button + button {
  border-left: 1px solid #d9dfd7;
}

.mode-switch button.active {
  color: #18362d;
  background: #ffffff;
  font-weight: 600;
}

.code-row {
  width: 100%;
  display: grid;
  grid-template-columns: minmax(0, 1fr) 112px;
  gap: 8px;
}

.primary-btn {
  width: 100%;
  height: 46px;
  margin-top: 4px;
  border-radius: 8px;
  font-size: 15px;
  letter-spacing: .06em;
}

.login-help {
  margin: 18px 0 0;
  color: #817b72;
  font-size: 12px;
  line-height: 1.6;
}

.error-msg {
  margin: 14px 0 0;
  text-align: center;
  color: #b84d3d;
  font-size: 13px;
}

.auth-link {
  margin: 22px 0 0;
  text-align: center;
  color: #7c877f;
  font-size: 13px;
}

.auth-link a {
  color: #996548;
  text-decoration: none;
}

@media (max-width: 720px) {
  .login-page {
    padding: 14px;
    align-items: start;
  }

  .login-shell {
    min-height: auto;
    grid-template-columns: 1fr;
    margin-top: 5vh;
  }

  .brand-panel {
    padding: 28px 30px;
  }

  .brand-panel h1 {
    font-size: 26px;
  }

  .brand-copy,
  .brand-note {
    display: none;
  }

  .eyebrow {
    margin: 18px 0 8px;
  }

  .login-card {
    padding: 34px 26px 30px;
  }
}
</style>
