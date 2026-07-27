<template>
  <header class="app-header">
    <div class="header-content">
      <div class="header-left">
        <router-link to="/" class="logo-link">
          <img src="/logo.png" alt="学舟" class="logo-img" />
        </router-link>
        <nav class="pc-nav">
          <router-link
            v-for="item in navItems"
            :key="item.to"
            :to="item.to"
            class="nav-item"
            :class="{ active: isActive(item) }"
          >
            <span class="nav-dot" v-if="isActive(item)" />
            <span>{{ item.label }}</span>
          </router-link>
          <template v-if="auth.isAdmin">
            <span class="nav-divider" />
            <el-dropdown trigger="click" popper-class="admin-nav-popper" @command="handleAdminCommand">
              <button class="admin-menu-trigger" :class="{ active: isAdminActive() }">
                <span class="nav-dot" v-if="isAdminActive()" />
                管理
                <svg width="11" height="11" viewBox="0 0 11 11" fill="none"><path d="m3 4 2.5 2.5L8 4" stroke="currentColor" stroke-linecap="round" stroke-linejoin="round"/></svg>
              </button>
              <template #dropdown>
                <el-dropdown-menu>
                  <el-dropdown-item v-for="item in adminNavItems" :key="item.to" :command="item.to">
                    <span class="admin-menu-label"><i>{{ item.group }}</i>{{ item.label }}</span>
                  </el-dropdown-item>
                </el-dropdown-menu>
              </template>
            </el-dropdown>
          </template>
        </nav>
      </div>
      <div class="header-right" v-if="auth.isLoggedIn">
        <router-link to="/docs" class="docs-link" :class="{ active: route.path.startsWith('/docs') }" title="文档中心">
          <svg width="14" height="14" viewBox="0 0 14 14" fill="none"><path d="M2.5 2.5A1.5 1.5 0 0 1 4 1h7.5v10H4A1.5 1.5 0 0 0 2.5 12.5v-10Z" stroke="currentColor"/><path d="M2.5 12.5A1.5 1.5 0 0 1 4 11h7.5v2H4a1.5 1.5 0 0 1-1.5-1.5Z" stroke="currentColor"/><path d="M5 4h4M5 6.5h3" stroke="currentColor" stroke-linecap="round"/></svg>
          <span>文档</span>
        </router-link>
        <router-link to="/profile" class="user-badge">
          <img v-if="auth.avatarUrl" :src="auth.avatarUrl" class="user-avatar" />
          <svg v-else width="12" height="12" viewBox="0 0 12 12" fill="none" style="margin-right: 4px;">
            <circle cx="6" cy="4" r="2" stroke="currentColor" stroke-width="1.1"/>
            <path d="M2 11c0-2.2 1.8-4 4-4s4 1.8 4 4" stroke="currentColor" stroke-width="1.1" stroke-linecap="round"/>
          </svg>
          {{ auth.displayName }}
        </router-link>
        <button class="logout-btn" @click="handleLogout">退出</button>
      </div>
    </div>
  </header>
</template>

<script setup lang="ts">
import { useRouter, useRoute } from 'vue-router'
import { useAuthStore } from '@/stores/auth'

const router = useRouter()
const route = useRoute()
const auth = useAuthStore()

const navItems = [
  { to: '/', label: '首页' },
  { to: '/courses', label: '课程' },
  { to: '/my', label: '学习中心' },
  { to: '/tasks', label: '每日计划' },
  { to: '/timer', label: '专注' },
]

const adminNavItems = [
  { to: '/admin/course-groups', label: '课程组', group: '课程' },
  { to: '/admin/courses', label: '课程管理', group: '课程' },
  { to: '/admin-subjects', label: '科目管理', group: '内容' },
  { to: '/admin-categories', label: '课程分类', group: '内容' },
  { to: '/admin-course-group-categories', label: '分组分类', group: '内容' },
  { to: '/sources', label: '课程源与存储', group: '系统' },
  { to: '/users', label: '用户管理', group: '系统' },
  { to: '/settings', label: '系统设置', group: '系统' },
  { to: '/admin/scan-tasks', label: '任务中心', group: '运维' },
  { to: '/admin/logs', label: '系统日志', group: '运维' },
  { to: '/admin/logs/debug', label: '调试日志', group: '运维' },
]

function isActive(item: { to: string }): boolean {
  if (item.to === '/') return route.path === '/'
  return route.path.startsWith(item.to)
}

function isAdminActive(): boolean {
  return adminNavItems.some(item => route.path.startsWith(item.to))
}

function handleAdminCommand(path: string) { router.push(path) }

function handleLogout() { auth.logout(); router.push('/login') }
</script>

<style scoped lang="scss">
@use '@/assets/styles/variables' as *;

.app-header {
  position: sticky;
  top: 0;
  z-index: 100;
  @include glass-strong(0.82, 22px);
  border-bottom: 1px solid rgba(255, 255, 255, 0.55);
  box-shadow:
    0 1px 0 rgba(255, 255, 255, 0.55) inset,
    0 10px 32px rgba(20, 20, 19, 0.05);
}

.header-content {
  max-width: 1400px;
  margin: 0 auto;
  padding: 0 20px;
  height: 60px;
  display: flex;
  align-items: center;
  justify-content: space-between;
}

.header-left { display: flex; align-items: center; gap: 28px; flex: 1; min-width: 0; }
.header-right { display: flex; align-items: center; gap: 10px; flex-shrink: 0; }

.user-badge {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  padding: 6px 10px;
  border-radius: $border-radius-pill;
  border: 1px solid rgba(255, 255, 255, 0.45);
  background: rgba(255, 255, 255, 0.5);
  font-size: 13px;
  color: $text-secondary;
  text-decoration: none; gap: 6px;
  box-shadow: $shadow-xs;
}

.docs-link {
  display: inline-flex; align-items: center; gap: 5px;
  padding: 7px 10px; border-radius: $border-radius-pill;
  color: $text-secondary; text-decoration: none; font-size: 12px;
  background: rgba(255,255,255,.42); border: 1px solid rgba(255,255,255,.52);
  &.active, &:hover { color: $primary-color; background: rgba(201,100,66,.08); }
}

@media (max-width: 520px) { .docs-link span { display: none; } .docs-link { padding: 8px; } }

.user-avatar {
  width: 24px;
  height: 24px;
  border-radius: 50%;
  object-fit: cover;
  box-shadow: 0 0 0 1px rgba(201, 100, 66, 0.12);
}

.logo-link {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 5px 10px 5px 8px;
  border-radius: $border-radius-pill;
  background: rgba(255, 255, 255, 0.38);
  border: 1px solid rgba(255, 255, 255, 0.5);
  text-decoration: none; color: inherit; flex-shrink: 0;
  box-shadow: $shadow-xs;
}

.logo-img {
  height: 30px;
  width: auto;
  display: block;
}

.pc-nav {
  display: none; align-items: center; gap: 1px;
  flex: 1; min-width: 0; overflow-x: auto; scrollbar-width: none;
  &::-webkit-scrollbar { display: none; }
}
@include respond-to($breakpoint-md) { .pc-nav { display: flex; } }

.nav-item {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  padding: 8px 12px;
  border-radius: $border-radius-pill;
  font-size: 13px;
  font-weight: $font-weight-medium;
  color: $text-secondary; text-decoration: none;
  transition: all $duration-base $ease-spring;
  white-space: nowrap; position: relative;
  border: 1px solid transparent;
  &:hover {
    color: $text-primary;
    background: rgba(255, 255, 255, 0.56);
    border-color: rgba(255, 255, 255, 0.6);
  }
  &.active {
    color: $primary-color;
    background: linear-gradient(135deg, rgba(201, 100, 66, 0.12), rgba(201, 100, 66, 0.06));
    border-color: rgba(201, 100, 66, 0.14);
    box-shadow: 0 0 0 1px rgba(201, 100, 66, 0.08);
  }
  &.nav-admin { color: $text-placeholder; &:hover { color: $text-regular; } }
}

.nav-dot {
  width: 4px; height: 4px; border-radius: 50%;
  background: $primary-color; flex-shrink: 0;
}

.nav-divider { width: 1px; height: 18px; background: $border-color; margin: 0 2px; }

.admin-menu-trigger {
  display: inline-flex; align-items: center; gap: 6px;
  padding: 8px 12px; border: 1px solid transparent; border-radius: $border-radius-pill;
  color: $text-secondary; background: transparent; font: 500 13px $font-family;
  white-space: nowrap; cursor: pointer; transition: all $duration-base $ease-spring;
  &:hover { color: $text-primary; background: rgba(255,255,255,.56); border-color: rgba(255,255,255,.6); }
  &.active { color: $primary-color; background: rgba(201,100,66,.08); border-color: rgba(201,100,66,.14); }
}

.admin-menu-label { min-width: 150px; display: flex; align-items: center; gap: 12px; }
.admin-menu-label i { width: 28px; color: $text-placeholder; font: normal 10px $font-family; }

.logout-btn {
  background: rgba(255, 255, 255, 0.44);
  border: 1px solid rgba(255, 255, 255, 0.5);
  border-radius: $border-radius-pill;
  padding: 6px 12px;
  font-size: 12px;
  color: $text-secondary;
  cursor: pointer; transition: all $duration-fast $ease-spring;
  font-family: inherit;
  box-shadow: $shadow-xs;
  &:hover {
    color: $danger-color;
    border-color: rgba(181, 51, 51, 0.2);
    background: rgba(181, 51, 51, 0.06);
  }
}
</style>
