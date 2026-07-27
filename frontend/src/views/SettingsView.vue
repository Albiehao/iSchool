<template>
  <div class="settings-view page-container">
    <div class="page-header"><h1 class="page-title">设置</h1></div>
    <el-tabs v-model="activeTab" class="settings-tabs">
      <el-tab-pane label="课程管理" name="groups"><CourseGroupManager /></el-tab-pane>
      <el-tab-pane label="视频源" name="webdav"><WebDAVSettings /></el-tab-pane>
    </el-tabs>
  </div>
</template>

<script setup lang="ts">
import { ref } from 'vue'
import CourseGroupManager from '@/components/course/CourseGroupManager.vue'
import WebDAVSettings from '@/components/settings/WebDAVSettings.vue'

const activeTab = ref('groups')
</script>

<style scoped lang="scss">
@use '@/assets/styles/variables' as *;
.settings-view { width: 100%; max-width: 1000px; margin: 0 auto; padding: 24px 24px 32px; }
</style>
