<template>
  <nav class="navbar">
    <div class="nav-container">
      <!-- 品牌标识 -->
      <div class="nav-brand">
        <span class="brand-text">AI Sketch to <span class="brand-highlight">TikZify</span></span>
      </div>
      
      <!-- 导航链接 -->
      <div class="nav-menu">
        <router-link to="/" class="nav-link">首页</router-link>
        <router-link v-if="!isLoggedIn" to="/login" class="nav-link">登录/注册</router-link>
        <a v-if="isLoggedIn" href="#" @click.prevent="logout" class="nav-link">退出登录</a>
        <span v-if="isLoggedIn" class="nav-user">欢迎，{{ username }}</span>
      </div>
    </div>
  </nav>
</template>

<script>
import { computed } from 'vue'
import { useRouter } from 'vue-router'
import { useAuthStore } from '@/store'
import { confirmDialog } from '@/utils/dialog'

export default {
  name: 'NavBar',
  setup() {
    const router = useRouter()
    const authStore = useAuthStore()
    
    const isLoggedIn = computed(() => !!authStore.isLoggedIn)
    const username = computed(() => authStore.username || '')
    const isAdmin = computed(() => authStore.currentUser?.role === 'admin')
    
    const logout = async () => {
      const ok = await confirmDialog('确定要退出登录吗？', {
        title: '退出登录',
        confirmText: '退出',
        cancelText: '取消'
      })
      if (!ok) return
      authStore.logout()
      router.push('/login')
    }
    
    return {
      isLoggedIn,
      username,
      isAdmin,
      logout
    }
  }
}
</script>

<style scoped>
.navbar {
  /* background-color: #d8d8d8;; */
  background-image: linear-gradient(
    to right,
    #d8d8d8,
    #cfcfcf,
    #c2c1c1
  );
  height: 80px;
  color: white;
  box-shadow:  1px 1px 10px 1px rgba(0,0,0,0.5);
}

.nav-container {
  max-width: 1600px;
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.nav-brand {
  text-decoration: none;
  font-size: 1.5rem;
  background: url(./logo2.png) no-repeat left center;
  padding-left: 125px;
  background-color: none !important;
}

.brand-text {
  color: #fff;
  font-weight: 700;
}

.brand-highlight {
  color: rgba(141, 143, 145, 1);
}

.nav-menu {
  display: flex;
  align-items: center;
  gap: 20px;
}

.nav-link {
  color: white;
  text-decoration: none;
  padding: 8px 12px;
  border-radius: 4px;
  transition: background-color 0.3s;
}

.nav-link:hover {
  background-color: rgba(255,255,255,0.1);
}

.router-link-active {
  background-color: rgba(255,255,255,0.1);
}

.nav-user {
  margin-left: 10px;
  padding: 8px 12px;
  background-color: rgba(141, 143, 145, 0.8);
  border-radius: 4px;
}

.admin-link {
  display: flex;
  align-items: center;
  gap: 4px;
  background-color: rgba(255, 107, 107, 0.2);
  border: 1px solid rgba(255, 107, 107, 0.5);
}

.admin-link:hover {
  background-color: rgba(255, 107, 107, 0.3);
}

/* 响应式设计 */
@media (max-width: 800px) {
  /* 隐藏登录/注册按钮和首页按钮 */
  .nav-menu .nav-link {
    display: none;
  }
  
  /* 保留退出登录和用户名显示 */
  .nav-user {
    display: inline-block;
  }
}

@media (max-width: 400px) {
  /* 隐藏 AI Sketch to TikZify 文字 */
  .brand-text {
    font-size: 0;
  }
  
  /* 保持 logo 显示 */
  .nav-brand {
    min-width: 100px;
  }
}
</style>