<template>
  <header class="app-header">
    <div class="header-content">
      <div class="header-left">
        <router-link to="/" class="logo-link">
          <span class="logo-badge">
            <el-icon :size="18"><Monitor /></el-icon>
          </span>
          <h1 class="logo-title">
            在线课堂
            <span class="logo-tag">iSchool</span>
          </h1>
        </router-link>

        <!-- PC 导航栏 -->
        <nav class="pc-nav">
          <router-link to="/" class="nav-item" :class="{ active: route.path === '/' }">
            <el-icon :size="16"><HomeFilled /></el-icon>
            <span>首页</span>
          </router-link>
          <router-link to="/courses" class="nav-item" :class="{ active: route.path === '/courses' }">
            <el-icon :size="16"><Reading /></el-icon>
            <span>课程</span>
          </router-link>
          <router-link to="/my" class="nav-item" :class="{ active: route.path === '/my' }">
            <el-icon :size="16"><Notebook /></el-icon>
            <span>学习中心</span>
          </router-link>
          <router-link to="/profile" class="nav-item" :class="{ active: route.path === '/profile' }">
            <el-icon :size="16"><UserFilled /></el-icon>
            <span>个人中心</span>
          </router-link>
          <template v-if="auth.isAdmin">
            <div class="nav-divider" />
            <router-link to="/admin/course-groups" class="nav-item" :class="{ active: route.path === '/admin/course-groups' }">
              <el-icon :size="16"><List /></el-icon>
              <span>课程组</span>
            </router-link>
            <router-link to="/admin/courses" class="nav-item" :class="{ active: route.path === '/admin/courses' }">
              <el-icon :size="16"><Reading /></el-icon>
              <span>课程</span>
            </router-link>
            <router-link to="/sources" class="nav-item" :class="{ active: route.path === '/sources' }">
              <el-icon :size="16"><FolderOpened /></el-icon>
              <span>课程源</span>
            </router-link>
            <router-link to="/users" class="nav-item" :class="{ active: route.path === '/users' }">
              <el-icon :size="16"><UserFilled /></el-icon>
              <span>用户管理</span>
            </router-link>
            <router-link to="/admin-subjects" class="nav-item" :class="{ active: route.path === '/admin-subjects' }">
              <el-icon :size="16"><Collection /></el-icon>
              <span>科目管理</span>
            </router-link>
            <router-link to="/admin-course-group-categories" class="nav-item" :class="{ active: route.path === '/admin-course-group-categories' }">
              <el-icon :size="16"><Collection /></el-icon>
              <span>分组分类</span>
            </router-link>
            <router-link to="/admin-categories" class="nav-item" :class="{ active: route.path === '/admin-categories' }">
              <el-icon :size="16"><Collection /></el-icon>
              <span>分类管理</span>
            </router-link>
            <router-link to="/settings" class="nav-item" :class="{ active: route.path === '/settings' }">
              <el-icon :size="16"><Tools /></el-icon>
              <span>系统设置</span>
            </router-link>
            <router-link to="/admin/logs" class="nav-item" :class="{ active: route.path === '/admin/logs' }">
              <el-icon :size="16"><List /></el-icon>
              <span>系统日志</span>
            </router-link>
            <router-link to="/admin/logs/debug" class="nav-item" :class="{ active: route.path === '/admin/logs/debug' }">
              <el-icon :size="16"><Monitor /></el-icon>
              <span>调试日志</span>
            </router-link>
            <router-link to="/admin/scan-tasks" class="nav-item" :class="{ active: route.path === '/admin/scan-tasks' }">
              <el-icon :size="16"><DataAnalysis /></el-icon>
              <span>任务中心</span>
            </router-link>
          </template>
        </nav>
      </div>

      <div class="header-right" v-if="auth.isLoggedIn">
        <router-link to="/profile" class="user-badge">
          <img v-if="auth.avatarUrl" :src="auth.avatarUrl" class="user-avatar" />
          <el-icon v-else :size="14"><UserFilled /></el-icon>
          {{ auth.displayName || auth.user?.username }}
        </router-link>
        <el-button text size="small" @click="handleLogout">退出</el-button>
      </div>
    </div>
  </header>
</template>

<script setup lang="ts">
import { useRouter, useRoute } from 'vue-router'
import { Monitor, UserFilled, HomeFilled, Reading, Notebook, FolderOpened, Tools, Collection, List, DataAnalysis } from '@element-plus/icons-vue'
import { useAuthStore } from '@/stores/auth'

const router = useRouter()
const route = useRoute()
const auth = useAuthStore()

function handleLogout() {
  auth.logout()
  router.push('/login')
}
</script>

<style scoped lang="scss">
@use '@/assets/styles/variables' as *;

.app-header {
  position: sticky;
  top: 0;
  z-index: 100;
  @include glass-strong(0.78, 20px);
  border-bottom: 1px solid $border-glass;
  // 消除 glass 底部可能出现的硬边
  &::after {
    content: '';
    position: absolute;
    bottom: -1px;
    left: 0;
    right: 0;
    height: 1px;
    background: $border-glass-strong;
  }
}

.header-content {
  max-width: 1400px;
  margin: 0 auto;
  padding: 0 24px;
  height: 56px;
  display: flex;
  align-items: center;
  justify-content: space-between;
}

.header-left {
  display: flex;
  align-items: center;
  gap: 24px;
  flex: 1;
  min-width: 0;
}

.header-right {
  display: flex;
  align-items: center;
  gap: 8px;
  flex-shrink: 0;
}

.user-badge {
  display: inline-flex; align-items: center;
  gap: 6px;
  font-size: 13px; color: $text-secondary;
  letter-spacing: 0.01em;
  text-decoration: none;
}

.user-avatar { width: 26px; height: 26px; border-radius: 50%; object-fit: cover; }

.logo-link {
  display: flex;
  align-items: center;
  gap: 10px;
  text-decoration: none;
  color: inherit;
  flex-shrink: 0;
  transition: transform $duration-base $ease-spring;

  &:hover {
    transform: translateY(-1px);

    .logo-badge {
      transform: scale(1.03);
      box-shadow: $shadow-primary;
    }

    .logo-tag {
      border-color: $primary-color;
      color: $primary-color;
    }
  }
}

.logo-badge {
  width: 30px;
  height: 30px;
  border-radius: $border-radius-sm;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  color: #fff;
  background: $primary-color;
  box-shadow: $shadow-primary;
  transition: transform $duration-base $ease-spring, box-shadow $duration-base $ease-spring;
}

.logo-title {
  font-size: 16px;
  font-weight: $font-weight-bold;
  margin: 0;
  color: $text-primary;
  letter-spacing: -0.2px;
  display: flex;
  align-items: center;
  gap: 8px;
}

.logo-tag {
  font-size: 10px;
  font-weight: $font-weight-bold;
  padding: 2px 7px;
  border-radius: $border-radius-sm;
  color: $text-secondary;
  @include glass(0.5, 8px);
  letter-spacing: 0.6px;
  text-transform: uppercase;
  transition: color $duration-base $ease-spring, border-color $duration-base $ease-spring;
}

// ── PC 导航栏 ──
.pc-nav {
  display: none;
  align-items: center;
  gap: 2px;
  margin-left: 4px;
}

@include respond-to($breakpoint-md) {
  .pc-nav {
    display: flex;
  }
}

.nav-item {
  display: inline-flex;
  align-items: center;
  gap: 5px;
  padding: 6px 12px;
  border-radius: $border-radius-sm;
  font-size: 13px;
  font-weight: $font-weight-medium;
  color: $text-secondary;
  text-decoration: none;
  transition: all $duration-base $ease-spring;
  white-space: nowrap;
  letter-spacing: 0.01em;

  &:hover {
    background: $primary-soft;
    color: $primary-color;
  }

  &.active {
    background: $primary-soft;
    color: $primary-color;
    position: relative;

    &::after {
      content: '';
      position: absolute;
      bottom: -1px;
      left: 50%;
      transform: translateX(-50%);
      width: 20px;
      height: 2px;
      background: $primary-color;
      border-radius: 1px;
    }
  }
}

.nav-divider {
  width: 1px;
  height: 20px;
  background: $border-color;
  margin: 0 4px;
}
</style>