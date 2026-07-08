<template>
  <div class="excalidraw-wrapper">
    <div ref="containerRef" class="excalidraw-container"></div>
  </div>
</template>

<script>
import { defineComponent, onMounted, onBeforeUnmount, ref } from 'vue'
import React from 'react'
import { createRoot } from 'react-dom/client'
import { Excalidraw } from '@excalidraw/excalidraw'
import '@excalidraw/excalidraw/index.css'

export default defineComponent({
  name: 'ExcalidrawComponent',
  setup(props, { expose }) {
    const containerRef = ref(null)
    let excalidrawAPI = null
    let reactRoot = null
    let readyResolve = null
    const readyPromise = new Promise(resolve => {
      readyResolve = resolve
    })

    if (typeof window !== 'undefined') {
      window.EXCALIDRAW_ASSET_PATH = 'https://unpkg.com/@excalidraw/excalidraw@0.18.0/dist/prod/'
    }

    const initExcalidraw = () => {
      if (!containerRef.value) {
        console.error('[Excalidraw] Container not found')
        return
      }

      try {
        console.log('[Excalidraw] Starting initialization...')
        
        // 使用函数组件，通过回调获取 API
        function DrawingEditor() {
          const handleAPIReady = React.useCallback((api) => {
            if (api) {
              console.log('[Excalidraw] ✓ API received via callback')
              excalidrawAPI = api
              readyResolve()
            }
          }, [])
          
          return React.createElement(Excalidraw, {
            excalidrawAPI: handleAPIReady,
            initialData: {
              elements: [],
              appState: {
                zoom: { value: 1 },
                scrollX: 0,
                scrollY: 0,
                theme: 'light'
              }
            }
          })
        }
        
        reactRoot = createRoot(containerRef.value)
        reactRoot.render(React.createElement(DrawingEditor))
        console.log('[Excalidraw] Component mounted in DOM')
        
      } catch (err) {
        console.error('[Excalidraw] Init error:', err)
        readyResolve() // 防止永久卡住
      }
    }

    onMounted(() => {
      console.log('[Excalidraw] Vue onMounted called')
      setTimeout(initExcalidraw, 100)
    })

    onBeforeUnmount(() => {
      if (reactRoot) {
        try {
          reactRoot.unmount()
        } catch (err) {
          console.error('[Excalidraw] Unmount error:', err)
        }
      }
    })

    // 导出图像
    const exportImage = async () => {
      console.log('[Excalidraw] exportImage() called, API ready:', !!excalidrawAPI)
      
      if (!excalidrawAPI) {
        // 等待 Promise 完成（最多 3 秒）
        console.log('[Excalidraw] Waiting for API...')
        await Promise.race([
          readyPromise,
          new Promise((_, reject) => 
            setTimeout(() => reject(new Error('Init timeout')), 3000)
          )
        ])
      }
      
      if (!excalidrawAPI) {
        throw new Error('Excalidraw API initialization failed')
      }

      try {
        const elements = excalidrawAPI.getSceneElements?.() || []
        const appState = excalidrawAPI.getAppState?.() || {}
        const files = excalidrawAPI.getFiles?.() || null
        
        console.log('[Excalidraw] Exporting', elements.length, 'elements')
        
        const { exportToBlob } = await import('@excalidraw/excalidraw')
        
        const blob = await exportToBlob({
          elements,
          appState,
          files,
          mimeType: 'image/png'
        })
        
        return new Promise((resolve, reject) => {
          const reader = new FileReader()
          reader.onloadend = () => {
            console.log('[Excalidraw] ✓ Export complete')
            resolve({
              dataUrl: reader.result,
              elements,
              appState
            })
          }
          reader.onerror = reject
          reader.readAsDataURL(blob)
        })
      } catch (error) {
        console.error('[Excalidraw] Export error:', error)
        throw error
      }
    }

    expose({
      exportImage,
      getAPI: () => excalidrawAPI,
      isReady: () => !!excalidrawAPI
    })

    return { containerRef }
  }
})
</script>

<style scoped>
.excalidraw-wrapper {
  width: 100%;
  height: 100%;
  min-height: 600px;
  flex: 1;
  border: 1px solid #d9d9d9;
  border-radius: 4px;
  overflow: hidden;
  background: #ffffff;
}

.excalidraw-container {
  width: 100%;
  height: 100%;
}

.excalidraw-wrapper :deep(.excalidraw) {
  width: 100%;
  height: 100%;
}
</style>
