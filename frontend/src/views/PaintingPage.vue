<template>
  <div class="page painting-page">
    <!-- 主体内容 -->
    <div class="bd">
      <div class="wrapper">
        <div class="painting-area">
          <div class="painting-toolbar">
            <button @click="handleSaveSketch" class="btn-save" :disabled="isSaving">
              {{ isSaving ? '保存中...' : '保存草图' }}
            </button>
            <button @click="handleUploadSketch" class="btn-upload" :disabled="isUploading">
              {{ isUploading ? '上传中...' : '上传草图' }}
            </button>
            <span v-if="saveMessage" class="save-message" :class="{ error: isError }">
              {{ saveMessage }}
            </span>
          </div>
          <ExcalidrawComponent ref="excalidrawRef" />
        </div>
          
        
        <!-- 右侧：侧边栏（已提取为组件） -->
        <RightSidebar
          :active-menu="activeMenu"
          :is-flip-from-home="isFlipFromHome"
          :is-flip-from-sketches="isFlipFromSketches"
          :is-flip-from-examples="isFlipFromExamples"
        />
      </div>
    </div>
  </div>
</template>

<script>
import { computed, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { useNavigationStore } from '@/store'
import RightSidebar from '@/components/common/RightSidebar.vue'
import ExcalidrawComponent from '@/components/ExcalidrawComponent.vue'
import { sketchAPI } from '@/utils/api'
import { toast } from '@/utils/toast'

export default {
  name: 'PaintingPage',
  components: { RightSidebar, ExcalidrawComponent },
  setup() {
    const excalidrawRef = ref(null)
    const router = useRouter()
    const route = useRoute()
    const navigationStore = useNavigationStore()
    
    const isSaving = ref(false)
    const isUploading = ref(false)
    const saveMessage = ref('')
    const isError = ref(false)
    const activeMenu = computed(() => {
      const currentPath = route.path
      if (currentPath === '/') return 'home'
      if (currentPath === '/sketches') return 'sketches'
      if (currentPath === '/examples') return 'examples'
      if (currentPath === '/painting') return 'painting'
      return ''
    })
    
    const isFlipFromHome = computed(() => navigationStore.previousPageName === 'Home')
    const isFlipFromSketches = computed(() => navigationStore.previousPageName === 'Sketches')
    const isFlipFromExamples = computed(() => navigationStore.previousPageName === 'Examples')
    
    // 保存草图 - 只保存到"我的草图"列表
    const handleSaveSketch = async () => {
      try {
        isSaving.value = true
        isError.value = false
        saveMessage.value = '正在导出图像...'
        
        // 导出图像
        const imageData = await excalidrawRef.value?.exportImage()
        if (!imageData) {
          throw new Error('无法导出图像')
        }
        
        // 调用 API 保存草图（描述为空）
        const response = await sketchAPI.savePaintedSketch({
          imageBase64: imageData.dataUrl,
          elements: imageData.elements,
          appState: imageData.appState
        })
        
        toast.success('草图已保存到"我的草图"')
        
        // 跳转到我的草图页面
        router.push('/sketches')
        
      } catch (error) {
        console.error('保存草图失败:', error)
        isError.value = true
        saveMessage.value = '保存失败: ' + (error.message || '未知错误')
        toast.error('保存草图失败: ' + (error.message || '未知错误'))
      } finally {
        isSaving.value = false
      }
    }
    
    // 上传草图 - 保存后跳转首页，填充到上传区域
    const handleUploadSketch = async () => {
      try {
        isUploading.value = true
        isError.value = false
        saveMessage.value = '正在上传草图...'
        
        // 导出图像
        const imageData = await excalidrawRef.value?.exportImage()
        if (!imageData) {
          throw new Error('无法导出图像')
        }
        
        // 将图像数据存储到 sessionStorage，供首页使用
        sessionStorage.setItem('paintedSketch', JSON.stringify({
          dataUrl: imageData.dataUrl,
          elements: imageData.elements,
          appState: imageData.appState
        }))
        
        toast.success('草图已上传，请添加描述后生成')
        
        // 跳转到首页
        router.push('/')
        
      } catch (error) {
        console.error('上传草图失败:', error)
        isError.value = true
        saveMessage.value = '上传失败: ' + (error.message || '未知错误')
        toast.error('上传草图失败')
      } finally {
        isUploading.value = false
      }
    }
    
    return {
      excalidrawRef,
      isSaving,
      isUploading,
      saveMessage,
      isError,
      handleSaveSketch,
      handleUploadSketch,
      activeMenu,
      isFlipFromHome,
      isFlipFromSketches,
      isFlipFromExamples
    }
  }
}
</script>

<style scoped>
.page.painting-page {
  min-height: 100vh;
  display: flex;
  flex-direction: column;
}

.bd {
  flex: 1;
  display: flex;
  flex-direction: column;
}

.wrapper {
  display: flex;
  margin: 0 auto;
  max-width: 1600px;
  width: 100%;
  padding:  0px 20px;
  gap: 20px;
  flex: 1;
}

.painting-area {
  flex: 1;
  min-width: 0;
  display: flex;
  flex-direction: column;
  height: calc(100vh - 140px);
  min-height: 700px;
}

.painting-toolbar {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 12px;
  background: #f5f5f5;
  border-radius: 8px 8px 0 0;
  border-bottom: 1px solid #e0e0e0;
}

.btn-save,
.btn-upload {
  padding: 8px 16px;
  border: none;
  border-radius: 6px;
  font-size: 14px;
  font-weight: 500;
  cursor: pointer;
  transition: all 0.2s;
}

.btn-save {
  background: #4CAF50;
  color: white;
}

.btn-save:hover:not(:disabled) {
  background: #45a049;
}

.btn-upload {
  background: #2196F3;
  color: white;
}

.btn-upload:hover:not(:disabled) {
  background: #0b7dda;
}

.btn-save:disabled,
.btn-upload:disabled {
  opacity: 0.5;
  cursor: not-allowed;
}

.save-message {
  font-size: 14px;
  color: #4CAF50;
  font-weight: 500;
}

.save-message.error {
  color: #f44336;
}
</style>
