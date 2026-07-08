import { createPinia } from 'pinia'
import { defineStore } from 'pinia'

// 导出 Pinia 实例
const pinia = createPinia()

// 定义 auth store
export const useAuthStore = defineStore('auth', {
  state: () => ({
    isLoggedIn: localStorage.getItem('isLoggedIn') === 'true',
    currentUser: JSON.parse(localStorage.getItem('currentUser') || 'null')
  }),
  actions: {
    login(username, userData = null) {
      this.isLoggedIn = true
      this.currentUser = userData || { username }
      localStorage.setItem('isLoggedIn', 'true')
      localStorage.setItem('currentUser', JSON.stringify(this.currentUser))
    },
    logout() {
      this.isLoggedIn = false
      this.currentUser = null
      localStorage.removeItem('isLoggedIn')
      localStorage.removeItem('currentUser')
      localStorage.removeItem('access_token')
    }
  },
  getters: {
    username: (state) => state.currentUser?.username || ''
  }
})

// 允许工具层（如 api.js/auth.js）在无法直接调用 store 的情况下，通过事件同步登出。
if (typeof window !== 'undefined') {
  window.addEventListener('auth:logout', () => {
    try {
      const store = useAuthStore()
      store.logout()
    } catch (_) {
      // pinia 尚未激活时忽略
    }
  })
}

// 定义导航动画 store - 用于跟踪页面跳转和动画
export const useNavigationStore = defineStore('navigation', {
  state: () => ({
    previousPageName: null, // 前一个页面名称
    currentPageName: null,  // 当前页面名称
    animationType: 'default' // 动画类型
  }),
  actions: {
    // 记录页面导航
    recordNavigation(fromPage, toPage) {
      this.previousPageName = fromPage
      this.currentPageName = toPage
      this.determineAnimationType()
    },
    // 根据页面来源决定动画类型
    determineAnimationType() {
      const transitionMap = {
        'Home->Sketches': 'homenav',
        'Home->Examples': 'homenav',
        'Sketches->Home': 'sketchesnav',
        'Sketches->Examples': 'sketchesnav',
        'Examples->Home': 'examplesnav',
        'Examples->Sketches': 'examplesnav',
      }
      
      const key = `${this.previousPageName}->${this.currentPageName}`
      this.animationType = transitionMap[key] || 'fade'
    }
  }
})

// 导出默认 Pinia 实例
export default pinia