<template>
  <div id="app">
    <!-- 导航栏组件 -->
    <NavBar v-if="showNav" class="fixed-nav" />

    <!-- 全局提示/对话框：替换系统 alert/confirm/prompt -->
    <ToastHost />
    <DialogHost />
    
    <!-- 路由视图，使用动态过渡 -->
    <div class="main-content">
      <router-view v-slot="{ Component }">
        <transition :name="animationType" mode="out-in">
          <component :is="Component" :key="$route.path" />
        </transition>
      </router-view>
    </div>
  </div>
</template>

<script>
import NavBar from '@/components/common/NavBar.vue'
import ToastHost from '@/components/common/ToastHost.vue'
import DialogHost from '@/components/common/DialogHost.vue'
import { computed } from 'vue'
import { useRoute } from 'vue-router'
import { useNavigationStore } from '@/store'

export default {
  name: 'App',
  components: {
    NavBar,
    ToastHost,
    DialogHost
  },
  setup() {
    const route = useRoute()
    const navigationStore = useNavigationStore()
    
    // 在登录/注册页面不显示导航栏
    const showNav = computed(() => {
      return !['Login', 'Register','ForgotPassword'].includes(route.name)
    })
    
    // 根据导航状态获取动画类型
    const animationType = computed(() => {
      return navigationStore.animationType
    })
    
    return {
      showNav,
      animationType
    }
  }
}
</script>

<style>
/* 全局样式 */
#app {
  width: 100%;
  height: 100vh;
  display: flex;
  flex-direction: column;
  overflow: hidden;
  background-color: #adadad;
}

.fixed-nav {
  position: sticky;
  top: 0;
  left: 0;
  right: 0;
  z-index: 1000;
  background-color: white;
  box-shadow: 0 2px 4px rgba(0, 0, 0, 0.1);
  height: 60px;
  flex-shrink: 0;
}

.main-content {
  padding: 80px 0 0 0 !important;
  flex: 1;
  height: 100%;
  background: url(./assets/images/background2.png)  center center/ cover;
  overflow: auto;
  display: flex;
  flex-direction: column;
  min-height: 0;
}

</style>