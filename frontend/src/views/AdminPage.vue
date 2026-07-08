<template>
  <div class="admin-page">
    <!-- 主体内容：保持与其他页面一致的结构（bd + wrapper + RightSidebar） -->
    <div class="bd">
      <div class="wrapper">
        <div class="content-area">
          <div class="content-header">
            <h1>管理员后台</h1>
            <div class="admin-info">
              <span class="admin-username">{{ adminInfo.username }}</span>
              <span class="role-badge">管理员</span>
            </div>
          </div>

          <div class="admin-tabs" role="tablist" aria-label="管理员功能">
            <button
              type="button"
              class="tab-btn"
              :class="{ active: activeSection === 'models' }"
              role="tab"
              :aria-selected="activeSection === 'models'"
              @click="switchSection('models')"
            >
              <i class="iconfont icon-aifuzhushenpian"></i>
              模型管理
            </button>
            <button
              type="button"
              class="tab-btn"
              :class="{ active: activeSection === 'users' }"
              role="tab"
              :aria-selected="activeSection === 'users'"
              @click="switchSection('users')"
            >
              <i class="iconfont icon-shouye3"></i>
              用户管理
            </button>
          </div>

          <div class="admin-main" role="tabpanel">
            <AdminModelsSection v-if="activeSection === 'models'" />
            <AdminUsersSection v-if="activeSection === 'users'" />
          </div>
        </div>

        <!-- 右侧：统一侧边栏 -->
        <RightSidebar
          :active-menu="activeMenu"
          :is-flip-from-home="isFlipFromHome"
          :is-flip-from-sketches="isFlipFromSketches"
          :is-flip-from-examples="isFlipFromExamples"
          title="管理员后台"
          content="系统管理"
        />
      </div>
    </div>
  </div>
</template>

<script setup>
import { computed, onMounted, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { useNavigationStore } from '@/store'
import { adminAPI } from '@/utils/api'
import { toast } from '@/utils/toast'
import AdminModelsSection from '@/components/admin/AdminModelsSection.vue'
import AdminUsersSection from '@/components/admin/AdminUsersSection.vue'
import RightSidebar from '@/components/common/RightSidebar.vue'

const router = useRouter()
const route = useRoute()
const navigationStore = useNavigationStore()

// 管理员信息
const adminInfo = ref({
  username: '',
  email: '',
  role: ''
})

// 当前激活的部分
const activeSection = ref('models')

// 切换部分
const switchSection = (section) => {
  activeSection.value = section
}

// 加载管理员信息
const loadAdminInfo = async () => {
  try {
    const data = await adminAPI.getAdminInfo()
    adminInfo.value = data
  } catch (error) {
    console.error('加载管理员信息失败:', error)
    if (error.status === 403) {
      toast.error('您没有管理员权限')
      router.push('/')
    }
  }
}

const activeMenu = computed(() => {
  const currentPath = route.path
  if (currentPath === '/') return 'home'
  if (currentPath === '/sketches') return 'sketches'
  if (currentPath === '/examples') return 'examples'
  if (currentPath === '/painting') return 'painting'
  if (currentPath === '/admin') return 'admin'
  return ''
})

const isFlipFromHome = computed(() => navigationStore.previousPageName === 'Home')
const isFlipFromSketches = computed(() => navigationStore.previousPageName === 'Sketches')
const isFlipFromExamples = computed(() => navigationStore.previousPageName === 'Examples')


// 页面加载时初始化
onMounted(async () => {
  await loadAdminInfo()
})
</script>

<style scoped>
.admin-page {
  min-height: 100vh;
  display: flex;
  flex-direction: column;
}

.wrapper {
  display: flex;
  margin: 0 auto;
  max-width: 1600px;
  width: 100%;
  padding: 0 20px;
  gap: 10px;
}

.content-area {
  flex: 1;
  min-width: 0;
}

.content-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 16px 10px;
}

.content-header h1 {
  margin: 0;
  font-size: 28px;
  color: #333;
}

.admin-info {
  display: flex;
  align-items: center;
  gap: 10px;
}

.admin-username {
  color: rgba(141, 143, 145, 1);
}

.role-badge {
  background: #bddbf1;
  color: #333;
  padding: 4px 12px;
  border-radius: 12px;
  font-size: 14px;
}

.role-badge.role-admin {
  background: #ff6b6b;
  background: #f5f5f5;
    flex: 1;
    min-width: 0;
    padding: 0 10px 20px;
  }

  .admin-tabs {
    display: flex;
    gap: 10px;
    padding: 0 10px 10px;
  }

  .tab-btn {
    display: inline-flex;
    align-items: center;
    gap: 8px;
    padding: 10px 14px;
    border-radius: 10px;
    border: 2px solid #e2e2e2;
    background: #fff;
    color: rgba(141, 143, 145, 1);
    cursor: pointer;
    transition: all 0.2s ease;
  }

  .tab-btn:hover {
    background: #bddbf1;
    color: #333;
  }

  .tab-btn.active {
    background: #bddbf1;
    color: #333;
  }

.admin-nav a.active {
  background: #bddbf1;
  color: #333;
}

.admin-main {
  flex: 1;
}
</style>

