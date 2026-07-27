<template>
  <nav class="bottom-nav">
    <router-link
      v-for="item in navItems"
      :key="item.to"
      :to="item.to"
      class="nav-item"
      :class="{ active: isActive(item) }"
    >
      <span class="nav-icon" v-html="item.icon" />
      <span class="nav-label">{{ item.label }}</span>
    </router-link>
  </nav>
</template>

<script setup lang="ts">
import { computed } from 'vue'
import { useRoute } from 'vue-router'
import { useAuthStore } from '@/stores/auth'

const route = useRoute()
const auth = useAuthStore()

const baseNav = [
  { to: '/', label: '首页', icon: '<svg width="20" height="20" viewBox="0 0 20 20" fill="none"><path d="M3 10l7-7 7 7M5 9v6a1 1 0 001 1h2v-4h4v4h2a1 1 0 001-1V9" stroke="currentColor" stroke-width="1.4" stroke-linecap="round" stroke-linejoin="round"/></svg>' },
  { to: '/courses', label: '课程', icon: '<svg width="20" height="20" viewBox="0 0 20 20" fill="none"><path d="M4 4h12a1 1 0 011 1v10a1 1 0 01-1 1H4a1 1 0 01-1-1V5a1 1 0 011-1z" stroke="currentColor" stroke-width="1.4"/><path d="M7 7h6M7 10h6M7 13h4" stroke="currentColor" stroke-width="1.2" stroke-linecap="round"/></svg>' },
  { to: '/select-courses', label: '选课', icon: '<svg width="20" height="20" viewBox="0 0 20 20" fill="none"><circle cx="10" cy="10" r="6" stroke="currentColor" stroke-width="1.4"/><path d="M10 7v6M7 10h6" stroke="currentColor" stroke-width="1.4" stroke-linecap="round"/></svg>' },
  { to: '/timer', label: '专注', icon: '<svg width="20" height="20" viewBox="0 0 20 20" fill="none"><circle cx="10" cy="10" r="6" stroke="currentColor" stroke-width="1.4"/><path d="M10 6v4l2.5 2.5" stroke="currentColor" stroke-width="1.4" stroke-linecap="round"/></svg>' },
  { to: '/profile', label: '我的', icon: '<svg width="20" height="20" viewBox="0 0 20 20" fill="none"><circle cx="10" cy="7" r="3" stroke="currentColor" stroke-width="1.4"/><path d="M4 17c0-3.3 2.7-6 6-6s6 2.7 6 6" stroke="currentColor" stroke-width="1.4" stroke-linecap="round"/></svg>' },
]

const adminNav = [
  { to: '/settings', label: '管理', icon: '<svg width="20" height="20" viewBox="0 0 20 20" fill="none"><circle cx="10" cy="10" r="3" stroke="currentColor" stroke-width="1.4"/><path d="M10 1v2M10 17v2M19 10h-2M3 10H1M16.5 3.5l-1.4 1.4M4.9 15.1l-1.4 1.4M16.5 16.5l-1.4-1.4M4.9 4.9L3.5 3.5" stroke="currentColor" stroke-width="1.3" stroke-linecap="round"/></svg>' },
]

const navItems = computed(() => {
  const items = [...baseNav]
  if (auth.isAdmin) items.push(...adminNav)
  return items
})

function isActive(item: { to: string }): boolean {
  if (item.to === '/') return route.path === '/'
  if (item.to === '/settings') return ['/sources', '/users', '/settings'].includes(route.path) || route.path.startsWith('/admin/logs') || route.path === '/admin/scan-tasks'
  return route.path.startsWith(item.to)
}
</script>

<style scoped lang="scss">
@use '@/assets/styles/variables' as *;

.bottom-nav {
  position: fixed;
  bottom: 12px;
  left: 50%;
  transform: translateX(-50%);
  height: 62px;
  @include glass-strong(0.88, 26px);
  border-radius: 20px;
  display: flex;
  justify-content: space-around;
  align-items: center;
  z-index: 100;
  max-width: 520px;
  width: calc(100% - 20px);
  box-shadow:
    0 0 0 1px rgba(255, 255, 255, 0.7),
    0 18px 40px rgba(20, 20, 19, 0.12);
  padding: 6px 4px calc(6px + env(safe-area-inset-bottom, 0));
}

.nav-item {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 2px;
  color: $text-placeholder;
  text-decoration: none;
  font-size: 10.5px;
  flex: 1;
  height: 100%;
  transition:
    color $duration-base $ease-spring,
    transform $duration-base $ease-spring,
    background-color $duration-base $ease-spring;
  border-radius: $border-radius-lg;
  letter-spacing: 0.02em;
  position: relative;

  &:hover,
  &.active {
    color: $primary-color;
    background: linear-gradient(180deg, rgba(201, 100, 66, 0.1), rgba(201, 100, 66, 0.04));
  }
  &.active {
    transform: translateY(-1px);
    box-shadow: 0 0 0 1px rgba(201, 100, 66, 0.08) inset;
  }
  &.active .nav-icon { transform: scale(1.08); }

  .nav-icon {
    width: 22px;
    height: 22px;
    display: grid;
    place-items: center;
    transition: transform $duration-base $ease-spring;
    :deep(svg) { display: block; }
  }
}

@media (min-width: $breakpoint-md) { .bottom-nav { display: none; } }
</style>
