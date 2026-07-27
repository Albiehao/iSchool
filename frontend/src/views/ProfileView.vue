<template>
  <div class="profile-page page-container">
    <div class="page-header"><h1 class="page-title">个人中心</h1></div>

    <!-- 用户信息 -->
    <div class="admin-card profile-card">
      <div class="avatar-section">
        <div class="avatar-wrap">
          <img v-if="auth.avatarUrl" :src="auth.avatarUrl" class="avatar-img" />
          <div v-else class="avatar-circle">
            <svg width="28" height="28" viewBox="0 0 28 28" fill="none"><circle cx="14" cy="10" r="5" stroke="currentColor" stroke-width="1.5"/><path d="M4 24c0-5.5 4.5-10 10-10s10 4.5 10 10" stroke="currentColor" stroke-width="1.5" stroke-linecap="round"/></svg>
          </div>
          <div v-if="auth.isLoggedIn" class="avatar-upload-overlay" @click="triggerAvatarUpload">
            <svg width="16" height="16" viewBox="0 0 18 18" fill="none"><path d="M9 3v12M3 9h12" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"/></svg>
            <span>更换头像</span>
          </div>
        </div>
        <input ref="avatarFileInput" type="file" accept="image/*" style="display:none" @change="handleAvatarFileChange" />
        <div class="user-meta">
          <div class="display-name">{{ auth.displayName }}</div>
          <div class="username">@{{ auth.user?.username }}</div>
          <el-tag :type="auth.isAdmin ? 'danger' : 'info'" size="small">{{ auth.isAdmin ? '管理员' : '学生' }}</el-tag>
        </div>
      </div>
    </div>

    <!-- 学习统计 -->
    <div class="admin-card section-card">
      <div class="card-header"><span>学习统计</span></div>
      <div class="mini-stats">
        <div class="mini-stat"><div class="mini-stat-value">{{ formatMinutes(stats.total_minutes) }}</div><div class="mini-stat-label">总学习时长</div></div>
        <div class="mini-stat"><div class="mini-stat-value">{{ stats.completed_count }}</div><div class="mini-stat-label">完成课程</div></div>
        <div class="mini-stat"><div class="mini-stat-value">{{ stats.streak }}</div><div class="mini-stat-label">连续天数</div></div>
        <div class="mini-stat"><div class="mini-stat-value">{{ stats.active_days }}</div><div class="mini-stat-label">活跃天数</div></div>
      </div>
    </div>

    <!-- 学习热力图 -->
    <div class="admin-card section-card">
      <div class="card-header"><span>学习热力图</span></div>
      <template v-if="hasHeatmapData">
        <div class="heatmap-wrapper">
          <div class="heatmap-months"><span v-for="(l, i) in monthLabels" :key="i" class="month-label" :style="{ left: l.left + 'px' }">{{ l.text }}</span></div>
          <div class="heatmap-body">
            <div class="heatmap-days"><span class="day-label" v-for="d in ['一','三','五']" :key="d">{{ d }}</span></div>
            <div class="heatmap-grid"><div v-for="cell in heatmapCells" :key="cell.date" class="heatmap-cell-wrap"><div class="heatmap-cell" :class="'level-' + cell.level" /><div class="heatmap-tooltip">{{ cell.date }}<br /><strong>{{ cell.minutes }} 分钟</strong></div></div></div>
          </div>
          <div class="heatmap-footer"><span class="hl">少</span><span class="lc level-0" /><span class="lc level-1" /><span class="lc level-2" /><span class="lc level-3" /><span class="lc level-4" /><span class="hl">多</span></div>
        </div>
      </template>
      <div v-else class="heatmap-empty"><svg width="36" height="36" viewBox="0 0 36 36" fill="none"><rect x="4" y="4" width="28" height="28" rx="4" stroke="currentColor" stroke-width="1.5"/><path d="M12 18l4 4 8-8" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"/></svg><p>暂无学习数据，快去观看课程吧！</p></div>
    </div>

    <!-- 修改密码 -->
    <div class="admin-card section-card">
      <div class="card-header"><span>修改密码</span></div>
      <el-form ref="pwdFormRef" :model="pwdForm" :rules="pwdRules" label-width="80px" size="small">
        <el-form-item label="原密码" prop="old_password"><el-input v-model="pwdForm.old_password" type="password" show-password /></el-form-item>
        <el-form-item label="新密码" prop="new_password"><el-input v-model="pwdForm.new_password" type="password" show-password /></el-form-item>
        <el-form-item label="确认密码" prop="confirm_password"><el-input v-model="pwdForm.confirm_password" type="password" show-password /></el-form-item>
        <el-form-item label="手机令牌" prop="totp_code"><el-input v-model="pwdForm.totp_code" maxlength="6" inputmode="numeric" placeholder="6 位动态码" /></el-form-item>
        <el-form-item><el-button type="primary" :loading="pwdLoading" @click="handleChangePwd">修改密码</el-button></el-form-item>
      </el-form>
      <p v-if="pwdMsg" :class="pwdMsgType">{{ pwdMsg }}</p>
    </div>

    <!-- 换绑邮箱 -->
    <div class="admin-card section-card">
      <div class="card-header"><span>登录邮箱</span></div>
      <p class="token-desc">当前邮箱：{{ auth.user?.email || '未绑定' }}。换绑需要当前密码、手机令牌和新邮箱验证码。</p>
      <el-form label-width="80px" size="small">
        <el-form-item label="新邮箱"><el-input v-model="emailForm.new_email" type="email" placeholder="new@example.com" /></el-form-item>
        <el-form-item label="当前密码"><el-input v-model="emailForm.current_password" type="password" show-password /></el-form-item>
        <el-form-item label="手机令牌"><el-input v-model="emailForm.totp_code" maxlength="6" inputmode="numeric" placeholder="6 位动态码" /></el-form-item>
        <el-form-item label="邮箱验证码">
          <div class="email-code-row">
            <el-input v-model="emailForm.email_code" maxlength="6" inputmode="numeric" />
            <el-button :loading="emailCodeLoading" @click="handleSendEmailCode">发送验证码</el-button>
          </div>
        </el-form-item>
        <el-form-item><el-button type="primary" :loading="emailLoading" @click="handleChangeEmail">确认换绑</el-button></el-form-item>
      </el-form>
    </div>

    <!-- 手机令牌 -->
    <div class="admin-card section-card token-card">
      <div class="card-header token-header">
        <span>手机令牌</span>
        <el-tag :type="totpStatus.enabled ? 'success' : 'info'" size="small">
          {{ totpStatus.enabled ? '已启用' : '未启用' }}
        </el-tag>
      </div>
      <p class="token-desc">使用身份验证器生成动态验证码，为账号增加第二层保护。</p>
      <p v-if="totpStatus.enabled" class="recovery-count">剩余 {{ totpStatus.remaining_recovery_codes }} 个一次性恢复码</p>
      <el-button v-if="!totpStatus.enabled" type="primary" plain @click="openTotpSetup">扫码绑定手机令牌</el-button>
      <el-button v-else type="danger" plain @click="showDisableDialog = true">停用手机令牌</el-button>
    </div>

    <!-- 退出登录 -->
    <div class="admin-card section-card">
      <div class="card-header"><span>退出登录</span></div>
      <p class="logout-desc">退出后将需要重新登录</p>
      <el-button type="danger" plain @click="handleLogout">退出登录</el-button>
    </div>

    <el-dialog v-model="showSetupDialog" title="绑定手机令牌" width="min(92vw, 440px)" :close-on-click-modal="false">
      <div v-if="!totpSetup" class="token-step">
        <p>为确认是你本人操作，请先输入当前密码。</p>
        <el-input v-model="setupPassword" type="password" show-password placeholder="当前密码" @keyup.enter="generateTotpQr" />
      </div>
      <div v-else class="token-step token-qr-step">
        <p>用 Google Authenticator、Microsoft Authenticator、1Password 或 Aegis 扫描二维码。</p>
        <img :src="totpSetup.qr_code_data_url" alt="手机令牌绑定二维码" class="token-qr" />
        <div class="manual-secret">
          <span>无法扫码时手动输入</span>
          <code>{{ totpSetup.secret }}</code>
        </div>
        <el-input v-model="enableCode" maxlength="6" inputmode="numeric" autocomplete="one-time-code" placeholder="输入手机显示的 6 位动态码" @keyup.enter="confirmTotpEnable" />
      </div>
      <template #footer>
        <el-button @click="closeSetupDialog">取消</el-button>
        <el-button v-if="!totpSetup" type="primary" :loading="totpLoading" @click="generateTotpQr">生成二维码</el-button>
        <el-button v-else type="primary" :loading="totpLoading" @click="confirmTotpEnable">确认启用</el-button>
      </template>
    </el-dialog>

    <el-dialog v-model="showRecoveryDialog" title="保存恢复码" width="min(92vw, 440px)" :close-on-click-modal="false" :show-close="false" :close-on-press-escape="false">
      <div class="recovery-panel">
        <p>手机丢失时可用恢复码登录。每个只能使用一次，关闭后将不再显示。</p>
        <div class="recovery-grid"><code v-for="code in recoveryCodes" :key="code">{{ code }}</code></div>
        <el-button plain class="copy-codes" @click="copyRecoveryCodes">复制全部恢复码</el-button>
      </div>
      <template #footer><el-button type="primary" @click="finishRecoveryCodes">我已安全保存</el-button></template>
    </el-dialog>

    <el-dialog v-model="showDisableDialog" title="停用手机令牌" width="min(92vw, 420px)" :close-on-click-modal="false">
      <div class="token-step">
        <p>停用后登录将只验证密码。请输入当前密码和动态码确认。</p>
        <el-input v-model="disableForm.password" type="password" show-password placeholder="当前密码" />
        <el-input v-model="disableForm.code" maxlength="9" placeholder="动态码或恢复码" @keyup.enter="confirmTotpDisable" />
      </div>
      <template #footer>
        <el-button @click="showDisableDialog = false">取消</el-button>
        <el-button type="danger" :loading="totpLoading" @click="confirmTotpDisable">确认停用</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, computed, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import type { FormInstance, FormRules } from 'element-plus'
import { useAuthStore } from '@/stores/auth'
import { getLearningStats } from '@/api/courses'
import { uploadAvatar, getTotpStatus, setupTotp, enableTotp, disableTotp, sendChangeEmailCode, changeEmail } from '@/api/auth'
import type { TotpSetupResult } from '@/api/auth'

const router = useRouter()
const auth = useAuthStore()
const pwdFormRef = ref<FormInstance>()
const pwdLoading = ref(false)
const pwdMsg = ref('')
const pwdMsgType = ref('')
const avatarFileInput = ref<HTMLInputElement>()
const totpStatus = reactive({ enabled: false, pending_setup: false, remaining_recovery_codes: 0 })
const totpSetup = ref<TotpSetupResult | null>(null)
const showSetupDialog = ref(false)
const showRecoveryDialog = ref(false)
const showDisableDialog = ref(false)
const setupPassword = ref('')
const enableCode = ref('')
const recoveryCodes = ref<string[]>([])
const disableForm = reactive({ password: '', code: '' })
const totpLoading = ref(false)

const pwdForm = reactive({ old_password: '', new_password: '', confirm_password: '', totp_code: '' })
const emailForm = reactive({ new_email: '', current_password: '', totp_code: '', email_code: '' })
const emailCodeLoading = ref(false)
const emailLoading = ref(false)
const pwdRules: FormRules = {
  old_password: [{ required: true, message: '请输入原密码', trigger: 'blur' }],
  new_password: [{ required: true, message: '请输入新密码', trigger: 'blur' }, { min: 4, message: '密码至少4位', trigger: 'blur' }],
  confirm_password: [{ required: true, message: '请确认新密码', trigger: 'blur' }, { validator: (_rule: any, value: string, cb: Function) => value === pwdForm.new_password ? cb() : cb(new Error('两次密码不一致')), trigger: 'blur' }],
  totp_code: [{ required: true, message: '请输入手机令牌动态码', trigger: 'blur' }, { pattern: /^\d{6}$/, message: '请输入 6 位动态码', trigger: 'blur' }],
}

const stats = reactive({ total_minutes: 0, completed_count: 0, streak: 0, active_days: 0 })
const heatmapData = ref<Record<string, number>>({})

function formatMinutes(m: number): string { if (m < 60) return `${m}分钟`; const h = Math.floor(m / 60); const r = m % 60; return r > 0 ? `${h}小时${r}分` : `${h}小时` }

interface HeatmapCell { date: string; minutes: number; level: number }

const monthLabels = computed(() => {
  const labels: { text: string; left: number }[] = []; const now = new Date(); const monday53 = new Date(now)
  monday53.setDate(monday53.getDate() - 364); const dow = monday53.getDay() || 7; monday53.setDate(monday53.getDate() - (dow - 1))
  for (let i = 0; i < 53; i++) { const d = new Date(monday53); d.setDate(d.getDate() + i * 7 + 3); if (i === 0 || d.getDate() <= 7) { const prev = new Date(monday53); prev.setDate(prev.getDate() + (i - 1) * 7 + 3); if (i === 0 || d.getMonth() !== prev.getMonth()) labels.push({ text: `${d.getMonth() + 1}月`, left: i * 16 + 2 }) } }
  return labels
})

const heatmapCells = computed(() => {
  const cells: HeatmapCell[] = []; const now = new Date(); const monday53 = new Date(now)
  monday53.setDate(monday53.getDate() - 364); const dow = monday53.getDay() || 7; monday53.setDate(monday53.getDate() - (dow - 1))
  const end = new Date(now); let cursor = new Date(monday53)
  while (cursor <= end) { const ds = `${cursor.getFullYear()}-${String(cursor.getMonth()+1).padStart(2,'0')}-${String(cursor.getDate()).padStart(2,'0')}`; const m = heatmapData.value[ds] || 0; let lv = 0; if (m > 0) lv = 1; if (m >= 30) lv = 2; if (m >= 60) lv = 3; if (m >= 120) lv = 4; cells.push({ date: ds, minutes: m, level: lv }); cursor.setDate(cursor.getDate() + 1) }
  return cells
})

const hasHeatmapData = computed(() => heatmapCells.value.some(c => c.minutes > 0))

async function loadStats() {
  try { const res: any = await getLearningStats(); const d = res?.data; if (d) { stats.total_minutes = d.total_minutes || 0; stats.completed_count = d.completed_count || 0; stats.streak = d.streak || 0; stats.active_days = d.active_days || 0; heatmapData.value = d.heatmap || {} } } catch {}
}

async function loadTotpStatus() {
  try { Object.assign(totpStatus, await getTotpStatus()) } catch {}
}

onMounted(() => { loadStats(); loadTotpStatus() })

function openTotpSetup() {
  setupPassword.value = ''
  enableCode.value = ''
  totpSetup.value = null
  showSetupDialog.value = true
}

function closeSetupDialog() {
  showSetupDialog.value = false
  setupPassword.value = ''
  enableCode.value = ''
  totpSetup.value = null
}

async function generateTotpQr() {
  if (!setupPassword.value) { ElMessage.warning('请输入当前密码'); return }
  totpLoading.value = true
  try { totpSetup.value = await setupTotp(setupPassword.value) }
  catch (e: any) { ElMessage.error(e?.response?.data?.detail || '生成二维码失败') }
  finally { totpLoading.value = false }
}

async function confirmTotpEnable() {
  if (!/^\d{6}$/.test(enableCode.value)) { ElMessage.warning('请输入 6 位动态码'); return }
  totpLoading.value = true
  try {
    const result = await enableTotp(enableCode.value)
    recoveryCodes.value = result.recovery_codes
    closeSetupDialog()
    showRecoveryDialog.value = true
    await loadTotpStatus()
    await auth.fetchMe()
  } catch (e: any) { ElMessage.error(e?.response?.data?.detail || '启用失败') }
  finally { totpLoading.value = false }
}

async function copyRecoveryCodes() {
  try { await navigator.clipboard.writeText(recoveryCodes.value.join('\n')); ElMessage.success('恢复码已复制') }
  catch { ElMessage.error('复制失败，请手动记录') }
}

function finishRecoveryCodes() {
  showRecoveryDialog.value = false
  recoveryCodes.value = []
}

async function confirmTotpDisable() {
  if (!disableForm.password || !disableForm.code) { ElMessage.warning('请填写密码和动态码'); return }
  totpLoading.value = true
  try {
    await disableTotp(disableForm.password, disableForm.code)
    showDisableDialog.value = false
    disableForm.password = ''
    disableForm.code = ''
    await loadTotpStatus()
    await auth.fetchMe()
    ElMessage.success('手机令牌已停用')
  } catch (e: any) { ElMessage.error(e?.response?.data?.detail || '停用失败') }
  finally { totpLoading.value = false }
}

async function handleChangePwd() {
  const valid = await pwdFormRef.value?.validate().catch(() => false)
  if (!valid) return
  pwdLoading.value = true; pwdMsg.value = ''
  try { await auth.changePassword(pwdForm.old_password, pwdForm.new_password, pwdForm.totp_code); ElMessage.success('密码已修改'); pwdForm.old_password = ''; pwdForm.new_password = ''; pwdForm.confirm_password = ''; pwdForm.totp_code = '' }
  catch (e: any) { pwdMsg.value = e?.response?.data?.detail || '修改失败'; pwdMsgType.value = 'error-msg' }
  finally { pwdLoading.value = false }
}

async function handleSendEmailCode() {
  if (!emailForm.new_email || !emailForm.totp_code) { ElMessage.warning('请填写新邮箱和手机令牌'); return }
  emailCodeLoading.value = true
  try {
    await sendChangeEmailCode(emailForm.new_email, emailForm.totp_code)
    ElMessage.success('验证码已发送到新邮箱')
  } catch (e: any) { ElMessage.error(e?.response?.data?.detail || '发送失败') }
  finally { emailCodeLoading.value = false }
}

async function handleChangeEmail() {
  if (!emailForm.new_email || !emailForm.current_password || !emailForm.totp_code || !emailForm.email_code) {
    ElMessage.warning('请完整填写换绑验证信息')
    return
  }
  emailLoading.value = true
  try {
    await changeEmail(emailForm)
    await auth.fetchMe()
    Object.assign(emailForm, { new_email: '', current_password: '', totp_code: '', email_code: '' })
    ElMessage.success('登录邮箱已换绑')
  } catch (e: any) { ElMessage.error(e?.response?.data?.detail || '换绑失败') }
  finally { emailLoading.value = false }
}

function handleLogout() { auth.logout(); router.replace('/login') }

function triggerAvatarUpload() {
  avatarFileInput.value?.click()
}

async function handleAvatarFileChange(e: Event) {
  const target = e.target as HTMLInputElement
  const file = target.files?.[0]
  if (!file) return
  try {
    const result = await uploadAvatar(file)
    if (result.avatar_url) {
      await auth.fetchMe()
    }
    ElMessage.success('头像上传成功')
  } catch (e: any) {
    ElMessage.error(e?.response?.data?.detail || '头像上传失败')
  } finally {
    target.value = ''
  }
}
</script>

<style scoped lang="scss">
@use '@/assets/styles/variables' as *;

.profile-card { padding: 20px 24px; }
.avatar-section { display: flex; align-items: center; gap: 16px; padding: 4px 0; }

.avatar-wrap { position: relative; width: 60px; height: 60px; border-radius: 50%; overflow: hidden; flex-shrink: 0; cursor: pointer; }

.avatar-img { width: 100%; height: 100%; object-fit: cover; border-radius: 50%; }

.avatar-circle { width: 60px; height: 60px; border-radius: 50%; background: $primary-soft; color: $primary-color; display: flex; align-items: center; justify-content: center; flex-shrink: 0; }

.avatar-upload-overlay {
  position: absolute; inset: 0; border-radius: 50%;
  background: rgba(0, 0, 0, 0.5); color: #fff;
  display: flex; flex-direction: column; align-items: center; justify-content: center; gap: 2px;
  opacity: 0; transition: opacity 0.2s ease;
  font-size: 10px; line-height: 1.2;
  &:hover { opacity: 1; }
}

.user-meta { .display-name { font-size: 18px; font-family: $font-display; font-weight: $font-weight-medium; color: $text-primary; letter-spacing: -0.01em; } .username { font-size: 13px; color: $text-secondary; margin: 2px 0 6px; } }

.section-card { .card-header { padding: 0 0 16px; margin-bottom: 16px; border-bottom: 1px solid $border-color; font-size: 15px; font-family: $font-display; font-weight: $font-weight-medium; color: $text-primary; letter-spacing: -0.01em; } }

.mini-stats { display: grid; grid-template-columns: repeat(4, 1fr); gap: 8px; margin-bottom: 8px; }
.mini-stat { text-align: center; padding: 8px 0; }
.mini-stat-value { font-size: 22px; font-weight: $font-weight-heavy; color: $primary-color; line-height: 1.2; font-variant-numeric: tabular-nums; }
.mini-stat-label { font-size: 12px; color: $text-secondary; margin-top: 4px; }

.heatmap-empty { display: flex; flex-direction: column; align-items: center; justify-content: center; padding: 48px 0; color: $text-placeholder; p { margin-top: 12px; font-size: 14px; } }
.heatmap-wrapper { overflow-x: auto; padding-bottom: 8px; }
.heatmap-months { position: relative; height: 18px; margin-left: 36px; }
.month-label { position: absolute; font-size: 10px; color: $text-secondary; white-space: nowrap; }
.heatmap-body { display: flex; gap: 4px; }
.heatmap-days { display: flex; flex-direction: column; gap: 3px; padding-top: 0; width: 14px; }
.day-label { font-size: 10px; color: $text-secondary; height: 13px; line-height: 13px; text-align: right; &:nth-child(2) { margin-top: 14px; } &:nth-child(3) { margin-top: 14px; } }
.heatmap-grid { display: grid; grid-template-columns: repeat(53, 14px); grid-template-rows: repeat(7, 14px); gap: 3px; }
.heatmap-cell-wrap { position: relative; display: inline-block; }

.heatmap-cell-wrap:hover .heatmap-tooltip {
  opacity: 1; visibility: visible; transform: translateX(-50%) translateY(0);
}

.heatmap-tooltip {
  position: absolute; bottom: calc(100% + 6px); left: 50%; transform: translateX(-50%) translateY(4px);
  background: $text-primary; color: $bg-elevated; font-size: 11px; line-height: 1.4;
  padding: 4px 8px; border-radius: $border-radius-sm; white-space: nowrap;
  opacity: 0; visibility: hidden; transition: all 0.15s ease;
  z-index: 100; pointer-events: none;
  strong { font-weight: 600; }
  &::after { content: ''; position: absolute; top: 100%; left: 50%; transform: translateX(-50%); border: 4px solid transparent; border-top-color: $text-primary; }
}

.heatmap-cell { width: 14px; height: 14px; border-radius: 2px; &.level-0 { background: $bg-muted; } &.level-1 { background: rgba($success-color, 0.25); } &.level-2 { background: rgba($success-color, 0.5); } &.level-3 { background: rgba($success-color, 0.75); } &.level-4 { background: $success-color; } }
.heatmap-footer { display: flex; align-items: center; justify-content: flex-end; gap: 3px; margin-top: 6px; }
.hl { font-size: 10px; color: $text-secondary; }
.lc { width: 12px; height: 12px; border-radius: 2px; }
.lc.level-0 { background: $bg-muted; } .lc.level-1 { background: rgba($success-color, 0.25); } .lc.level-2 { background: rgba($success-color, 0.5); } .lc.level-3 { background: rgba($success-color, 0.75); } .lc.level-4 { background: $success-color; }

.logout-desc { font-size: 13px; color: $text-secondary; margin: 0 0 12px; }
.error-msg { color: $danger-color; font-size: 13px; }

.token-header { display: flex; align-items: center; justify-content: space-between; }
.token-desc, .recovery-count { margin: 0 0 12px; color: $text-secondary; font-size: 13px; line-height: 1.6; }
.recovery-count { color: $success-color; }
.token-step { display: flex; flex-direction: column; gap: 14px; p { margin: 0; color: $text-secondary; font-size: 13px; line-height: 1.65; } }
.token-qr-step { align-items: center; }
.token-qr { width: 220px; height: 220px; border-radius: 12px; background: #fff; border: 1px solid $border-color; }
.manual-secret { width: 100%; text-align: center; span { display: block; margin-bottom: 5px; color: $text-secondary; font-size: 12px; } code { display: block; padding: 9px; border-radius: 8px; background: $bg-muted; color: $text-primary; font-size: 13px; letter-spacing: .08em; word-break: break-all; } }
.recovery-panel { p { margin: 0 0 16px; color: $text-secondary; font-size: 13px; line-height: 1.65; } }
.recovery-grid { display: grid; grid-template-columns: repeat(2, 1fr); gap: 8px; code { padding: 9px 10px; text-align: center; border-radius: 7px; background: $bg-muted; color: $text-primary; font-size: 14px; letter-spacing: .08em; } }
.copy-codes { width: 100%; margin-top: 14px; }
.email-code-row { width: 100%; display: grid; grid-template-columns: minmax(0, 1fr) auto; gap: 8px; }

@media (max-width: 600px) {
  .recovery-grid { grid-template-columns: 1fr; }
  .token-qr { width: 190px; height: 190px; }
}
</style>
