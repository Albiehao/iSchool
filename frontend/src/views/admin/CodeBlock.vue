<template>
  <div class="code-block-wrapper">
    <div class="code-header">
      <span class="code-lang">{{ lang }}</span>
      <button class="code-copy" :class="{ copied }" @click="handleCopy">
        <svg v-if="!copied" width="14" height="14" viewBox="0 0 14 14" fill="none"><rect x="3.5" y="3.5" width="9" height="9" rx="1.5" stroke="currentColor" stroke-width="1.2"/><path d="M10.5 3.5v-1a1 1 0 00-1-1h-7a1 1 0 00-1 1v7a1 1 0 001 1h1" stroke="currentColor" stroke-width="1.2"/></svg>
        <svg v-else width="14" height="14" viewBox="0 0 14 14" fill="none"><path d="M11 4L5.5 9.5 3 7" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"/></svg>
        {{ copied ? '已复制' : '复制' }}
      </button>
    </div>
    <pre class="code-pre"><code class="code-content">{{ code }}</code></pre>
  </div>
</template>

<script setup lang="ts">
import { ref } from 'vue'

const props = withDefaults(defineProps<{
  code: string
  lang?: string
}>(), {
  lang: 'python',
})

const copied = ref(false)

async function handleCopy() {
  try {
    await navigator.clipboard.writeText(props.code)
    copied.value = true
    setTimeout(() => { copied.value = false }, 2000)
  } catch {}
}
</script>

<style scoped lang="scss">
@use '@/assets/styles/variables' as *;

.code-block-wrapper {
  @include glass(0.6, 12px);
  border-radius: $border-radius-base;
  overflow: hidden;
  border: 1px solid $border-glass;
  margin: 10px 0;
}

.code-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 6px 14px;
  background: rgba(0, 0, 0, 0.02);
  border-bottom: 1px solid $border-glass;
}

.code-lang {
  font-size: 11px;
  font-weight: $font-weight-bold;
  color: $text-placeholder;
  text-transform: uppercase;
  letter-spacing: 0.04em;
}

.code-copy {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  background: none;
  border: none;
  font-size: 11px;
  color: $text-secondary;
  cursor: pointer;
  font-family: inherit;
  padding: 2px 6px;
  border-radius: 4px;
  transition: all $duration-fast $ease-spring;

  &:hover {
    color: $primary-color;
    background: $primary-soft;
  }
}

.code-pre {
  margin: 0;
  padding: 14px 16px;
  overflow-x: auto;
  background: transparent;
}

.code-content {
  font-family: $font-mono;
  font-size: 13px;
  line-height: 1.65;
  color: $text-primary;
  white-space: pre;
  tab-size: 4;
}
</style>
