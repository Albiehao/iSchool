<template>
  <div class="admin-settings page-container">
    <div class="page-header"><h1 class="page-title">系统设置</h1></div>

    <!-- AI 配置 -->
    <div class="admin-card">
      <div class="card-header">
        <svg width="16" height="16" viewBox="0 0 16 16" fill="none" style="margin-right:6px"><circle cx="8" cy="8" r="6" stroke="currentColor" stroke-width="1.3"/><path d="M8 5v6M5 8h6" stroke="currentColor" stroke-width="1.3" stroke-linecap="round"/></svg>
        AI 助手配置
        <span class="email-hint">连接 Yuxi 平台，选择学习助手</span>
      </div>
      <el-form :model="aiForm" label-width="120px" size="small">
        <el-form-item label="Yuxi 地址">
          <el-input v-model="aiForm.base_url" placeholder="http://192.168.15.101:5050" />
        </el-form-item>
        <el-form-item label="登录账号">
          <el-input v-model="aiForm.username" placeholder="Yuxi 账号" />
        </el-form-item>
        <el-form-item label="登录密码">
          <el-input v-model="aiForm.password" type="password" show-password placeholder="Yuxi 密码" />
        </el-form-item>
        <el-form-item label="选择 Agent">
          <div style="display:flex;gap:8px;width:100%">
            <el-select v-model="aiForm.agent_slug" placeholder="先查询可用 Agent" style="flex:1" :disabled="!agents.length">
              <el-option v-for="a in agents" :key="a.slug" :label="a.name" :value="a.slug">
                <span>{{ a.name }}</span>
                <span style="color:#87867f;font-size:12px;margin-left:6px">{{ a.slug }}</span>
              </el-option>
            </el-select>
            <el-button :loading="agentsLoading" @click="fetchAgents">查询 Agent</el-button>
          </div>
        </el-form-item>
        <div v-if="agents.length > 0" style="margin:-4px 0 8px 120px;font-size:12px;color:#87867f">
          当前已选: <strong>{{ selectedAgentName || '未选择' }}</strong>
        </div>
        <el-form-item>
          <el-button type="primary" :loading="aiSaving" @click="handleSaveAi">保存 AI 配置</el-button>
        </el-form-item>
      </el-form>
    </div>

    <div class="admin-card email-card">
      <div class="card-header">
        <svg width="16" height="16" viewBox="0 0 16 16" fill="none" style="margin-right:6px"><rect x="2" y="4" width="12" height="8" rx="1.5" stroke="currentColor" stroke-width="1.3"/><path d="M2 4l6 5 6-5" stroke="currentColor" stroke-width="1.3" stroke-linecap="round" stroke-linejoin="round"/></svg>
        邮箱配置（IMAP）
        <span class="email-hint">用于发送注册验证码</span>
      </div>
      <div class="presets">
        <span class="presets-label">快速选择：</span>
        <el-button v-for="(preset, name) in emailPresets" :key="name" size="small" :type="selectedPreset === name ? 'primary' : 'default'" @click="applyPreset(name, preset)">{{ name }}</el-button>
      </div>
      <el-form :model="emailForm" label-width="120px" size="small">
        <div class="section-label">IMAP 接收服务器</div>
        <el-row :gutter="16">
          <el-col :span="12"><el-form-item label="IMAP 服务器"><el-input v-model="emailForm.imap_host" placeholder="imap.qq.com" /></el-form-item></el-col>
          <el-col :span="6"><el-form-item label="端口"><el-input v-model="emailForm.imap_port" placeholder="993" /></el-form-item></el-col>
          <el-col :span="6"><el-form-item label="SSL"><el-switch v-model="emailForm.imap_use_ssl" /></el-form-item></el-col>
        </el-row>
        <div class="section-label">SMTP 发送服务器</div>
        <el-row :gutter="16">
          <el-col :span="12"><el-form-item label="SMTP 服务器"><el-input v-model="emailForm.smtp_host" placeholder="smtp.qq.com" /></el-form-item></el-col>
          <el-col :span="6"><el-form-item label="端口"><el-input v-model="emailForm.smtp_port" placeholder="465" /></el-form-item></el-col>
          <el-col :span="6"><el-form-item label="TLS"><el-switch v-model="emailForm.smtp_use_tls" /></el-form-item></el-col>
        </el-row>
        <div class="section-label">账号信息</div>
        <el-row :gutter="16">
          <el-col :span="12"><el-form-item label="邮箱地址"><el-input v-model="emailForm.email_username" placeholder="user@qq.com" /></el-form-item></el-col>
          <el-col :span="12"><el-form-item label="授权码"><el-input v-model="emailForm.email_password" type="password" show-password placeholder="IMAP 授权码（非登录密码）" /></el-form-item></el-col>
        </el-row>
        <el-row :gutter="16"><el-col :span="12"><el-form-item label="发件人地址"><el-input v-model="emailForm.email_from" placeholder="通常和邮箱地址一致" /></el-form-item></el-col></el-row>
        <el-divider />
        <el-form-item><el-button type="primary" :loading="saving" @click="handleSaveEmail">保存配置</el-button><el-button v-if="hasEmailConfig" @click="handleTestEmail">测试发送</el-button></el-form-item>
      </el-form>
    </div>

    <!-- 不再展示通用配置表：AI 配置走 /ai/config API，邮箱配置走专用表单，
         其他内部配置（chat_history_* 等）不应暴露在设置页面 -->
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, computed, onMounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import api from '@/api/index'

interface EmailPreset { imap_host: string; imap_port: string; imap_use_ssl: string; smtp_host: string; smtp_port: string; smtp_use_tls: string }

const emailPresets: Record<string, EmailPreset> = {
  'QQ邮箱': { imap_host: 'imap.qq.com', imap_port: '993', imap_use_ssl: 'true', smtp_host: 'smtp.qq.com', smtp_port: '587', smtp_use_tls: 'true' },
  '163邮箱': { imap_host: 'imap.163.com', imap_port: '993', imap_use_ssl: 'true', smtp_host: 'smtp.163.com', smtp_port: '587', smtp_use_tls: 'true' },
  '126邮箱': { imap_host: 'imap.126.com', imap_port: '993', imap_use_ssl: 'true', smtp_host: 'smtp.126.com', smtp_port: '587', smtp_use_tls: 'true' },
  Outlook: { imap_host: 'outlook.office365.com', imap_port: '993', imap_use_ssl: 'true', smtp_host: 'smtp.office365.com', smtp_port: '587', smtp_use_tls: 'true' },
  Gmail: { imap_host: 'imap.gmail.com', imap_port: '993', imap_use_ssl: 'true', smtp_host: 'smtp.gmail.com', smtp_port: '587', smtp_use_tls: 'true' },
}

const loading = ref(false)
const saving = ref(false)
const hasEmailConfig = ref(false)
const selectedPreset = ref('')

const emailForm = reactive({ imap_host: '', imap_port: '993', imap_use_ssl: true, smtp_host: '', smtp_port: '465', smtp_use_tls: true, email_username: '', email_password: '', email_from: '' })

// AI 配置
interface AgentInfo { slug: string; name: string; description: string }
const aiForm = reactive({ base_url: '', username: '', password: '', agent_slug: '' })
const agents = ref<AgentInfo[]>([])
const agentsLoading = ref(false)
const aiSaving = ref(false)
const selectedAgentName = computed(() => agents.value.find(a => a.slug === aiForm.agent_slug)?.name || aiForm.agent_slug)

async function fetchAgents() {
  if (!aiForm.base_url || !aiForm.username || !aiForm.password) { ElMessage.warning('请先填写 Yuxi 地址和登录账号'); return }
  agentsLoading.value = true
  try {
    const res: any = await api.get('/ai/agents')
    agents.value = res?.data?.items || []
    if (!agents.value.length) { ElMessage.info('未查询到可用 Agent'); return }
    ElMessage.success(`查询到 ${agents.value.length} 个 Agent`)
    // 自动选中当前配置的 agent
    if (aiForm.agent_slug && !agents.value.some(a => a.slug === aiForm.agent_slug)) {
      aiForm.agent_slug = agents.value[0].slug
    }
  } catch (e: any) {
    ElMessage.error(e?.response?.data?.detail || '查询失败')
  } finally { agentsLoading.value = false }
}

async function handleSaveAi() {
  if (!aiForm.base_url || !aiForm.username || !aiForm.password) { ElMessage.warning('请填写 Yuxi 地址和登录账号'); return }
  aiSaving.value = true
  try {
    const payload: any = { yuxi_base_url: aiForm.base_url, yuxi_username: aiForm.username, yuxi_agent_slug: aiForm.agent_slug }
    // 只有密码改了才传（避免 ******* 覆盖）
    if (aiForm.password && aiForm.password !== '********') {
      payload.yuxi_password = aiForm.password
    }
    await api.put('/ai/config', payload)
    ElMessage.success('AI 配置已保存')
  } catch (e: any) { ElMessage.error(e?.response?.data?.detail || '保存失败') }
  finally { aiSaving.value = false }
}

function applyPreset(name: string, preset: EmailPreset) { selectedPreset.value = name; Object.assign(emailForm, { imap_host: preset.imap_host, imap_port: preset.imap_port, imap_use_ssl: preset.imap_use_ssl === 'true', smtp_host: preset.smtp_host, smtp_port: preset.smtp_port, smtp_use_tls: preset.smtp_use_tls === 'true' }) }

onMounted(async () => {
  loading.value = true
  try {
    const res: any = await api.get('/config')
    const items = Array.isArray(res?.data) ? res.data : (res?.data?.items || [])
    const kv: Record<string, string> = {}
    for (const item of items) kv[item.config_key] = item.config_value
    if (kv['imap_host']) emailForm.imap_host = kv['imap_host']
    if (kv['imap_port']) emailForm.imap_port = kv['imap_port']
    if (kv['imap_use_ssl']) emailForm.imap_use_ssl = kv['imap_use_ssl'] === 'true'
    if (kv['smtp_host']) { emailForm.smtp_host = kv['smtp_host']; hasEmailConfig.value = true }
    if (kv['smtp_port']) emailForm.smtp_port = kv['smtp_port']
    if (kv['smtp_use_tls']) emailForm.smtp_use_tls = kv['smtp_use_tls'] !== 'false'
    if (kv['email_username']) emailForm.email_username = kv['email_username']
    if (kv['email_password']) emailForm.email_password = kv['email_password']
    if (kv['email_from']) emailForm.email_from = kv['email_from']
    // 加载 AI 配置
    try {
      const aiRes: any = await api.get('/ai/config')
      const ai = aiRes?.data || {}
      if (ai.yuxi_base_url) aiForm.base_url = ai.yuxi_base_url
      if (ai.yuxi_username) aiForm.username = ai.yuxi_username
      if (ai.yuxi_agent_slug) aiForm.agent_slug = ai.yuxi_agent_slug
    } catch { /* ignore */ }
  } finally { loading.value = false }
})

async function handleSaveEmail() {
  saving.value = true
  try {
    const entries = [
      { key: 'imap_host', value: emailForm.imap_host, desc: 'IMAP 服务器地址' },
      { key: 'imap_port', value: emailForm.imap_port, desc: 'IMAP 端口' },
      { key: 'imap_use_ssl', value: emailForm.imap_use_ssl ? 'true' : 'false', desc: 'IMAP 使用 SSL' },
      { key: 'smtp_host', value: emailForm.smtp_host, desc: 'SMTP 服务器地址' },
      { key: 'smtp_port', value: emailForm.smtp_port, desc: 'SMTP 端口' },
      { key: 'smtp_use_tls', value: emailForm.smtp_use_tls ? 'true' : 'false', desc: 'SMTP 使用 TLS' },
      { key: 'email_username', value: emailForm.email_username, desc: '邮箱账号' },
      { key: 'email_password', value: emailForm.email_password, desc: '邮箱授权码' },
      { key: 'email_from', value: emailForm.email_from || emailForm.email_username, desc: '发件人邮箱' },
    ]
    for (const entry of entries) await api.put(`/config/${entry.key}`, { config_value: entry.value, description: entry.desc })
    ElMessage.success('邮箱配置已保存'); hasEmailConfig.value = true
  } catch (e: any) { ElMessage.error(e?.response?.data?.detail || '保存失败') }
  finally { saving.value = false }
}

async function handleTestEmail() {
  try { const { value: testEmail } = await ElMessageBox.prompt('输入测试接收邮箱', '测试邮件发送', { confirmButtonText: '发送', cancelButtonText: '取消', inputPattern: /^[^\s@]+@[^\s@]+\.[^\s@]+$/, inputErrorMessage: '邮箱格式不正确' }); await api.post('/auth/send-code', { email: testEmail }); ElMessage.success('测试邮件已发送') } catch {}
}


</script>

<style scoped lang="scss">
@use '@/assets/styles/variables' as *;

.card-header { display: flex; align-items: center; font-size: 15px; font-family: $font-display; font-weight: $font-weight-medium; color: $text-primary; letter-spacing: -0.01em; margin-bottom: 16px; padding-bottom: 16px; border-bottom: 1px solid $border-color; }

.email-hint { font-size: 12px; color: $text-secondary; font-weight: normal; margin-left: 8px; }

.presets { display: flex; align-items: center; gap: 6px; margin-bottom: 16px; padding: 10px 16px; @include glass(0.5, 8px); border-radius: $border-radius-base; }
.presets-label { font-size: 12px; color: $text-secondary; white-space: nowrap; }
.section-label { font-size: 12px; font-weight: $font-weight-bold; color: $text-secondary; margin: 0 0 6px; padding-bottom: 4px; border-bottom: 1px dashed $border-color; letter-spacing: 0.03em; }
</style>
