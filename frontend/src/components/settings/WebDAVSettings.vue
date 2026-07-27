<template>
  <div class="webdav-settings">
    <div class="section-header">
      <p class="hint">配置 AList 网络存储。启用后会自动挂载到 <code>/videos/&lt;别名&gt;</code>。</p>
      <el-button type="primary" @click="openCreate">
        <svg width="14" height="14" viewBox="0 0 14 14" fill="none" style="margin-right:4px"><path d="M7 2v10M2 7h10" stroke="currentColor" stroke-width="1.5" stroke-linecap="round"/></svg>新增 AList 源
      </el-button>
    </div>
    <div v-loading="loading" class="source-list">
      <el-empty v-if="sources.length === 0 && !loading" description="还没有 WebDAV 源" />
      <div v-for="src in sources" :key="src.id" class="source-item">
        <div class="source-main">
          <div class="source-title">
            <span class="name">{{ src.display_name || src.name }}</span>
            <el-tag v-if="src.is_mounted" type="success" size="small">已挂载</el-tag>
            <el-tag v-else-if="src.is_enabled" type="warning" size="small">未挂载</el-tag>
            <el-tag v-else type="info" size="small">已禁用</el-tag>
            <el-tag v-if="src.read_only" size="small">只读</el-tag>
          </div>
          <div class="source-meta"><span class="mono">{{ src.mount_point }}</span><span class="dot">·</span><span class="mono url">{{ src.url }}</span></div>
          <div v-if="src.last_mount_error" class="error-line"><svg width="14" height="14" viewBox="0 0 14 14" fill="none" style="margin-right:2px"><circle cx="7" cy="7" r="6" stroke="currentColor" stroke-width="1.3"/><path d="M7 4.5v3M7 9.5v.5" stroke="currentColor" stroke-width="1.3" stroke-linecap="round"/></svg><span>{{ src.last_mount_error }}</span></div>
        </div>
        <div class="source-actions">
          <el-button type="primary" link :loading="testLoadingId === src.id" @click="handleTest(src)">测试连接</el-button>
          <el-button v-if="!src.is_mounted" type="primary" link :loading="opLoadingId === src.id" @click="handleMount(src)">挂载</el-button>
          <el-button v-else type="warning" link :loading="opLoadingId === src.id" @click="handleUnmount(src)">卸载</el-button>
          <el-button type="primary" link @click="openEdit(src)">编辑</el-button>
          <el-button type="danger" link @click="handleDelete(src)">删除</el-button>
        </div>
      </div>
    </div>
    <el-dialog v-model="dialogVisible" :title="editingId ? '编辑 AList 源' : '新增 AList 源'" width="520px" :close-on-click-modal="false" append-to-body>
      <el-form ref="formRef" :model="form" :rules="rules" label-width="90px">
        <el-form-item label="别名" prop="name"><el-input v-model="form.name" placeholder="英文/数字，将作为子目录名" :disabled="!!editingId" /></el-form-item>
        <el-form-item label="展示名"><el-input v-model="form.display_name" placeholder="可含中文" /></el-form-item>
        <el-form-item label="地址" prop="url"><el-input v-model="form.url" placeholder="http://host:port/dav/" /></el-form-item>
        <el-form-item label="账号"><el-input v-model="form.username" placeholder="AList 登录账号" /></el-form-item>
        <el-form-item label="密码"><el-input v-model="form.password" type="password" show-password :placeholder="editingId ? '留空使用已保存密码' : 'AList 登录密码'" /></el-form-item>
        <el-form-item label="只读"><el-switch v-model="form.read_only" /><span class="switch-hint">推荐开启</span></el-form-item>
        <el-form-item label="启用"><el-switch v-model="form.is_enabled" /><span class="switch-hint">启用后自动挂载</span></el-form-item>
      </el-form>
      <template #footer><el-button @click="dialogVisible = false">取消</el-button><el-button type="primary" :loading="saveLoading" @click="handleSave">{{ editingId ? '保存' : '创建' }}</el-button></template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, onMounted, onBeforeUnmount } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import type { FormInstance, FormRules } from 'element-plus'
import { listWebDAVSources, createWebDAVSource, updateWebDAVSource, deleteWebDAVSource, mountWebDAVSource, unmountWebDAVSource, testWebDAVConnection } from '@/api/webdavSources'
import type { WebDAVSource, WebDAVSourceCreate, WebDAVSourceUpdate } from '@/types'

const loading = ref(false)
const sources = ref<WebDAVSource[]>([])
const opLoadingId = ref<string | null>(null)
const dialogVisible = ref(false)
const editingId = ref<string | null>(null)
const saveLoading = ref(false)
const testLoadingId = ref<string | null>(null)
const formRef = ref<FormInstance>()
const emptyForm = (): WebDAVSourceCreate => ({ name: '', display_name: '', url: '', username: '', password: '', read_only: true, is_enabled: true })
const form = reactive<WebDAVSourceCreate>(emptyForm())
const rules: FormRules = { name: [{ required: true, message: '请输入别名', trigger: 'blur' }, { pattern: /^[a-zA-Z0-9_-]+$/, message: '只能包含字母、数字、下划线、连字符', trigger: 'blur' }], url: [{ required: true, message: '请输入 URL', trigger: 'blur' }, { pattern: /^https?:\/\//, message: '必须以 http:// 或 https:// 开头', trigger: 'blur' }] }

const load = async () => {
  loading.value = true
  try { const res = await listWebDAVSources(); sources.value = res.items }
  catch {} finally { loading.value = false }
}

const resetForm = () => { Object.assign(form, emptyForm()); editingId.value = null }
const openCreate = () => { resetForm(); dialogVisible.value = true }
const openEdit = (src: WebDAVSource) => { resetForm(); editingId.value = src.id; form.name = src.name; form.display_name = src.display_name || ''; form.url = src.url; form.username = src.username || ''; form.password = ''; form.read_only = src.read_only; form.is_enabled = src.is_enabled; dialogVisible.value = true }

const handleSave = async () => {
  if (!formRef.value) return; const ok = await formRef.value.validate().catch(() => false); if (!ok) return
  saveLoading.value = true
  try {
    if (editingId.value) {
      const payload: WebDAVSourceUpdate = { display_name: form.display_name || null, url: form.url, username: form.username || null, read_only: form.read_only, is_enabled: form.is_enabled }
      if (form.password) payload.password = form.password
      await updateWebDAVSource(editingId.value, payload); ElMessage.success('已保存')
    } else { await createWebDAVSource({ ...form, display_name: form.display_name || null, username: form.username || null, password: form.password || null }); ElMessage.success('已创建') }
    dialogVisible.value = false; load()
  } catch (e: any) { ElMessage.error(e?.response?.data?.detail || '操作失败') }
  finally { saveLoading.value = false }
}

const handleTest = async (src: WebDAVSource) => {
  testLoadingId.value = src.id
  try {
    const res = await testWebDAVConnection({ source_id: src.id, url: src.url, username: src.username, password: null })
    if (res.success) { const preview = res.entries.slice(0, 5).join('、'); ElMessage.success(res.entries.length > 0 ? `连接成功，顶层目录：${preview}${res.entries.length > 5 ? '...' : ''}` : `连接成功：${res.message}`) }
    else ElMessage.error(`连接失败：${res.message}`)
  } catch { ElMessage.error('测试连接失败') }
  finally { testLoadingId.value = null }
}

const handleMount = async (src: WebDAVSource) => { opLoadingId.value = src.id; try { await mountWebDAVSource(src.id); ElMessage.success(`已挂载 ${src.name}`); load() } catch { ElMessage.error('挂载失败') } finally { opLoadingId.value = null } }
const handleUnmount = async (src: WebDAVSource) => { opLoadingId.value = src.id; try { await unmountWebDAVSource(src.id); ElMessage.success(`已卸载 ${src.name}`); load() } catch { ElMessage.error('卸载失败') } finally { opLoadingId.value = null } }

const handleDelete = async (src: WebDAVSource) => {
  try { await ElMessageBox.confirm(`确定删除源「${src.display_name || src.name}」？`, '删除确认', { type: 'warning', confirmButtonText: '删除', cancelButtonText: '取消' }); await deleteWebDAVSource(src.id); ElMessage.success('已删除'); load() } catch {}
}

let refreshTimer: number | null = null
onMounted(() => { load(); refreshTimer = window.setInterval(() => { if (!dialogVisible.value) load() }, 10000) })
onBeforeUnmount(() => { if (refreshTimer) window.clearInterval(refreshTimer) })
</script>

<style scoped lang="scss">
@use '@/assets/styles/variables' as *;

.section-header { display: flex; align-items: flex-start; justify-content: space-between; gap: 16px; margin-bottom: 20px;
  .hint { margin: 0; flex: 1; color: $text-secondary; font-size: 13px; line-height: 1.6; code { padding: 1px 6px; border-radius: 4px; background: $primary-soft; color: $primary-color; font-size: 0.9em; } }
}

.source-list { display: flex; flex-direction: column; gap: 12px; }
.source-item { display: flex; align-items: flex-start; justify-content: space-between; gap: 12px; padding: 14px 18px; @include glass(0.68, 16px); border-radius: $border-radius-lg; }
.source-main { flex: 1; min-width: 0; }
.source-title { display: flex; align-items: center; gap: 8px; margin-bottom: 6px; flex-wrap: wrap; .name { font-size: 16px; font-family: $font-display; font-weight: $font-weight-medium; color: $text-primary; letter-spacing: -0.01em; } }
.source-meta { font-size: 12px; color: $text-secondary; display: flex; align-items: center; gap: 6px; flex-wrap: wrap; .dot { opacity: 0.5; } .mono { font-family: $font-mono; word-break: break-all; } .url { color: $text-regular; } }
.error-line { margin-top: 6px; display: flex; align-items: flex-start; gap: 4px; color: $danger-color; font-size: 12px; word-break: break-all; }
.source-actions { display: flex; align-items: center; gap: 4px; flex-shrink: 0; }
.switch-hint { margin-left: 8px; font-size: 12px; color: $text-secondary; }

@media (max-width: 600px) { .source-item { flex-direction: column; } .source-actions { justify-content: flex-end; } }
</style>
