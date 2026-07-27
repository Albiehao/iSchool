import { createRouter, createWebHistory } from 'vue-router'
import type { RouteRecordRaw } from 'vue-router'

const routes: RouteRecordRaw[] = [
  { path: '/login', name: 'Login', component: () => import('@/views/LoginView.vue'), meta: { title: '登录', noAuth: true } },
  { path: '/register', name: 'Register', component: () => import('@/views/RegisterView.vue'), meta: { title: '注册', noAuth: true } },
  { path: '/', name: 'Home', component: () => import('@/views/HomeView.vue'), meta: { title: '学舟 — 首页' } },
  { path: '/courses', name: 'Courses', component: () => import('@/views/CoursesView.vue'), meta: { title: '全部课程' } },
  { path: '/course-group/:id', name: 'CourseGroupDetail', component: () => import('@/views/CourseGroupDetailView.vue'), meta: { title: '课程组详情' } },
  { path: '/scan', name: 'Scan', component: () => import('@/views/ScanView.vue'), meta: { title: '扫描课程', requiresAdmin: true } },
  { path: '/admin/courses', name: 'AdminCourses', component: () => import('@/views/admin/AdminCourses.vue'), meta: { title: '课程管理', requiresAdmin: true } },
  { path: '/admin/course-groups', name: 'AdminCourseGroups', component: () => import('@/views/CourseGroupManageView.vue'), meta: { title: '课程组管理', requiresAdmin: true } },
  { path: '/my', name: 'MyLearning', component: () => import('@/views/MyLearningView.vue'), meta: { title: '学习中心' } },
  { path: '/select-courses', name: 'CourseSelection', component: () => import('@/views/CourseSelectionView.vue'), meta: { title: '选课' } },
  { path: '/vocab-study', name: 'VocabStudy', component: () => import('@/views/VocabStudyView.vue'), meta: { title: '单词背诵' } },
  { path: '/timer', name: 'StudyTimer', component: () => import('@/views/StudyTimerView.vue'), meta: { title: '专注学习' } },
  { path: '/tasks', name: 'DailyTasks', component: () => import('@/views/TaskView.vue'), meta: { title: '每日任务' } },
  { path: '/profile', name: 'Profile', component: () => import('@/views/ProfileView.vue'), meta: { title: '个人中心' } },
  { path: '/docs', name: 'DocsCenter', component: () => import('@/views/DocsCenterView.vue'), meta: { title: '文档中心' } },
  { path: '/course/:id', name: 'CourseView', component: () => import('@/views/CourseView.vue'), meta: { title: '课程播放', hideHeader: true } },
  { path: '/sources', name: 'AdminSources', component: () => import('@/views/admin/AdminSources.vue'), meta: { title: '存储管理', requiresAdmin: true } },
  { path: '/users', name: 'AdminUsers', component: () => import('@/views/admin/AdminUsers.vue'), meta: { title: '用户管理', requiresAdmin: true } },
  { path: '/settings', name: 'AdminSettings', component: () => import('@/views/admin/AdminSettings.vue'), meta: { title: '系统设置', requiresAdmin: true } },
  { path: '/admin-subjects', name: 'AdminSubjects', component: () => import('@/views/admin/AdminSubjects.vue'), meta: { title: '科目管理', requiresAdmin: true } },
  { path: '/admin-categories', name: 'AdminCategories', component: () => import('@/views/admin/AdminCategories.vue'), meta: { title: '分类管理', requiresAdmin: true } },
  { path: '/admin-course-group-categories', name: 'AdminCourseGroupCategories', component: () => import('@/views/admin/AdminCourseGroupCategories.vue'), meta: { title: '分组分类管理', requiresAdmin: true } },
  { path: '/admin/course/:id/edit', name: 'CourseEdit', component: () => import('@/views/admin/CourseEditView.vue'), meta: { title: '课程管理', requiresAdmin: true } },
  { path: '/docs/plugin', name: 'PluginDevDoc', component: () => import('@/views/admin/PluginDevDoc.vue'), meta: { title: '插件开发文档', requiresAdmin: true } },
  { path: '/plugin-doc', redirect: '/docs/plugin' },
  { path: '/admin/logs', name: 'AdminLogs', component: () => import('@/views/admin/AdminLogs.vue'), meta: { title: '系统日志', requiresAdmin: true } },
  { path: '/admin/logs/debug', name: 'AdminLogsDebug', component: () => import('@/views/admin/AdminLogsDebug.vue'), meta: { title: '调试日志', requiresAdmin: true } },
  { path: '/admin/scan-tasks', name: 'AdminScanTasks', component: () => import('@/views/admin/AdminScanTasks.vue'), meta: { title: '任务中心', requiresAdmin: true } },
  { path: '/schedules', name: 'Schedules', component: () => import('@/views/ScheduleView.vue'), meta: { title: '作息表' } },
  { path: '/textbooks', name: 'Textbooks', component: () => import('@/views/TextbookView.vue'), meta: { title: '书本管理' } },
  { path: '/review-stats', redirect: '/my' },
  { path: '/plans', name: 'Plans', component: () => import('@/views/PlanView.vue'), meta: { title: '长期规划' } },
  { path: '/sprints', name: 'Sprints', component: () => import('@/views/SprintView.vue'), meta: { title: '考前冲刺' } },
  { path: '/:pathMatch(.*)*', redirect: '/' },
]

const router = createRouter({ history: createWebHistory(), routes })

router.beforeEach((to, _from, next) => {
  document.title = (to.meta.title as string) || '学舟 — 在线课堂'
  const token = localStorage.getItem('ischool_access_token')

  if (!token && !to.meta.noAuth) return next('/login')
  if (token && (to.path === '/login' || to.path === '/register')) return next('/')

  if (to.meta.requiresAdmin) {
    try {
      const raw = localStorage.getItem('ischool_user_info')
      if (raw) {
        const user = JSON.parse(raw)
        if (user.role !== 'admin') return next('/')
      } else { return next('/') }
    } catch { return next('/') }
  }

  next()
})

export default router
