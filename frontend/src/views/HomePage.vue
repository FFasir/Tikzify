<template>
  <div class="home-page">
    <!-- 主体内容 -->
      <div class="bd">
        <div class="wrapper">
        <div class="left">
          <!-- 左侧：草图绘制区域 -->
          <div class="lleft">
            <div class="top">
              <h4>草图绘制</h4>
              <div class="sketch-area" @click="triggerFileInput">
                <div v-if="!sketchImage" class="upload-prompt">
                  <p>点击上传草图或拖拽文件到此区域</p>
                </div>
                <img v-else :src="sketchImage" alt="草图" class="sketch-preview">
                <input 
                  type="file" 
                  ref="fileInput" 
                  class="transparent-input" 
                  accept="image/*"
                  @click.stop
                  @change="handleFileUpload"
                >
              </div>
              <ul>
                <li><button @click="importSketch">导入草图</button></li>
                <li><button @click="saveSketchWithDescription" :disabled="isSaving">{{ isSaving ? '保存中...' : '保存草图' }}</button></li>
              </ul>
            </div>
            <div class="buttom">
              <h4>图形描述</h4>
              <p>示例：直角三角形，直角边3cm×4cm，红色直角符号，地板标注"3cm"</p>
              <textarea 
                v-model="graphDescription" 
                placeholder="请输入图形细节描述..."
                @input="updateDescription"
              ></textarea>
            </div>
            <div class="model-selector-container">
              <label for="model-select">选择模型：</label>
              <select
                id="model-select"
                v-model="selectedModel"
                class="model-select"
                :title="selectedModelInfo && selectedModelInfo.description ? selectedModelInfo.description : ''"
              >
                <option v-for="m in availableModels" :key="m.model_name" :value="m.model_name">
                  {{ m.display_name || m.model_name }}
                </option>
                <option v-if="availableModels.length === 0" value="" disabled>
                  暂无可用模型（请联系管理员在后台启用）
                </option>
              </select>
              <div v-if="selectedModelInfo && selectedModelInfo.description" class="model-description">
                模型说明：{{ selectedModelInfo.description }}
              </div>
            </div>
            <div class="button-container">
                  <button 
                    v-if="!lastResult || lastResult.status === 'pending' || lastResult.status === 'processing'"
                    @click="generateTikZ" 
                    :disabled="!(graphDescription || sketchImage) || isGenerating">
                    {{ isGenerating ? `生成中... ${generationProgress}` : 'TikZify - 生成TikZ代码与示例图' }}
                  </button>
                  <button 
                    v-else
                    @click="openReworkDialog" 
                    :disabled="!canRework || isGenerating || isReworking"
                    class="rework-button">
                    {{ isReworking ? '重新生成中...' : '反馈并重新绘制' }}
                  </button>
            </div>
          </div>
          
          <!-- 中间：代码生成区域 -->
          <div class="lright">
            <div class="top">
              <ul>
                <li><a href="#" :class="{active: activeTab === 'tikz'}" @click.prevent="switchTab('tikz')">TikZ代码</a></li>
                <li><a href="#" :class="{active: activeTab === 'example'}" @click.prevent="switchTab('example')">示例图</a></li>
              </ul>
            </div>
            <div class="content">
              <h4>{{ activeTab === 'tikz' ? '生成的TikZ代码' : '示例图' }}</h4>
              <div class="tikz" v-if="activeTab === 'tikz'">
                <textarea
                  v-if="tikzCode"
                  v-model="tikzCode"
                  class="tikz-editor"
                  spellcheck="false"
                ></textarea>
                <div v-else class="empty-state">
                  <span class="iconfont icon-daima"></span>
                  <p>等待生成TikZ代码...</p>
                </div>
              </div>
              <div class="example-image" v-else>
                <div v-if="exampleImage" class="image-container">
                  <img :key="exampleImage" :src="exampleImage" alt="示例图" @error="handleExampleImageError">
                </div>
                <div v-else class="empty-state">
                  <span class="iconfont icon-tupian"></span>
                  <p>暂无示例图</p>
                </div>
              </div>
            </div>
            <!-- 代码操作按钮：复制代码 & 下载PDF（样式与导入/保存一致） -->
            <div class="code-action">
              <ul class="action-buttons">
                <li><button @click="copyCode">复制代码</button></li>
                <li><button @click="recompileTikZ" :disabled="!canRecompile || isRecompiling">{{ isRecompiling ? '编译中...' : (currentTaskId ? '重新编译' : '编译') }}</button></li>
                <li><button @click="downloadPDF">下载PDF</button></li>
              </ul>
            </div>

            <div class="compile-errors" v-if="lastResult && lastResult.status === 'failed'">
              <h5>错误信息</h5>
              <div v-if="isApiKeyError(lastResult)" class="error-section api-key-error">
                <p class="error-title">⚠️ API Key 配置错误</p>
                <p class="error-message">{{ getApiKeyErrorMessage(lastResult) }}</p>
                <router-link to="/settings" class="btn-fix">前往设置页面配置</router-link>
              </div>
              <div v-else-if="lastResult.compile_error_type || lastResult.compile_error_message" class="error-section compile-error">
                <p class="error-title">{{ isModelProviderError(lastResult) ? '🤖 模型调用错误' : '🛠️ TikZ 编译错误' }}</p>
                <p v-if="lastResult.compile_error_type" class="error-type">类型：{{ lastResult.compile_error_type }}</p>
                <p v-if="lastResult.compile_error_message" class="error-message">信息：{{ lastResult.compile_error_message }}</p>
                <p v-if="lastResult.compile_error_line_hint" class="error-hint">提示：{{ lastResult.compile_error_line_hint }}</p>
              </div>
              <div v-else-if="lastResult.dependency_missing" class="error-section system-error">
                <p class="error-title">⚠️ 系统配置错误</p>
                <p class="error-message">系统缺少 LaTeX 编译器，请联系管理员安装 TeX Live 或 MiKTeX。</p>
              </div>
              <div v-else class="error-section general-error">
                <p class="error-title">❌ 生成失败</p>
                <p class="error-message">{{ lastResult.message || '未知错误，请重试' }}</p>
              </div>
            </div>
          </div>
        </div>
        
        <!-- 右侧：侧边栏（已提取为组件） -->
        <RightSidebar
          ref="rightSidebar"
          :active-menu="activeMenu"
          :is-flip-from-home="isFlipFromHome"
          :is-flip-from-sketches="isFlipFromSketches"
          :is-flip-from-examples="isFlipFromExamples"
          :is-flip-from-excalidraw="isFlipFromExcalidraw"
          title="首页"
          content="智能手绘识别系统"
        />
      </div>
  </div>

  <!-- 返工弹窗置于页面根内，保证路由过渡包裹的是单一根元素 -->
  <div v-if="showReworkDialog" class="modal-backdrop">
    <div class="modal rework-modal">
      <div class="modal-header">
        <h3>反馈并重新绘制</h3>
        <button class="close-btn" @click="closeReworkDialog">&times;</button>
      </div>

      <!-- 图片对比区域 -->
      <div class="image-compare-section">
        <div class="compare-title">
          <span class="iconfont icon-duibi"></span>
          AI将对比以下两张图片并分析差异
        </div>
        <div class="image-compare-grid">
          <div class="compare-item">
            <div class="compare-label">原始草图</div>
            <div class="compare-image-wrapper">
              <img v-if="sketchImage" :src="sketchImage" alt="原始草图" />
              <div v-else class="no-image">暂无原图</div>
            </div>
          </div>
          <div class="compare-arrow">
            <span class="iconfont icon-jiantou">→</span>
          </div>
          <div class="compare-item">
            <div class="compare-label">生成结果</div>
            <div class="compare-image-wrapper">
              <img v-if="exampleImage" :key="exampleImage" :src="exampleImage" alt="生成结果" @error="handleExampleImageError" />
              <div v-else class="no-image">暂无生成图</div>
            </div>
          </div>
        </div>
      </div>

      <!-- 编译错误提示区域 -->
      <div v-if="hasCompileError" class="error-hint-section">
        <div class="error-hint-header">
          <span class="iconfont icon-jinggao">⚠️</span>
          <span>检测到编译错误，已自动添加到反馈说明</span>
        </div>
        <div class="error-hint-content">
          <p v-if="lastResult?.compile_error_type"><strong>错误类型：</strong>{{ lastResult.compile_error_type }}</p>
          <p v-if="lastResult?.compile_error_message"><strong>错误信息：</strong>{{ lastResult.compile_error_message }}</p>
          <p v-if="lastResult?.compile_error_line_hint"><strong>位置提示：</strong>{{ lastResult.compile_error_line_hint }}</p>
        </div>
      </div>

      <!-- TikZ代码折叠区域 -->
      <div class="tikz-code-section">
        <div class="tikz-code-header" @click="toggleTikzCodeExpand">
          <span class="iconfont icon-daima">📝</span>
          <span>当前TikZ代码</span>
          <span class="expand-icon">{{ isTikzCodeExpanded ? '▼' : '▶' }}</span>
        </div>
        <div v-if="isTikzCodeExpanded" class="tikz-code-content">
          <pre>{{ tikzCode || '(暂无代码)' }}</pre>
        </div>
      </div>

      <!-- 反馈表单 -->
      <div class="rework-form">
        <label class="field">
          <span>使用模型（留空则使用原模型）</span>
          <select v-model="reworkForm.model_name">
            <option value="">继承原任务模型</option>
            <option v-for="model in availableModels" :key="model.model_name" :value="model.model_name">
              {{ model.display_name || model.model_name }}
            </option>
          </select>
        </label>

        <label class="field">
          <span>补充说明（AI将结合图片对比和此说明进行修改）</span>
          <textarea 
            v-model="reworkForm.reason_text" 
            :placeholder="reworkTextPlaceholder"
            rows="4"
          ></textarea>
        </label>

        <div class="checkbox-group">
          <label class="checkbox-field">
            <input type="checkbox" v-model="reworkForm.allow_major_changes"> 
            <span>允许较大改动</span>
          </label>
          <label class="checkbox-field">
            <input type="checkbox" v-model="reworkForm.auto_analyze_diff" checked> 
            <span>AI自动分析图片差异</span>
          </label>
        </div>
      </div>

      <div class="modal-actions">
        <button @click="closeReworkDialog" class="ghost">取消</button>
        <button @click="submitRework" :disabled="isReworking" class="primary">
          {{ isReworking ? '正在让AI分析并修改...' : '提交反馈并重新生成' }}
        </button>
      </div>
    </div>
  </div>
</div>
</template>

<script>
import { ref, onMounted, watch, computed, nextTick } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { useNavigationStore } from '@/store'
import { sketchAPI, userAPI } from '@/utils/api'
import RightSidebar from '@/components/common/RightSidebar.vue'
import { toast } from '@/utils/toast'
import { confirmDialog } from '@/utils/dialog'

export default {
  name: 'HomePage',
  components: { RightSidebar },
  setup() {
    const route = useRoute()
    const router = useRouter()
    const navigationStore = useNavigationStore()
    const fileInput = ref(null)
    const rightSidebar = ref(null)
    
    // 响应式数据
    const sketchImage = ref(null)
    const sketchFile = ref(null)
    const graphDescription = ref('')
    const activeTab = ref('tikz')
    const activeMenu = ref('home')
    const tikzCode = ref('')
    const exampleImage = ref(null)
    const isGenerating = ref(false)
    const isSaving = ref(false)
    const isRecompiling = ref(false)
    const selectedModel = ref('')
    const availableModels = ref([])

    const selectedModelInfo = computed(() => {
      const list = Array.isArray(availableModels.value) ? availableModels.value : []
      const current = String(selectedModel.value || '')
      return list.find(m => String((m && m.model_name) || '') === current) || null
    })
    const generationProgress = ref('')
    const currentTaskId = ref(null)
    const currentLoadedSketchId = ref(null)
    const lastResult = ref(null)
    const pollTimer = ref(null)
    const pollTimeoutTimer = ref(null)

    const showReworkDialog = ref(false)
    const isReworking = ref(false)
    const isTikzCodeExpanded = ref(false)
    const reworkForm = ref({
      reason_type: 'layout_issue',
      reason_text: '',
      allow_major_changes: false,
      max_rework_attempts: null,
      auto_analyze_diff: true,
      model_name: '', // 空字符串表示继承原模型
    })
    
    // 判断是否有编译错误
    const hasCompileError = computed(() => {
      return !!(lastResult.value && (
        lastResult.value.compile_error_type ||
        lastResult.value.compile_error_message ||
        lastResult.value.status === 'failed'
      ))
    })

    // 根据状态生成占位符文本
    const reworkTextPlaceholder = computed(() => {
      if (hasCompileError.value) {
        return '已自动填充编译错误信息，你可以补充其他修改建议...'
      }
      return '描述你希望如何修改，例如：\n- 调整节点间距\n- 修改颜色样式\n- 添加缺失的标注\n- 调整布局方向'
    })

    // 切换TikZ代码展开状态
    const toggleTikzCodeExpand = () => {
      isTikzCodeExpanded.value = !isTikzCodeExpanded.value
    }

    // 判断是否从 HomePage 跳转过来
    const isFlipFromHome = computed(() => navigationStore.previousPageName === 'Home')
    
    // 判断是否从 SketchesPage 跳转过来
    const isFlipFromSketches = computed(() => navigationStore.previousPageName === 'Sketches')
    
    // 判断是否从 ExamplesPage 跳转过来
    const isFlipFromExamples = computed(() => navigationStore.previousPageName === 'Examples')

    // 判断是否从 Home 页面跳转到 Excalidraw（用于触发侧边栏翻转动画）
    const isFlipFromExcalidraw = computed(() => navigationStore.previousPageName === 'Painting')

    const canRework = computed(() => {
      return !!(lastResult.value && lastResult.value.tikz_code && currentTaskId.value)
    })

    const canRecompile = computed(() => {
      // 示例库载入的模板没有 taskId，但依然应该允许“编译”
      return !!(tikzCode.value && String(tikzCode.value).trim().length > 0)
    })

    const ensureAnyApiKeyConfiguredOrPrompt = async () => {
      try {
        const res = await userAPI.getProviderKeys({ noRedirectOn401: true })
        const list = Array.isArray(res) ? res : []
        const openaiConfigured = !!list.find(x => x.provider === 'openai')?.configured
        const anthropicConfigured = !!list.find(x => x.provider === 'anthropic')?.configured
        if (openaiConfigured || anthropicConfigured) {
          return true
        }

        const ok = await confirmDialog('当前账号尚未配置任何在线模型 API Key，是否现在去设置？', {
          title: '未配置 API Key',
          confirmText: '去设置',
          cancelText: '取消'
        })
          if (ok) {
            router.push('/settings')
          }
        return false
      } catch (e) {
        // 401 交由现有逻辑处理
        if (e && (e.status === 401 || e.isAuthError)) {
          throw e
        }
        // 获取状态失败时不阻塞生成，避免因为网络/临时错误影响使用
        return true
      }
    }

    // 方法
    const triggerFileInput = () => {
      fileInput.value.click()
    }
    
    const handleFileUpload = (event) => {
      const file = event.target.files[0]
      if (file) {
        sketchFile.value = file
        const reader = new FileReader()
        reader.onload = (e) => {
          sketchImage.value = e.target.result
        }
        reader.readAsDataURL(file)
      }
    }
    
    const importSketch = () => {
      triggerFileInput()
    }
    
    const saveSketch = () => {
      // 已废弃：此函数现在由saveSketchWithDescription替代
      // 为保持兼容性保留，直接调用新函数
      saveSketchWithDescription()
    }
    
    const updateDescription = () => {
      // 可以在这里添加实时验证或提示
      console.log('图形描述更新:', graphDescription.value)
    }
    
    const switchTab = (tab) => {
      activeTab.value = tab
    }

    const clearPolling = () => {
      if (pollTimer.value) {
        clearInterval(pollTimer.value)
        pollTimer.value = null
      }
      if (pollTimeoutTimer.value) {
        clearTimeout(pollTimeoutTimer.value)
        pollTimeoutTimer.value = null
      }
    }

    const staticBase = () => {
      const apiBase = process.env.VUE_APP_API_BASE_URL || '/api/v1'
      if (apiBase.startsWith('http')) return apiBase.replace(/\/api\/v1\/?$/, '')
      return window.location.origin
    }

    const normalizeStaticUrl = (url) => {
      if (!url) return null
      return url.replace(/^https?:\/\/localhost:8000/, '')
    }

    const applyPreviewUrl = (url, { cacheBust = false } = {}) => {
      const normalized = normalizeStaticUrl(url)
      if (!normalized) return null
      const full = normalized.startsWith('http') ? normalized : `${staticBase()}${normalized}`
      if (!cacheBust) return full
      const sep = full.includes('?') ? '&' : '?'
      // 注意：/static 在 nginx 下可能被设置为 immutable；这里确保每次编译都生成一个全新 URL
      const nonce = `${Date.now()}_${Math.random().toString(16).slice(2)}`
      return `${full}${sep}v=${nonce}`
    }

    const handleExampleImageError = () => {
      // 若新 URL 加载失败（例如后端没生成 svg/png，返回了 pdf），清空以避免继续显示旧图
      exampleImage.value = null
      toast.error('示例图加载失败，请稍后重试或检查编译输出')
    }

    // 检测是否为API Key相关错误
    const isApiKeyError = (result) => {
      if (!result) return false
      const msg = (result.message || '').toLowerCase()
      const compileMsg = (result.compile_error_message || '').toLowerCase()
      const failedReason = (result.failed_reason || '').toLowerCase()
      
      return msg.includes('api key') || msg.includes('api_key') || 
             msg.includes('未配置') || msg.includes('not configured') ||
             compileMsg.includes('api key') || compileMsg.includes('未配置') ||
             failedReason.includes('api key') || failedReason.includes('未配置') ||
             msg.includes('authentication') || msg.includes('unauthorized')
    }

    // 检测是否为模型供应商/网络调用错误（不是 TikZ 编译错误）
    const isModelProviderError = (result) => {
      if (!result) return false
      const parts = [
        result.message,
        result.compile_error_message,
        result.failed_reason,
        result.compile_log
      ].filter(Boolean).join(' ').toLowerCase()

      // 典型供应商/网络错误关键词（中英文混合）
      return (
        parts.includes('claude api') ||
        parts.includes('openai api') ||
        parts.includes('anthropic') ||
        parts.includes('request not allowed') ||
        parts.includes('forbidden') ||
        parts.includes('rate limit') ||
        parts.includes('429') ||
        parts.includes('timeout') ||
        parts.includes('timed out') ||
        parts.includes('网络错误') ||
        parts.includes('network error') ||
        parts.includes('连接') && parts.includes('失败')
      )
    }

    // 获取API Key错误的友好提示信息
    const getApiKeyErrorMessage = (result) => {
      const msg = (result.message || '').toLowerCase()
      const compileMsg = (result.compile_error_message || '').toLowerCase()
      const failedReason = (result.failed_reason || '').toLowerCase()
      const fullMsg = `${msg} ${compileMsg} ${failedReason}`
      
      if (fullMsg.includes('openai') || fullMsg.includes('gpt')) {
        return 'OpenAI API Key 未配置或无效，请配置有效的 OpenAI Key'
      } else if (fullMsg.includes('anthropic') || fullMsg.includes('claude')) {
        return 'Claude API Key 未配置或无效，请配置有效的 Anthropic Key'
      } else if (fullMsg.includes('invalid') || fullMsg.includes('unauthorized')) {
        return 'API Key 认证失败，请检查密钥是否正确或是否已过期'
      } else {
        return 'API Key 未配置或无效，请在设置页面配置相应的 API Key'
      }
    }

    const handleFinalResult = (result) => {
      lastResult.value = result
      currentTaskId.value = result.task_id

      if (result.tikz_code) {
        tikzCode.value = result.tikz_code
      }
      if (result.preview_url) {
        exampleImage.value = applyPreviewUrl(result.preview_url, { cacheBust: true })
      }
      graphDescription.value = result.original_description || ''
      sketchImage.value = result.original_image_url ? applyPreviewUrl(result.original_image_url) : null
      if (result.model_name) {
        selectedModel.value = result.model_name
      }
      activeTab.value = 'tikz'

      if (result.status === 'success') {
        generationProgress.value = '生成完成！'
        toast.success('TikZ代码和示例图已生成成功！')
        // 生成成功后清除加载的草图ID，重置状态
        currentLoadedSketchId.value = null
      } else if (result.status === 'failed') {
        let errorMsg = result.message || '未知错误'
        
        // 先检查是否是API Key相关错误
        const msgLower = (errorMsg || '').toLowerCase()
        const compileMsgLower = (result.compile_error_message || '').toLowerCase()
        
        if (msgLower.includes('api key') || msgLower.includes('api_key') || 
            msgLower.includes('未配置') || msgLower.includes('not configured') ||
            compileMsgLower.includes('api key') || compileMsgLower.includes('未配置')) {
          // API Key 错误
          if (msgLower.includes('openai') || msgLower.includes('gpt')) {
            errorMsg = 'OpenAI API Key 未配置或无效，请在设置页面配置 OpenAI Key'
          } else if (msgLower.includes('anthropic') || msgLower.includes('claude')) {
            errorMsg = 'Claude API Key 未配置或无效，请在设置页面配置 Anthropic Key'
          } else {
            errorMsg = 'API Key 未配置或无效，请在设置页面配置相应的 API Key'
          }
          toast.error(errorMsg)
        } else if (msgLower.includes('authentication') || msgLower.includes('unauthorized') || 
                   msgLower.includes('invalid') && msgLower.includes('key')) {
          // 认证失败
          errorMsg = 'API Key 认证失败，请检查密钥是否正确或是否已过期'
          toast.error(errorMsg)
        } else if (msgLower.includes('quota') || msgLower.includes('额度') || 
                   msgLower.includes('insufficient') || msgLower.includes('balance')) {
          // 额度不足
          errorMsg = 'API 额度不足或账户余额不足，请检查你的 API 账户'
          toast.error(errorMsg)
        } else if (msgLower.includes('rate limit') || msgLower.includes('too many requests')) {
          // 请求频率限制
          errorMsg = '请求过于频繁，请稍后再试'
          toast.warning(errorMsg)
        } else if (result.dependency_missing) {
          // LaTeX 编译器缺失
          errorMsg = '系统缺少LaTeX编译器，请联系管理员'
        } else if (result.compile_error_message) {
          // TikZ 编译错误
          errorMsg = result.compile_error_message
          if (result.compile_error_line_hint) {
            errorMsg += ` (提示: ${result.compile_error_line_hint})`
          }
        } else if (result.compile_log) {
          // 使用编译日志
          errorMsg = `编译错误: ${result.compile_log}`
        }
        
        generationProgress.value = `生成失败: ${errorMsg}`
      }

      isGenerating.value = false
      isReworking.value = false
    }

    const startPolling = (taskId, label = '生成', modelName = null) => {
      clearPolling()
      isGenerating.value = true
      generationProgress.value = `${label}任务已提交，等待处理...`

      const modelLower = String(modelName || selectedModel.value || '').toLowerCase()
      const isLongRunningModel = modelLower.includes('llava')
      let hasShownLongRunningHint = false

      const pollOnce = async () => {
        try {
          const status = await sketchAPI.getTaskStatus(taskId)
          const percent = Math.round((status.progress || 0) * 100)
          const suffix = isLongRunningModel && hasShownLongRunningHint ? '（本地模型推理较慢，继续等待中…）' : ''
          generationProgress.value = `状态: ${status.status} (${percent}%)${suffix}`

          if (status.status === 'success' || status.status === 'failed' || status.status === 'timeout') {
            clearPolling()
            const result = await sketchAPI.getTaskResult(taskId)
            handleFinalResult(result)
            isGenerating.value = false
            isReworking.value = false
          }
        } catch (error) {
          console.error('轮询任务状态失败:', error)
          clearPolling()
          isGenerating.value = false
          isReworking.value = false
          generationProgress.value = '查询状态失败'
          if (error.status === 401 || error.isAuthError) {
            return
          }
          toast.error('查询任务状态失败，请稍后手动查看结果')
        }
      }

      pollTimer.value = setInterval(pollOnce, 2000)
      pollTimeoutTimer.value = setTimeout(() => {
        if (isGenerating.value) {
          // LLaVA / TikZ-LLaVA：不因为前端计时器停止轮询，只给出“耗时较长”的提示
          if (isLongRunningModel) {
            hasShownLongRunningHint = true
            pollTimeoutTimer.value = null
            generationProgress.value = '本地模型生成耗时较长，仍在处理中…（继续等待中）'
            return
          }

          clearPolling()
          isGenerating.value = false
          isReworking.value = false
          generationProgress.value = '任务超时，请稍后查看结果'
          toast.info('任务处理时间较长，请稍后在"我的草图"中查看结果')
        }
      }, 120000)

      // 防御：如果轮询结果已到终态但回调未及时落地，强制在下一轮关闭加载态
      setTimeout(() => {
        if (!pollTimer.value && isGenerating.value && lastResult.value && (lastResult.value.status === 'success' || lastResult.value.status === 'failed')) {
          isGenerating.value = false
          isReworking.value = false
          generationProgress.value = ''
        }
      }, 2500)

      // 立即执行一次，避免等待首个 interval
      pollOnce()
    }
    
    const saveSketchWithDescription = async () => {
      if (!graphDescription.value.trim()) {
        toast.info('请输入图形描述')
        return
      }
      
      isSaving.value = true
      try {
        // 如果是已加载的草图，更新描述
        if (currentLoadedSketchId.value) {
          await sketchAPI.updateSketchDescription(currentLoadedSketchId.value, graphDescription.value)
          toast.success('草图描述已更新')
          return
        }
        
        // 新保存草图的逻辑
        if (!sketchImage.value) {
          toast.info('请先上传或绘制草图')
          return
        }
        
        // 如果是从绘图页面来的，已经有 sketchFile
        // 否则需要转换 sketchImage 数据
        if (sketchFile.value) {
          // 从文件上传的
          const response = await sketchAPI.uploadFile(sketchFile.value, graphDescription.value)
          toast.success('草图已保存到"我的草图"')
          // 清空表单
          sketchImage.value = null
          sketchFile.value = null
          graphDescription.value = ''
          currentLoadedSketchId.value = null
        } else if (sketchImage.value) {
          // 从绘图页面来的数据（base64）
          await sketchAPI.savePaintedSketch({
            imageBase64: sketchImage.value,
            description: graphDescription.value
          })
          toast.success('草图已保存到"我的草图"')
          // 清空表单
          sketchImage.value = null
          sketchFile.value = null
          graphDescription.value = ''
          currentLoadedSketchId.value = null
        }
      } catch (error) {
        console.error('保存草图失败:', error)
        toast.error('保存草图失败: ' + (error.message || '未知错误'))
      } finally {
        isSaving.value = false
      }
    }
    
    const generateTikZ = async () => {
      if (!graphDescription.value.trim() && !sketchImage.value) {
        toast.info('请上传草图或输入图形描述，至少需要其中一个')
        return
      }

      if (!selectedModel.value) {
        toast.info('暂无可用模型，请联系管理员在后台启用')
        return
      }

      // 若当前账号尚未配置任何在线 API Key，则先引导去配置（避免“没配 key 也能用”的困惑）
      try {
        const ok = await ensureAnyApiKeyConfiguredOrPrompt()
        if (!ok) return
      } catch (e) {
        if (e && (e.status === 401 || e.isAuthError)) {
          return
        }
      }
      
      isGenerating.value = true
      generationProgress.value = '提交任务...'
      tikzCode.value = ''
      exampleImage.value = null
      
      try {
        // 1. 提交生成任务
        const taskResponse = await sketchAPI.generateTikZ(
          graphDescription.value,
          sketchFile.value,
          selectedModel.value,
          { noRedirectOn401: true },
          currentLoadedSketchId.value
        )
        
        currentTaskId.value = taskResponse.task_id
        startPolling(currentTaskId.value, '生成', selectedModel.value)
        
      } catch (error) {
        console.error('生成TikZ失败:', error)
        isGenerating.value = false
        generationProgress.value = ''
        if (error.status === 401 || error.isAuthError) {
          return
        }
        const msg = String(error.message || '')
        const isMissingApiKey =
          (error.status === 400 || !error.status) &&
          (msg.includes('未配置 OpenAI API Key') || msg.includes('未配置 Claude API Key') || msg.includes('未配置') && msg.includes('API Key'))

        if (isMissingApiKey) {
          const ok = await confirmDialog('当前账号尚未配置在线模型 API Key，是否现在去设置？', {
            title: '未配置 API Key',
            confirmText: '去设置',
            cancelText: '取消'
          })
          if (ok) {
            router.push('/settings')
          }
          return
        }

        toast.error(`生成失败: ${error.message || '未知错误'}`)
      } finally {
        // 防止未捕获的早期返回导致长时间 loading 态
        if (!pollTimer.value && !pollTimeoutTimer.value && (!currentTaskId.value || lastResult.value)) {
          isGenerating.value = false
          isReworking.value = false
        }
      }
    }

    // 加载指定任务的结果（用于从 我的草图 页面跳回并查看/编辑）
    const loadTask = async (taskId, action) => {
      if (!taskId) {
        console.log('loadTask: taskId 为空，跳过加载')
        return
      }
      console.log(`[HomePage] 开始加载任务: taskId=${taskId}, action=${action}`)
      try {
        generationProgress.value = '加载任务中...'
        const result = await sketchAPI.getTaskResult(taskId)
        console.log(`[HomePage] 任务结果加载成功:`, result)
        currentTaskId.value = taskId
        lastResult.value = result
        if (result.tikz_code) {
          tikzCode.value = result.tikz_code
          console.log(`[HomePage] TikZ代码已加载，长度: ${tikzCode.value.length}`)
        }
        if (result.preview_url) {
          exampleImage.value = applyPreviewUrl(result.preview_url, { cacheBust: true })
          console.log(`[HomePage] 预览图已加载: ${exampleImage.value}`)
        }
        graphDescription.value = result.original_description || ''
        sketchImage.value = result.original_image_url ? applyPreviewUrl(result.original_image_url) : null
        if (result.model_name) {
          selectedModel.value = result.model_name
        }
        sketchFile.value = null
        activeTab.value = 'tikz'
        generationProgress.value = ''
        console.log(`[HomePage] 任务加载完成！`)

        if (action === 'edit') {
          // 进入编辑模式：把tikz代码保留在编辑区，用户可修改后再次提交
          console.log(`[HomePage] 进入编辑模式`)
          // 如需填充图形描述，可在此尝试从结果提取或留空
        } else if (action === 'rework') {
          openReworkDialog()
        }
      } catch (err) {
        console.error('[HomePage] 加载任务结果失败:', err)
        console.error('错误详情:', err.message, err.data)
        if (err.status === 401 || err.isAuthError) {
          return
        }
        toast.error(`加载任务失败: ${err.message}`)
        generationProgress.value = ''
      }
    }

    // 复制 TikZ 代码到剪贴板
    const copyCode = async () => {
      if (!tikzCode.value) {
        toast.info('当前没有TikZ代码可复制')
        return
      }
      try {
        if (navigator.clipboard && navigator.clipboard.writeText) {
          await navigator.clipboard.writeText(tikzCode.value)
        } else {
          const textarea = document.createElement('textarea')
          textarea.value = tikzCode.value
          document.body.appendChild(textarea)
          textarea.select()
          document.execCommand('copy')
          document.body.removeChild(textarea)
        }
        toast.success('TikZ代码已复制到剪贴板')
      } catch (err) {
        console.error('复制失败', err)
        toast.error('复制失败，请手动复制')
      }
    }

    // 下载 PDF：优先尝试从后端获取已生成的 PDF，否则回退为下载 .tex 源文件
    const downloadPDF = async () => {
      try {
        if (currentTaskId.value) {
          const result = await sketchAPI.getTaskResult(currentTaskId.value)

          // 同步 lastResult，便于返工
          lastResult.value = result

          // 优先使用 URL 下载
          if (result.pdf_url) {
            const normalized = normalizeStaticUrl(result.pdf_url)
            const fullUrl = normalized.startsWith('http') ? normalized : `${staticBase()}${normalized}`
            const filename = (result.pdf_url.split('/').pop() || 'tikz_output.pdf')

            // 使用带 download 属性的隐藏链接强制浏览器保存到下载目录
            const link = document.createElement('a')
            link.href = fullUrl
            link.download = filename
            link.target = '_blank'
            document.body.appendChild(link)
            link.click()
            link.remove()
            return
          }

          // 次选：base64 PDF
          if (result.pdf_base64) {
            const byteChars = atob(result.pdf_base64)
            const byteNumbers = new Array(byteChars.length)
            for (let i = 0; i < byteChars.length; i++) {
              byteNumbers[i] = byteChars.charCodeAt(i)
            }
            const byteArray = new Uint8Array(byteNumbers)
            const blob = new Blob([byteArray], { type: 'application/pdf' })
            const url = URL.createObjectURL(blob)
            const a = document.createElement('a')
            a.href = url
            a.download = 'tikz_output.pdf'
            document.body.appendChild(a)
            a.click()
            a.remove()
            URL.revokeObjectURL(url)
            return
          }
        }

        // 若无任务，但有 TikZ 代码 → 下载 .tex
        if (tikzCode.value) {
          const blob = new Blob([tikzCode.value], { type: 'text/plain;charset=utf-8' })
          const url = URL.createObjectURL(blob)
          const a = document.createElement('a')
          a.href = url
          a.download = 'tikz_code.tex'
          document.body.appendChild(a)
          a.click()
          a.remove()
          URL.revokeObjectURL(url)
          toast.info('未找到可下载的PDF，已下载 .tex 源文件作为替代。')
          return
        }

        toast.info('当前没有可下载的内容')
      } catch (err) {
        console.error('下载PDF失败', err)
        if (err.status === 401 || err.isAuthError) {
          return
        }
        toast.error('下载PDF失败，请稍后重试')
      }
    }

    // 重新编译：将编辑后的 TikZ 代码提交后端编译，并刷新预览
    const recompileTikZ = async () => {
      if (!tikzCode.value || !String(tikzCode.value).trim()) {
        toast.info('TikZ代码为空，无法编译')
        return
      }

      isRecompiling.value = true
      try {
        let resp
        if (currentTaskId.value) {
          // 已有任务：走 recompile
          resp = await sketchAPI.recompileTask(
            currentTaskId.value,
            { tikz_code: tikzCode.value },
            { noRedirectOn401: true }
          )
        } else {
          // 示例模板/纯 TikZ：先创建 template 任务并编译
          resp = await sketchAPI.createTemplateTask(
            {
              title: '示例模板',
              description: graphDescription.value || '',
              tikz_code: tikzCode.value
            },
            { noRedirectOn401: true }
          )
          if (resp && resp.task_id) {
            currentTaskId.value = resp.task_id
          }
        }

        lastResult.value = resp
        if (resp && resp.tikz_code) {
          tikzCode.value = resp.tikz_code
        }
        // 强制清空后再设置新值，确保 Vue 响应式触发 DOM 重建
        exampleImage.value = null
        if (resp && resp.preview_url) {
          // 等待 DOM 更新后再设置新图片，确保 img 元素被重新创建
          await nextTick()
          // 使用带时间戳的 URL 强制绕过浏览器缓存
          const newUrl = applyPreviewUrl(resp.preview_url, { cacheBust: true })
          exampleImage.value = newUrl
        }

        if (resp && resp.status === 'failed') {
          toast.error(`编译失败: ${resp.compile_error_message || resp.message || '未知错误'}`)
        } else {
          toast.success(currentTaskId.value ? '编译完成' : '编译完成')
        }
      } catch (err) {
        console.error('编译失败', err)
        if (err && (err.status === 401 || err.isAuthError)) {
          return
        }
        toast.error(`编译失败: ${err.message || '未知错误'}`)
      } finally {
        isRecompiling.value = false
      }
    }

    const openReworkDialog = () => {
      if (!canRework.value) {
        toast.info('当前没有可反馈并重新绘制的任务或TikZ代码')
        return
      }
      const status = lastResult.value?.status
      const hasError = !!lastResult.value?.compile_error_type || status === 'failed'
      
      // 设置返工类型
      reworkForm.value.reason_type = hasError ? 'compile_error' : 'layout_issue'
      
      // 如果有编译错误，自动填充错误信息到补充说明
      if (hasError && lastResult.value) {
        const errorParts = []
        if (lastResult.value.compile_error_type) {
          errorParts.push(`错误类型: ${lastResult.value.compile_error_type}`)
        }
        if (lastResult.value.compile_error_message) {
          errorParts.push(`错误信息: ${lastResult.value.compile_error_message}`)
        }
        if (lastResult.value.compile_error_line_hint) {
          errorParts.push(`位置提示: ${lastResult.value.compile_error_line_hint}`)
        }
        if (lastResult.value.failed_reason && !lastResult.value.compile_error_message) {
          errorParts.push(`失败原因: ${lastResult.value.failed_reason}`)
        }
        reworkForm.value.reason_text = errorParts.length > 0 
          ? `请修复以下编译错误:\n${errorParts.join('\n')}`
          : ''
      } else {
        reworkForm.value.reason_text = ''
      }
      
      reworkForm.value.allow_major_changes = false
      reworkForm.value.auto_analyze_diff = true
      reworkForm.value.max_rework_attempts = lastResult.value?.rework_max_attempts || null
      isTikzCodeExpanded.value = false
      showReworkDialog.value = true
    }

    const submitRework = async () => {
      if (!currentTaskId.value) {
        toast.info('未找到可反馈并重新绘制的任务')
        return
      }

      try {
        const ok = await ensureAnyApiKeyConfiguredOrPrompt()
        if (!ok) return
      } catch (e) {
        if (e && (e.status === 401 || e.isAuthError)) {
          return
        }
      }

      isReworking.value = true
      try {
        const payload = {
          reason_type: reworkForm.value.reason_type || null,
          reason_text: reworkForm.value.reason_text || null,
          allow_major_changes: !!reworkForm.value.allow_major_changes,
          max_rework_attempts: reworkForm.value.max_rework_attempts || null,
          model_name: reworkForm.value.model_name || null, // 新增模型选择
        }
        const resp = await sketchAPI.reworkTask(currentTaskId.value, payload, { noRedirectOn401: true })
        showReworkDialog.value = false
        currentTaskId.value = resp.task_id
        generationProgress.value = '返工任务已提交...'
        const displayModel = reworkForm.value.model_name || selectedModel.value
        startPolling(resp.task_id, '返工', displayModel)
      } catch (error) {
        console.error('返工提交失败:', error)
        if (error.status === 401 || error.isAuthError) {
          return
        }
        const msg = String(error.message || '')
        const isMissingApiKey =
          (error.status === 400 || !error.status) &&
          (msg.includes('未配置 OpenAI API Key') || msg.includes('未配置 Claude API Key') || msg.includes('未配置') && msg.includes('API Key'))

        if (isMissingApiKey) {
          const ok = await confirmDialog('当前账号尚未配置在线模型 API Key，是否现在去设置？', {
            title: '未配置 API Key',
            confirmText: '去设置',
            cancelText: '取消'
          })
          if (ok) {
            router.push('/settings')
          }
          return
        }

        toast.error(`反馈并重新绘制失败: ${error.message || '未知错误'}`)
      } finally {
        isReworking.value = false
      }
    }

    const closeReworkDialog = () => {
      showReworkDialog.value = false
    }

    const loadAvailableModels = async () => {
      try {
        const models = await sketchAPI.getAvailableModels()
        availableModels.value = Array.isArray(models) ? models : []
        if (availableModels.value.length > 0) {
          const exists = availableModels.value.some(m => m.model_name === selectedModel.value)
          if (!exists) selectedModel.value = availableModels.value[0].model_name
        } else {
          selectedModel.value = ''
        }
      } catch (e) {
        console.error('加载可用模型失败:', e)
        availableModels.value = []
        selectedModel.value = ''
      }
    }

    
    // 生命周期
    onMounted(() => {
      loadAvailableModels()
      // 根据路由设置激活的菜单
      const path = route.path
      if (path.includes('sketches')) activeMenu.value = 'sketches'
      else if (path.includes('examples')) activeMenu.value = 'examples'
      else activeMenu.value = 'home'

      // 检查是否有从绘图页面上传的草图
      const paintedSketchData = sessionStorage.getItem('paintedSketch')
      if (paintedSketchData) {
        try {
          const sketchData = JSON.parse(paintedSketchData)
          sketchImage.value = sketchData.dataUrl
          
          // 将 base64 转换为 File 对象
          const base64Data = sketchData.dataUrl.split(',')[1]
          const byteString = atob(base64Data)
          const arrayBuffer = new ArrayBuffer(byteString.length)
          const uint8Array = new Uint8Array(arrayBuffer)
          for (let i = 0; i < byteString.length; i++) {
            uint8Array[i] = byteString.charCodeAt(i)
          }
          const blob = new Blob([uint8Array], { type: 'image/png' })
          sketchFile.value = new File([blob], 'painted_sketch.png', { type: 'image/png' })
          
          console.log('[HomePage] 从绘图页面加载草图成功')
          toast.info('请输入描述后点击生成')
          // 清除 sessionStorage
          sessionStorage.removeItem('paintedSketch')
        } catch (err) {
          console.error('[HomePage] 解析草图数据失败:', err)
        }
      }

      // 检查是否有从 示例库 页面加载的模板
      const loadedExampleTemplate = sessionStorage.getItem('loadedExampleTemplate')
      if (loadedExampleTemplate) {
        try {
          const tpl = JSON.parse(loadedExampleTemplate)
          console.log('[HomePage] 从示例库加载模板:', tpl)
          graphDescription.value = tpl.description || ''
          tikzCode.value = tpl.tikzCode || ''
          activeTab.value = 'tikz'
          // 模板不绑定到已有任务/草图，仅作为起点
          currentTaskId.value = null
          currentLoadedSketchId.value = null
          toast.info('已载入示例模板，可直接生成或复制代码')
        } catch (err) {
          console.error('[HomePage] 解析示例模板失败:', err)
        } finally {
          sessionStorage.removeItem('loadedExampleTemplate')
        }
      }

      // 检查是否有从 我的草图 页面加载的草图详情
      const loadedSketchDetail = sessionStorage.getItem('loadedSketchDetail')
      if (loadedSketchDetail) {
        try {
          const detail = JSON.parse(loadedSketchDetail)
          console.log('[HomePage] 从我的草图加载详情:', detail)
          
          // 加载图片 - 需要转换相对路径为完整URL
          if (detail.imageUrl) {
            sketchImage.value = applyPreviewUrl(detail.imageUrl)
            graphDescription.value = detail.description || ''
            
            // 标记这是一个已保存的草图，保存时不作为新草图处理
            currentLoadedSketchId.value = detail.id
            console.log('[HomePage] 加载已保存的草图:', detail.id, '图片URL:', sketchImage.value)
          }
          
          toast.info('草图已加载，可继续编辑描述或直接生成')
          // 清除 sessionStorage
          sessionStorage.removeItem('loadedSketchDetail')
        } catch (err) {
          console.error('[HomePage] 解析草图详情失败:', err)
        }
      }

      // 如果路由包含 taskId（来自 我的草图 的查看/编辑），则加载对应任务
      const q = route.query
      console.log(`[HomePage onMounted] route.query:`, q)
      if (q && q.taskId) {
        console.log(`[HomePage onMounted] 检测到 taskId: ${q.taskId}, action: ${q.action}`)
        loadTask(q.taskId, q.action)
      }

    })

    // 监听路由query变化（用户在 我的草图 点击查看/编辑时触发）
    watch(() => route.query, (newQ) => {
      console.log(`[HomePage watch route.query] 新的query:`, newQ)
      if (newQ && newQ.taskId) {
        console.log(`[HomePage watch] 检测到 taskId 变化: ${newQ.taskId}`)
        loadTask(newQ.taskId, newQ.action)
      }
    })

    return {
      fileInput,
      sketchImage,
      graphDescription,
      activeTab,
      activeMenu,
      tikzCode,
      exampleImage,
      isGenerating,
      isRecompiling,
      selectedModel,
      availableModels,
      selectedModelInfo,
      generationProgress,
      isFlipFromHome,
      isFlipFromSketches,
      isFlipFromExamples,
      isFlipFromExcalidraw,
      canRework,
      canRecompile,
      triggerFileInput,
      handleFileUpload,
      importSketch,
      saveSketch,
      updateDescription,
      switchTab,
      saveSketchWithDescription,
      generateTikZ,
      copyCode,
      recompileTikZ,
      downloadPDF,
      loadTask,
      showReworkDialog,
      reworkForm,
      openReworkDialog,
      submitRework,
      closeReworkDialog,
      lastResult,
      isReworking,
      rightSidebar,
      isApiKeyError,
      isModelProviderError,
      getApiKeyErrorMessage,
      // 新增的反馈弹窗相关
      hasCompileError,
      reworkTextPlaceholder,
      isTikzCodeExpanded,
      toggleTikzCodeExpand,
      // 图片加载错误处理
      handleExampleImageError,
    }
  }
}
</script>

<style scoped>
/* 基础公共样式：清除默认样式 + 设置通用样式 */
/* 字体灰色：rgba(141, 143, 145, 1)   主题蓝色：#bddbf1   hover蓝色：rgb(142, 187, 233)*/
* {
  margin: 0;
  padding: 0;
  box-sizing: border-box;
}

li {
  list-style: none;
}

body {
  font: 14px/1.5 "Microsoft Yahei", "Hiragino Sans GB", "Heiti SC", "WenQuanYi Micro Hei", sans-serif;
  color: #333;
}

a {
  color: #333;
  text-decoration: none;
}

/* 通用容器样式（统一底层风格） */
.common-container {
  background-color: #fff;
  border: 2px solid #e2e2e2;
  border-radius: 10px;
  box-shadow: 0 2px 4px rgba(0,0,0,0.05);
}

.wrapper {
  display: flex;
  margin: 0 auto;
  max-width: 1600px;
  position: relative;
  width: 100%;
  padding: 0 20px;;
}


/* 主体布局调整 */
.home-page {
  display: flex;
  flex-direction: column;
  box-sizing: border-box;
  overflow: hidden;
  width: 100%;
  min-height: calc(100vh - 80px);
}

.bd {
  display: flex;
  width: 100%;
  box-sizing: border-box;
  overflow: auto;
  gap: 10px;
}

.bd .left {
  flex: 1;
  display: flex;
  overflow: auto;
  box-sizing: border-box;
  min-height: 0;
  max-width: 100%;
}

.bd .lleft {
  flex: 0 0 45%;
  display: flex;
  flex-direction: column;
  gap: 10px;
  height: auto;
  margin-top: 10px;
  min-height: 500px;
}

/* 左侧草图区：自适应高度 */
.bd .lleft .top {
  margin: 0 10px;
  padding: 15px;
  display: flex;
  flex-direction: column;
  min-height: 200px;
  max-height: calc(100% - 100px);
}

.bd .lleft .top h4 {
  display: block;
  height: 40px;
  font-size: 18px;
  line-height: 40px;
  margin: 0 0 15px 0;
  border-bottom: 1px solid #e2e2e2;
  color: rgba(141, 143, 145, 1);
}

.sketch-area {
  position: relative;
  width: 100%;
  max-width: 450px;
  height: 220px;
  margin: 0 auto 15px;
  border: 2px dashed #e2e2e2;
  border-radius: 8px;
  cursor: pointer;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  overflow: hidden;
  background-color: #f9f9f9;
}

.sketch-area:hover {
  border-color: rgba(141, 143, 145, 1);
  background-color: #f0f7ff;
}

.upload-prompt {
  text-align: center;
  color: #666;
}

.upload-prompt .iconfont {
  font-size: 48px;
  color: #c9bfbf;
  margin-bottom: 10px;
}

.sketch-preview {
  max-width: 100%;
  max-height: 100%;
  object-fit: contain;
}

.transparent-input {
  position: absolute;
  top: 0;
  left: 0;
  width: 100%;
  height: 100%;
  opacity: 0;
  cursor: pointer;
}

.bd .lleft .top ul {
  display: flex;
  gap: 10px;
  padding: 0;
  margin: 0;
}

.bd .lleft .top li {
  flex: 1;
  margin: 0;
}

.bd .lleft .top button {
  width: 100%;
  height: 40px;
  border: none;
  border-radius: 5px;
  background-color: #bddbf1;
  color: rgba(141, 143, 145, 1);
  font-size: 16px;
  cursor: pointer;
  transition: background-color 0.3s;
}

.bd .lleft .top button:hover {
  background-color: rgb(142, 187, 233)
}

/* 代码区操作按钮（复用导入/保存的样式） */
.bd .lright .action-buttons {
  display: flex;
  gap: 10px;
  padding: 0;
  margin: 10px 0 0 0;
}

.bd .lright .action-buttons li {
  flex: 1;
  margin: 0;
}

.bd .lright .action-buttons button {
  width: 100%;
  height: 40px;
  border: none;
  border-radius: 5px;
  background-color: #bddbf1;
  color: rgba(141, 143, 145, 1);
  font-size: 16px;
  cursor: pointer;
  transition: background-color 0.3s;
}

.bd .lright .action-buttons button:hover {
  background-color: rgb(142, 187, 233);
}

.code-action button:disabled {
  color : #9ea6af;
  cursor: not-allowed;
}

.compile-errors {
  margin-top: 10px;
  padding: 15px;
  border: 1px solid #e2e2e2;
  background: #fafafa;
  border-radius: 8px;
  color: #333;
}

.compile-errors h5 {
  margin-bottom: 12px;
  font-size: 16px;
  font-weight: 600;
  color: #333;
}

.error-section {
  padding: 12px;
  border-radius: 6px;
  margin-top: 8px;
}

.error-section.api-key-error {
  background: #fff3cd;
  border: 1px solid #ffc107;
}

.error-section.compile-error {
  background: #fff6f6;
  border: 1px solid #f0c4c4;
}

.error-section.system-error {
  background: #fff3cd;
  border: 1px solid #ffc107;
}

.error-section.general-error {
  background: #f8d7da;
  border: 1px solid #f5c6cb;
}

.error-title {
  font-weight: 600;
  font-size: 14px;
  margin-bottom: 8px;
  color: #333;
}

.error-type,
.error-message,
.error-hint {
  margin: 6px 0;
  font-size: 13px;
  line-height: 1.5;
  color: #555;
}

.error-message {
  color: #721c24;
}

.btn-fix {
  display: inline-block;
  margin-top: 10px;
  padding: 6px 14px;
  background: #007bff;
  color: white;
  border-radius: 4px;
  font-size: 13px;
  text-decoration: none;
  transition: background 0.2s;
}

.btn-fix:hover {
  background: #0056b3;
  color: white;
}

/* 图形描述区：自适应高度 */
.bd .lleft .buttom {
  height: 300px;
  margin: 0 10px;
  padding: 15px;
  display: flex;
  flex-direction: column;
  min-height: 0;
}

.bd .lleft .buttom h4 {
  display: block;
  height: 40px;
  font-size: 18px;
  line-height: 40px;
  margin: 0 0 10px 0;
  border-bottom: 1px solid #e2e2e2;
  color: rgba(141, 143, 145, 1);
}

.bd .lleft .buttom p {
  display: block;
  margin: 0 0 8px 0;
  color: #666;
  font-size: 14px;
  line-height: 1.4;
}

/* 描述框：固定高度，禁止溢出，添加滚动 */
.bd .lleft .buttom textarea {
  flex: none; /* 取消弹性伸缩 */
  height: 140px; /* 精确高度，适配父容器 */
  width: 100%;
  margin: 0;
  border: 2px solid #e2e2e2;
  border-radius: 8px;
  outline: none;
  padding: 10px;
  font-size: 14px;
  resize: none; /* 禁止调整大小，避免溢出 */
  font-family: inherit;
  overflow-y: auto; /* 内容过多时显示垂直滚动条 */
  transition: border-color 0.3s;
}

.bd .lleft .buttom textarea:focus {
  border-color: rgba(141, 143, 145, 1);
  box-shadow: 0 0 0 2px rgba(31, 103, 238, 0.1);
}

/* 右侧代码区 */
.bd .lright {
  flex: 0 0 55%;
  display: flex;
  flex-direction: column;
  gap: 10px;
  min-height: 400px;
  padding: 0 10px;
  margin-top: 10px;
  overflow: visible;
  max-height: calc(100vh - 100px);
  background-color: #fff;
}

.bd .lright .top {
  height: 40px;
  border-bottom: 2px solid #e2e2e2;
}

.bd .lright .top ul {
  display: flex;
  flex-wrap: wrap;
  gap: 5px;
}

.bd .lright .top ul li a {
  display: block;
  min-width: 80px;
  width: auto;
  padding: 0 15px;
  text-align: center;
  line-height: 40px;
  border-radius: 8px 8px 0 0;
  font-size: clamp(14px, 1.5vw, 16px);
  background-color: #f5f5f5;
  color: #666;
  cursor: pointer;
  border: none;
  text-decoration: none;
  white-space: nowrap;
}

.bd .lright .top ul li a:hover,
.bd .lright .top ul li a.active {
  background-color: #fff;
  border-left: 2px solid #e2e2e2;
  border-top: 2px solid #e2e2e2;
  color: #666;
  margin-bottom: -2px;
}

.modal-backdrop {
  position: fixed;
  inset: 0;
  background: rgba(0,0,0,0.45);
  display: flex;
  align-items: center;
  justify-content: center;
  z-index: 2000;
  padding: 20px;
}

.modal {
  width: 95%;
  max-width: 420px;
  background: #fff;
  border-radius: 12px;
  padding: 20px;
  box-shadow: 0 12px 40px rgba(0,0,0,0.2);
  max-height: 90vh;
  overflow-y: auto;
}

.modal h3 {
  margin-bottom: 12px;
  font-size: clamp(16px, 2vw, 18px);
}

.modal .field {
  display: flex;
  flex-direction: column;
  margin-bottom: 12px;
  gap: 6px;
}

.modal .field span {
  font-size: clamp(12px, 1.5vw, 14px);
  color: #555;
}

.modal select,
.modal textarea,
.modal input[type="number"] {
  width: 100%;
  padding: 8px 10px;
  border: 1px solid #ddd;
  border-radius: 6px;
  font-size: clamp(14px, 1.5vw, 16px);
}

.modal textarea {
  min-height: 90px;
  resize: vertical;
}

.checkbox-field {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-bottom: 12px;
  font-size: 14px;
}

.modal .hint {
  background: #fff6f6;
  border: 1px solid #f0c4c4;
  border-radius: 6px;
  padding: 8px 10px;
  color: #b30000;
  margin-bottom: 12px;
  font-size: 13px;
}

.modal-actions {
  display: flex;
  justify-content: flex-end;
  gap: 10px;
}

.modal-actions button {
  min-width: 100px;
  height: 36px;
  border: none;
  border-radius: 6px;
  background: #1f67ee;
  color: #fff;
  cursor: pointer;
}

.modal-actions button.ghost {
  background: #f0f0f0;
  color: #444;
}

.modal-actions button:disabled {
  opacity: 0.6;
  cursor: not-allowed;
}

/* ========== 反馈弹窗增强样式 ========== */
.rework-modal {
  width: 680px;
  max-width: 95vw;
  max-height: 90vh;
  overflow-y: auto;
  padding: 0;
}

.rework-modal .modal-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 16px 20px;
  border-bottom: 1px solid #eee;
  background: #f8f9fa;
  border-radius: 12px 12px 0 0;
}

.rework-modal .modal-header h3 {
  margin: 0;
  font-size: 18px;
  color: #333;
}

.rework-modal .close-btn {
  background: none;
  border: none;
  font-size: 24px;
  color: #999;
  cursor: pointer;
  padding: 0 8px;
  line-height: 1;
}

.rework-modal .close-btn:hover {
  color: #333;
}

/* 图片对比区域 */
.image-compare-section {
  padding: 16px 20px;
  background: #f0f7ff;
  border-bottom: 1px solid #e0e8f0;
}

.compare-title {
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 14px;
  color: #1f67ee;
  margin-bottom: 12px;
  font-weight: 500;
}

.image-compare-grid {
  display: flex;
  align-items: center;
  gap: 12px;
}

.compare-item {
  flex: 1;
  text-align: center;
}

.compare-label {
  font-size: 12px;
  color: #666;
  margin-bottom: 8px;
  font-weight: 500;
}

.compare-image-wrapper {
  background: #fff;
  border: 2px solid #e0e8f0;
  border-radius: 8px;
  padding: 8px;
  min-height: 120px;
  display: flex;
  align-items: center;
  justify-content: center;
}

.compare-image-wrapper img {
  max-width: 100%;
  max-height: 150px;
  object-fit: contain;
  border-radius: 4px;
}

.compare-image-wrapper .no-image {
  color: #999;
  font-size: 13px;
}

.compare-arrow {
  font-size: 24px;
  color: #1f67ee;
  flex-shrink: 0;
}

/* 编译错误提示区域 */
.error-hint-section {
  margin: 16px 20px;
  background: #fff6f6;
  border: 1px solid #f0c4c4;
  border-radius: 8px;
  overflow: hidden;
}

.error-hint-header {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 10px 14px;
  background: #ffeaea;
  font-size: 13px;
  color: #c53030;
  font-weight: 500;
}

.error-hint-content {
  padding: 10px 14px;
  font-size: 12px;
  color: #b30000;
  line-height: 1.6;
}

.error-hint-content p {
  margin: 0 0 4px 0;
}

.error-hint-content strong {
  color: #8b0000;
}

/* TikZ代码折叠区域 */
.tikz-code-section {
  margin: 0 20px 16px;
  border: 1px solid #e0e0e0;
  border-radius: 8px;
  overflow: hidden;
}

.tikz-code-header {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 10px 14px;
  background: #f5f5f5;
  cursor: pointer;
  font-size: 13px;
  color: #555;
  user-select: none;
}

.tikz-code-header:hover {
  background: #eaeaea;
}

.expand-icon {
  margin-left: auto;
  font-size: 10px;
}

.tikz-code-content {
  max-height: 200px;
  overflow: auto;
  background: #1e1e1e;
  padding: 12px;
}

.tikz-code-content pre {
  margin: 0;
  font-family: 'Consolas', 'Monaco', monospace;
  font-size: 12px;
  color: #d4d4d4;
  white-space: pre-wrap;
  word-break: break-all;
  line-height: 1.5;
}

/* 反馈表单区域 */
.rework-form {
  padding: 16px 20px;
}

.rework-form .field {
  display: flex;
  flex-direction: column;
  margin-bottom: 14px;
  gap: 6px;
}

.rework-form .field span {
  font-size: 13px;
  color: #555;
  font-weight: 500;
}

.rework-form select,
.rework-form textarea,
.rework-form input[type="number"] {
  width: 100%;
  padding: 10px 12px;
  border: 1px solid #ddd;
  border-radius: 6px;
  font-size: 14px;
  transition: border-color 0.2s;
}

.rework-form select:focus,
.rework-form textarea:focus,
.rework-form input[type="number"]:focus {
  outline: none;
  border-color: #1f67ee;
  box-shadow: 0 0 0 2px rgba(31, 103, 238, 0.1);
}

.rework-form textarea {
  min-height: 80px;
  resize: vertical;
  font-family: inherit;
}

.checkbox-group {
  display: flex;
  flex-wrap: wrap;
  gap: 16px;
  margin-bottom: 14px;
}

.rework-form .checkbox-field {
  display: flex;
  align-items: center;
  gap: 6px;
  margin-bottom: 0;
  font-size: 13px;
  cursor: pointer;
}

.rework-form .checkbox-field input[type="checkbox"] {
  width: 16px;
  height: 16px;
  cursor: pointer;
}

.rework-form .checkbox-field span {
  font-weight: normal;
}

.optional-field {
  padding-top: 8px;
  border-top: 1px dashed #e0e0e0;
}

/* 弹窗底部按钮 */
.rework-modal .modal-actions {
  padding: 16px 20px;
  border-top: 1px solid #eee;
  background: #f8f9fa;
  border-radius: 0 0 12px 12px;
}

.rework-modal .modal-actions button.primary {
  min-width: 180px;
  background: linear-gradient(135deg, #1f67ee, #4d8cf7);
}

.rework-modal .modal-actions button.primary:hover:not(:disabled) {
  background: linear-gradient(135deg, #1a5ad9, #3f7ce8);
}

.bd .lright .content {
  flex: 1;
  margin: 0;
  padding: 15px;
  display: flex;
  flex-direction: column;
  min-height: 100px;
  overflow: auto;
  max-height: calc(100% - 120px);
  flex-basis: 0;
}

.bd .lright .content h4 {
  display: block;
  padding: 0 0 10px 0;
  margin: 0 0 15px 0;
  font-size: 18px;
  border-bottom: 1px solid #e2e2e2;
  color: rgba(141, 143, 145, 1);
}

.bd .lright .content .tikz,
.bd .lright .content .example-image {
  flex: 1;
  margin: 0;
  padding: 15px;
  border-radius: 8px;
  overflow: auto;
  max-width: 100%;
  box-sizing: border-box;
  word-break: break-all;
}

.bd .lright .content .tikz {
  background-color: #010624;
  color: #fff;
}

.bd .lright .content .example-image {
  background-color: #f6f8fb;
  color: #333;
  border: 1px solid #e2e2e2;
}

.bd .lright .content .tikz pre {
  white-space: pre-wrap;
  word-wrap: break-word;
  font-family: 'Courier New', monospace;
  font-size: 14px;
  line-height: 1.5;
  color: #f8f8f2;
  background-color: #010624;
}

.bd .lright .content .tikz .tikz-editor {
  width: 100%;
  height: 100%;
  border: none;
  outline: none;
  resize: none;
  background: transparent;
  color: #f8f8f2;
  font-family: 'Courier New', monospace;
  font-size: 14px;
  line-height: 1.5;
  white-space: pre;
}

.empty-state {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  height: 100%;
  color: #e2e2e2;
}

.empty-state .iconfont {
  font-size: 48px;
  margin-bottom: 10px;
}

.image-container {
  display: flex;
  justify-content: center;
  align-items: center;
  height: 100%;
  width: 100%;
  overflow: hidden;
}

.image-container img {
  max-width: 100%;
  max-height: 100%;
  width: auto;
  height: auto;
  border-radius: 5px;
  border: 1px solid #d3d7dd;
  object-fit: contain;
}

.button-container {
  margin: 0 10px;
  padding: 15px;
  display: flex;
  justify-content: center;
  align-items: center;
  background-color: #ffffff;
  border-radius: 8px;
}

.button-container button {
  width: 100%;
  max-width: 400px;
  height: 50px;
  background-color: #bddbf1;
  color: rgba(141, 143, 145, 1);
  border: none;
  border-radius: 8px;
  font-size: 16px;
  font-weight: 600;
  cursor: pointer;
  transition: all 0.3s ease;
}

.button-container button:hover:not(:disabled) {
  background-color: rgb(142, 187, 233);
  color: rgba(141, 143, 145, 1);
  transform: translateY(-2px);
  box-shadow: 0 4px 12px rgba(31, 103, 238, 0.3);
}

.button-container button:disabled {
  background-color: #9ea6af;
  cursor: not-allowed;
  color: white;
  transform: none;
  box-shadow: none;
}

.button-container .rework-button {
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  color: white;
}

.button-container .rework-button:hover:not(:disabled) {
  background: linear-gradient(135deg, #5568d3 0%, #63408a 100%);
  color: white;
}

.button-container .rework-button:disabled {
  background: #9ea6af;
  color: white;
}

.model-selector-container {
  margin: 0;
  padding: 15px;
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 10px;
  background-color: #fff;
  border-radius: 0;
  border-top: 1px solid #e2e2e2;
  flex-shrink: 0;
}

.model-description {
  flex-basis: 100%;
  font-size: 12px;
  color: #666;
  line-height: 1.4;
}

.model-selector-container label {
  font-size: 14px;
  font-weight: 600;
  color: #2c3e50;
}

.model-select {
  flex: 1;
  max-width: 300px;
  height: 40px;
  padding: 8px 12px;
  border: 2px solid #e2e2e2;
  border-radius: 8px;
  font-size: 14px;
  background-color: #fff;
  color: #2c3e50;
  cursor: pointer;
  transition: border-color 0.3s;
}

.model-select:focus {
  outline: none;
  border-color: #1f67ee;
  box-shadow: 0 0 0 2px rgba(31, 103, 238, 0.1);
}

.model-select:hover {
  border-color: #1f67ee;
}

/* 右侧边栏 */
.bd .right {
  width: 200px;
  background-color: #bddbf1;
  box-shadow: 0 2px 8px rgba(0,0,0,0.15);
  display: flex;
  flex-direction: column;
  overflow: hidden;
}

.bd .right .top {
  height: 120px;
  display: flex;
  flex-direction: column;
  align-items: center;
  padding-top: 15px;
  background-color: #bddbf1;
}

.bd .right .logo {
  height: 40px;
  width: 200px;
  font-size: 0;
  color: rgba(141, 143, 145, 1);
  background: url(./logo2.png) no-repeat center center;
  background-size: 50%;
  margin-top: 10px;
  margin-bottom: 5px;
}

.bd .right h3 {
  color: rgba(141, 143, 145, 1);
  text-align: center;
  font-weight: 500;
  font-size: 18px;
}

.bd .right .content {
  color: rgba(141, 143, 145, 1);
  text-align: center;
  font-size: 12px;
}

.bd .right .bottom {
  flex: 1;
  padding: 10px 0;
}

.bd .right .bottom ul {
  display: flex;
  flex-direction: column;
}

.bd .right .bottom li {
  height: 60px;
  position: relative;
  transform-style: preserve-3d;
  transition: all 0.5s;
}

.bd .right .bottom li .back,
.bd .right .bottom li .front {
  display: block;
  width: 200px;
  height: 60px;
  line-height: 60px;
  display: flex;
  align-items: center;
  padding-left: 20px;
  position: absolute;
}

.bd .right .bottom li .front {
  background-color: #d8d8d8;
  transform: rotateY(-90deg) translateZ(100px);
}

.bd .right .bottom li .back {
  background-color: #bddbf1;
  transform:  translateZ(100px);
}

.bd .right .bottom li  i {
  flex: 1;
}

.bd .right .bottom li  .ico {
  transform: rotate(180deg);
  font-size: 13px;
}

.bd .right .bottom li span {
  font-size: 18px;
  color: rgba(141, 143, 145, 1);
  display: inline-block;
  margin-right: 15px;
}

.bd .right .bottom li i {
  font-style: normal;
  color: rgba(141, 143, 145, 1);
  font-size: 16px;
}

.bd .right .bottom li.active,
.bd .right .bottom li:hover {
  /* background-color: rgba(255,255,255,0.2); */
  transform: rotateY(90deg);
}

/* 从 HomePage 跳转过来时，第一个 li 的翻转动画 */
.bd .right .bottom li.flip-from-home {
  animation: flipFromHome 0.5s ease-out;
}

/* 从 SketchesPage 跳转过来时，第二个 li 的翻转动画 */
.bd .right .bottom li.flip-from-sketches {
  animation: flipFromSketches 0.5s ease-out;
}

/* 从 ExamplesPage 跳转过来时，第三个 li 的翻转动画 */
.bd .right .bottom li.flip-from-examples {
  animation: flipFromExamples 0.5s ease-out;
}

@keyframes flipFromHome {
  0% {
    transform: rotateY(90deg);
  }
  100% {
    transform: rotateY(0);
  }
}

@keyframes flipFromSketches {
  0% {
    transform: rotateY(90deg);
  }
  100% {
    transform: rotateY(0);
  }
}

@keyframes flipFromExamples {
  0% {
    transform: rotateY(90deg);
  }
  100% {
    transform: rotateY(0);
  }
}

/* 响应式设计 */
@media (max-width: 1200px) {
  .wrapper {
    flex-direction: column;
  }
  
  .bd {
    flex-direction: column;
  }
  
  .bd .left {
    flex-direction: column;
    height: auto;
    margin-right: 0;
    margin-bottom: 10px;
  }
  
  .bd .lleft {
    flex: 1;
    width: 100%;
  }
  
  .bd .lleft .top,
  .bd .lleft .buttom {
    height: auto; /* 响应式下自动高度 */
    margin-bottom: 10px;
  }
  
  .bd .lleft .buttom textarea {
    height: 120px;
  }
  
  .bd .right {
    width: 100%;
    height: auto;
  }
  
  .header .logo {
    min-width: auto;
    padding-left: 20px;
    background-size: 20%;
  }
}

@media (max-width: 768px) {
  .header .wrapper {
    flex-direction: column;
    height: auto;
    padding: 10px;
  }
  
  .header .logo {
    height: 60px;
    line-height: 60px;
    padding-left: 20px;
    background-size: 15%;
    min-width: auto;
    width: 100%;
    justify-content: center;
  }
  
  .header .user {
    margin-top: 10px;
    margin-right: 0;
  }
  
  .sketch-area {
    width: 100%;
    max-width: none;
    height: 200px;
  }
  
  .bd .lleft,
  .bd .lright {
    flex: 1;
    width: 100%;
  }
  
  .modal {
    width: 100%;
    max-width: 95%;
    padding: 15px;
  }
}

@media (max-width: 480px) {
  .wrapper {
    padding: 0 10px;
  }
  
  .bd .lleft .top ul li button,
  .bd .lleft .button-container button,
  .bd .lright .top ul li button {
    font-size: 14px;
    padding: 8px 12px;
  }
  
  .bd .lleft .top h4,
  .bd .lleft .buttom h4,
  .bd .lright .content h4 {
    font-size: 16px;
  }
  
  .modal h3 {
    font-size: 16px;
  }
  
  .modal .field span {
    font-size: 12px;
  }
}

/* 支持高缩放级别 (300%-500%) */
@media (min-width: 320px) and (max-width: 640px) {
  body {
    font-size: 14px;
  }
  
  .wrapper {
    padding: 0 5px;
  }
  
  .bd {
    gap: 5px;
  }
  
  .bd .lleft .top,
  .bd .lleft .buttom,
  .bd .lright .content {
    padding: 10px;
  }
  
  button {
    min-height: 36px;
    padding: 8px;
  }
  
  input,
  textarea,
  select {
    font-size: 16px !important;
    padding: 8px;
  }
}
</style>