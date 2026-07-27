<template>
  <div id="app-container">
    <div class="app-backdrop app-backdrop--left" />
    <div class="app-backdrop app-backdrop--right" />
    <AppHeader v-if="!$route.meta.hideHeader" />
    <main ref="mainContentRef" class="main-content" :class="{ 'main-content--immersive': $route.meta.hideHeader }">
      <div class="main-content__inner">
        <router-view />
      </div>
    </main>
    <BottomNav v-if="!$route.meta.hideHeader" />
  </div>
</template>

<script setup lang="ts">
import { nextTick, onMounted, ref, watch } from 'vue'
import { useRoute } from 'vue-router'
import AppHeader from '@/components/common/AppHeader.vue'
import BottomNav from '@/components/common/BottomNav.vue'
import { useAuthStore } from '@/stores/auth'

const auth = useAuthStore()
const route = useRoute()
const mainContentRef = ref<HTMLElement | null>(null)

onMounted(() => {
  if (auth.token) auth.fetchMe()
})

watch(
  () => route.fullPath,
  async () => {
    await nextTick()
    mainContentRef.value?.scrollTo({ top: 0, behavior: 'auto' })
  },
  { immediate: true }
)
</script>

<style scoped lang="scss">
@use '@/assets/styles/variables' as *;

#app-container {
  height: 100vh;
  display: flex;
  flex-direction: column;
  position: relative;
  background:
    radial-gradient(880px 380px at 12% -8%, rgba(201, 100, 66, 0.07), transparent 58%),
    linear-gradient(180deg, #f8f7f2 0%, #f4f1e9 100%);
  overflow: hidden;

  &::before {
    content: '';
    position: absolute;
    inset: 0;
    background: linear-gradient(180deg, rgba(255,255,255,.2), transparent 30%);
    opacity: .7;
    pointer-events: none;
    z-index: 0;
  }

  &::after {
    content: '';
    position: absolute;
    inset: auto 0 0 0;
    height: 100px;
    background: linear-gradient(180deg, transparent, rgba(244, 241, 233, 0.56));
    pointer-events: none;
    z-index: 0;
  }

  .app-header,
  .main-content,
  .bottom-nav {
    z-index: 1;
  }
}

.app-backdrop {
  position: absolute;
  border-radius: 50%;
  pointer-events: none;
  filter: blur(8px);
  z-index: 0;
}

.app-backdrop--left {
  top: -120px;
  left: -120px;
  width: 260px;
  height: 260px;
  background: rgba(201, 100, 66, 0.08);
}

.app-backdrop--right {
  top: 80px;
  right: -120px;
  width: 300px;
  height: 300px;
  background: rgba(201, 100, 66, 0.05);
}

.main-content {
  flex: 1;
  min-height: 0;
  width: 100%;
  box-sizing: border-box;
  overflow-y: auto;
  overflow-x: hidden;
  padding: 14px 0 calc(104px + env(safe-area-inset-bottom, 0));

  @include respond-to($breakpoint-md) {
    padding-top: 18px;
    padding-bottom: 32px;
  }
}

.main-content__inner {
  width: 100%;
  min-height: 100%;
  box-sizing: border-box;
}

.main-content--immersive {
  padding: 0;
  overflow: hidden;

  .main-content__inner { height: 100%; min-height: 0; }
}
</style>
