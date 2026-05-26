import { createRouter, createWebHistory } from 'vue-router'
import { useAuthStore } from '@/stores/auth'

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
      redirect: '/dashboard',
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
      ],
    },
  ],
})

router.beforeEach(async (to, _from, next) => {
  const auth = useAuthStore()

  if (!auth.user && localStorage.getItem('token')) {
    await auth.fetchUser()
  }

  if (!to.meta.public && !auth.isAuthenticated) {
    return next('/login')
  }

  const requiredRoles = to.meta.requiresRole as string[] | undefined
  if (requiredRoles && !requiredRoles.includes(auth.user?.role || '')) {
    return next('/dashboard')
  }

  next()
})

export default router
