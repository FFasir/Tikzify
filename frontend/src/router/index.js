import { createRouter, createWebHistory } from 'vue-router'
import { useNavigationStore } from '@/store'
import { useAuthStore } from '@/store'
import { userAPI } from '@/utils/api'

const routes = [
  {
    path: '/',
    name: 'Home',
    component: () => import('@/views/HomePage.vue')
  },
  {
    path: '/sketches',
    name: 'Sketches',
    component: () => import('@/views/SketchesPage.vue')
  },
  {
    path: '/examples',
    name: 'Examples',
    component: () => import('@/views/ExamplesPage.vue')
  },
  {
    path: '/settings',
    name: 'Settings',
    component: () => import('@/views/SettingsPage.vue')
  },
  {
    path: '/painting',
    name: 'Painting',
    component: () => import('@/views/PaintingPage.vue')
  },
  {
    path: '/login',
    name: 'Login',
    component: () => import('@/views/LoginPage.vue'),
    meta: {
      hideNavbarWithAnimation: true
    }
  }
  ,
  {
    path: '/forgot-password',
    name: 'ForgotPassword',
    component: () => import('@/views/ForgotPassword.vue')
  },
  {
    path: '/change-password',
    name: 'ChangePassword',
    redirect: '/settings'
  },
  {
    path: '/api-keys',
    name: 'ApiKeys',
    redirect: '/settings'
  },
  {
    path: '/admin',
    name: 'Admin',
    component: () => import('@/views/AdminPage.vue'),
    meta: {
      requiresAdmin: true
    }
  }
]

const router = createRouter({
  history: createWebHistory(),
  routes,
  scrollBehavior() {
    return { left: 0, top: 0 }
  }
})

// 路由导航守卫 - 在每次导航前记录页面转换信息和验证权限
router.beforeEach(async (to, from, next) => {
  // 在极少数情况下，如果 pinia 尚未激活，直接跳过导航动画以避免白屏
  try {
    const navigationStore = useNavigationStore()
    if (from.name) {
      navigationStore.recordNavigation(from.name, to.name)
    } else {
      navigationStore.currentPageName = to.name
    }
  } catch (e) {
    console.warn('[router] navigation store not ready, skipping animation binding', e)
  }

  // 管理员权限验证
  if (to.meta.requiresAdmin) {
    const token = localStorage.getItem('access_token')
    if (!token) {
      try {
        const authStore = useAuthStore()
        authStore.logout()
      } catch (_) {}
      next('/login')
      return
    }

    try {
      const user = await userAPI.getCurrentUser()
      // 同步到 Pinia，确保 NavBar/页面展示与真实身份一致
      try {
        const authStore = useAuthStore()
        if (!authStore.isLoggedIn || !authStore.currentUser || authStore.currentUser.username !== user.username) {
          authStore.login(user.username, user)
        }
      } catch (_) {}
      if (user.role !== 'admin') {
        alert('您没有管理员权限')
        next('/')
        return
      }
    } catch (error) {
      console.error('验证管理员权限失败:', error)
      try {
        const authStore = useAuthStore()
        authStore.logout()
      } catch (_) {}
      next('/login')
      return
    }
  }

  next()
})

// 全局错误处理，避免未捕获的路由错误阻断渲染
router.onError((err) => {
  console.error('[router] navigation error', err)
})

export default router