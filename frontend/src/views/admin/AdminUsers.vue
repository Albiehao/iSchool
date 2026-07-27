<template>
  <div class="admin-users page-container">
    <div class="page-header"><h1 class="page-title">用户管理</h1></div>
    <div class="toolbar"><el-button type="primary" @click="showDialog = true">新建用户</el-button></div>
    <div class="table-container">
      <el-table :data="users" v-loading="loading" stripe style="width: 100%">
        <el-table-column label="头像" width="60">
          <template #default="{ row }">
            <img v-if="row.avatar_url" :src="row.avatar_url" class="user-avatar-td" />
            <div v-else class="user-avatar-placeholder">
              <svg width="16" height="16" viewBox="0 0 16 16" fill="none"><circle cx="8" cy="6" r="3" stroke="currentColor" stroke-width="1.2"/><path d="M2 14c0-3.3 2.7-6 6-6s6 2.7 6 6" stroke="currentColor" stroke-width="1.2" stroke-linecap="round"/></svg>
            </div>
          </template>
        </el-table-column>
        <el-table-column prop="username" label="用户名" width="140" />
        <el-table-column prop="display_name" label="显示名称" width="140" />
        <el-table-column label="角色" width="100"><template #default="{ row }"><el-tag :type="row.role === 'admin' ? 'danger' : 'info'" size="small">{{ row.role === 'admin' ? '管理员' : '用户' }}</el-tag></template></el-table-column>
        <el-table-column label="状态" width="80"><template #default="{ row }"><el-tag :type="row.is_active ? 'success' : 'danger'" size="small">{{ row.is_active ? '启用' : '禁用' }}</el-tag></template></el-table-column>
        <el-table-column label="操作" min-width="200">
          <template #default="{ row }">
            <el-button size="small" @click="handleEdit(row)">编辑</el-button>
            <el-button size="small" :type="row.is_active ? 'warning' : 'success'" @click="handleToggleActive(row)">{{ row.is_active ? '禁用' : '启用' }}</el-button>
            <el-popconfirm title="确定删除此用户？" @confirm="handleDelete(row.id)"><template #reference><el-button size="small" type="danger" :disabled="row.role === 'admin'">删除</el-button></template></el-popconfirm>
          </template>
        </el-table-column>
      </el-table>
    </div>
    <el-dialog v-model="showDialog" :title="editingUserId ? '编辑用户' : '新建用户'" width="420">
      <el-form :model="form" label-width="80px" size="small">
        <el-form-item v-if="!editingUserId" label="用户名"><el-input v-model="form.username" /></el-form-item>
        <el-form-item label="显示名称"><el-input v-model="form.display_name" /></el-form-item>
        <el-form-item v-if="!editingUserId" label="密码"><el-input v-model="form.password" type="password" show-password /></el-form-item>
        <el-form-item v-else label="新密码"><el-input v-model="form.password" type="password" show-password placeholder="留空不修改" /></el-form-item>
        <el-form-item label="角色"><el-select v-model="form.role"><el-option label="用户" value="user" /><el-option label="管理员" value="admin" /></el-select></el-form-item>
        <el-form-item v-if="editingUserId" label="启用"><el-switch v-model="form.is_active" /></el-form-item>
      </el-form>
      <template #footer><el-button @click="showDialog = false">取消</el-button><el-button type="primary" :loading="saving" @click="handleSave">保存</el-button></template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted, watch } from 'vue'
import { ElMessage } from 'element-plus'
import api from '@/api/index'
import type { UserResponse, UserCreate, UserUpdate } from '@/types'

const users = ref<UserResponse[]>([])
const loading = ref(false)
const showDialog = ref(false)
const saving = ref(false)
const editingUserId = ref<string | null>(null)
const form = ref<UserCreate & { is_active?: boolean }>({ username: '', password: '', display_name: '', role: 'user', is_active: true })

watch(showDialog, (v) => { if (!v) { editingUserId.value = null; form.value = { username: '', password: '', display_name: '', role: 'user', is_active: true } } })

async function loadUsers() {
  loading.value = true
  try { const res: any = await api.get('/users'); users.value = (res?.data || res || []) as UserResponse[] }
  finally { loading.value = false }
}

function handleEdit(row: UserResponse) { editingUserId.value = row.id; form.value = { username: row.username, password: '', display_name: row.display_name || '', role: row.role, is_active: row.is_active }; showDialog.value = true }

async function handleToggleActive(row: UserResponse) {
  try { await api.put(`/users/${row.id}`, { is_active: !row.is_active }); ElMessage.success('状态已更新'); loadUsers() }
  catch (e: any) { ElMessage.error(e?.response?.data?.detail || '操作失败') }
}

async function handleSave() {
  saving.value = true
  try {
    if (editingUserId.value) {
      const payload: UserUpdate = { display_name: form.value.display_name || null, role: form.value.role, is_active: form.value.is_active ?? true }
      if (form.value.password) payload.password = form.value.password
      await api.put(`/users/${editingUserId.value}`, payload); ElMessage.success('用户已更新')
    } else {
      await api.post('/users', { username: form.value.username, password: form.value.password, display_name: form.value.display_name || null, role: form.value.role }); ElMessage.success('用户已创建')
    }
    showDialog.value = false; loadUsers()
  } catch (e: any) { ElMessage.error(e?.response?.data?.detail || '操作失败') }
  finally { saving.value = false }
}

async function handleDelete(id: string) {
  try { await api.delete(`/users/${id}`); ElMessage.success('已删除'); loadUsers() }
  catch (e: any) { ElMessage.error(e?.response?.data?.detail || '删除失败') }
}

onMounted(loadUsers)
</script>

<style scoped lang="scss">
@use '@/assets/styles/variables' as *;

.user-avatar-td { width: 32px; height: 32px; border-radius: 50%; object-fit: cover; display: block; }
.user-avatar-placeholder { width: 32px; height: 32px; border-radius: 50%; background: $bg-muted; display: flex; align-items: center; justify-content: center; color: $text-placeholder; }
</style>
