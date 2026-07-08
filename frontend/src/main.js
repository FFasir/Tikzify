import { createApp } from 'vue'
import App from './App.vue'
import router from './router'
import pinia from './store'

// 导入全局样式
import './styles/main.css'
import './styles/components.css'
import '../public/iconfont/iconfont.css'

// 创建 Vue 应用
const app = createApp(App)

// 先注册 pinia，再注册 router，避免导航守卫早于 pinia 激活导致白屏
app.use(pinia)
app.use(router)

// 等待路由准备就绪再挂载，避免首屏异步路由解析导致的白屏闪烁
router.isReady()
	.then(() => app.mount('#app'))
	.catch((err) => {
		console.error('[main] router init failed', err)
		app.mount('#app')
	})