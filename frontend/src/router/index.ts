import { createRouter, createWebHistory } from 'vue-router'
import { useAuthStore } from '@/stores/auth'

/**
 * Vue Router 配置。
 *
 * 路由结构：
 * - /login          登录页（公开访问）
 * - /dashboard/*    测试员/Viewer 前台（看板、任务大厅、测试页面）
 * - /admin/*        管理员后台（模板、任务、提交、人员管理）
 *
 * 导航守卫（beforeEach）：
 * 1. 自动恢复登录状态（localStorage 有 token 时调用 /auth/me）
 * 2. 拦截未登录用户到登录页
 * 3. 按角色拦截无权访问的路由
 * 4. 根路由 / 按角色智能跳转
 */
const router = createRouter({
  history: createWebHistory(),
  routes: [
    {
      path: '/login',
      name: 'Login',
      component: () => import('@/views/LoginView.vue'),
      meta: { public: true },
    },
    {
      path: '/',
      name: 'Root',
      component: () => import('@/views/LoginView.vue'),
      meta: { public: true },
    },
    {
      path: '/dashboard',
      component: () => import('@/views/dashboard/LayoutView.vue'),
      children: [
        {
          path: '',
          name: 'Dashboard',
          component: () => import('@/views/dashboard/DashboardView.vue'),
        },
        {
          path: 'tasks',
          name: 'TesterTasks',
          component: () => import('@/views/dashboard/TasksView.vue'),
        },
        {
          path: 'test/:taskId',
          name: 'Test',
          component: () => import('@/views/dashboard/TestView.vue'),
        },
      ],
    },
    {
      path: '/admin',
      component: () => import('@/views/admin/LayoutView.vue'),
      meta: { requiresRole: ['admin'] },
      children: [
        {
          path: 'templates',
          name: 'AdminTemplates',
          component: () => import('@/views/admin/TemplatesView.vue'),
          meta: { requiresRole: ['admin'] },
        },
        {
          path: 'templates/new',
          name: 'AdminTemplateNew',
          component: () => import('@/views/admin/TemplateEditView.vue'),
          meta: { requiresRole: ['admin'] },
        },
        {
          path: 'templates/:id/edit',
          name: 'AdminTemplateEdit',
          component: () => import('@/views/admin/TemplateEditView.vue'),
          meta: { requiresRole: ['admin'] },
        },
        {
          path: 'tasks',
          name: 'AdminTasks',
          component: () => import('@/views/admin/TasksView.vue'),
          meta: { requiresRole: ['admin'] },
        },
        {
          path: 'tasks/:id/submissions',
          name: 'AdminSubmissions',
          component: () => import('@/views/admin/SubmissionsView.vue'),
          meta: { requiresRole: ['admin'] },
        },
        {
          path: 'submissions',
          name: 'AdminResults',
          component: () => import('@/views/admin/AllSubmissionsView.vue'),
          meta: { requiresRole: ['admin', 'viewer'] },
        },
        {
          path: 'users',
          name: 'AdminUsers',
          component: () => import('@/views/admin/UsersView.vue'),
          meta: { requiresRole: ['admin'] },
        },
        {
          path: 'zones',
          name: 'AdminZones',
          component: () => import('@/views/admin/ZonesView.vue'),
          meta: { requiresRole: ['admin'] },
        },
      ],
    },
  ],
})

/** 全局导航守卫：登录状态恢复 + 权限校验 + 根路由智能跳转。 */
router.beforeEach(async (to, _from, next) => {
  const auth = useAuthStore()

  // 页面刷新后自动恢复登录状态
  if (!auth.user && localStorage.getItem('token')) {
    await auth.fetchUser()
  }

  // 未登录且访问非公开路由，重定向到登录页
  if (!to.meta.public && !auth.isAuthenticated) {
    return next('/login')
  }

  // 根路由 / 按角色智能跳转
  if (to.path === '/') {
    if (!auth.isAuthenticated) {
      return next('/login')
    }
    if (auth.isAdmin) {
      return next('/admin/templates')
    }
    return next('/dashboard')
  }

  // 角色权限校验：无权限则重定向到看板
  const requiredRoles = to.meta.requiresRole as string[] | undefined
  if (requiredRoles && !requiredRoles.includes(auth.user?.role || '')) {
    return next('/dashboard')
  }

  next()
})

export default router
