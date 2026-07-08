<template>
  <div class="sketches-page">
    <!-- 主体内容 -->
    <div class="bd">
      <div class="wrapper">
      <div class="content-area">
          <div class="content-header">
            <h1>{{ isAdmin ? 'My Sketch' : '我的草图' }}</h1>
            <div class="header-controls">
              <div class="view-toggle">
                <button 
                  :class="{ active: viewMode === 'grouped' }" 
                  @click="viewMode = 'grouped'"
                  title="按任务链分组"
                >
                  <span>📁</span> 分组视图
                </button>
                <button 
                  :class="{ active: viewMode === 'list' }" 
                  @click="viewMode = 'list'"
                  title="平铺显示"
                >
                  <span>📋</span> 列表视图
                </button>
              </div>
              <div class="search-bar">
                <input type="text" :placeholder="isAdmin ? 'Search sketch...' : '搜索草图...'" v-model="searchQuery">
                <button class="search-btn"><span class="iconfont icon-sousuo"></span></button>
              </div>
            </div>
          </div>
          
          <!-- 分组视图：按任务链分组 -->
          <div v-if="viewMode === 'grouped'" class="task-groups">
            <div 
              v-for="group in groupedTasks" 
              :key="group.rootId" 
              class="task-group"
              :class="{ expanded: expandedGroups[group.rootId] }"
            >
              <!-- 任务组头部 -->
              <div class="group-header" @click="toggleGroup(group.rootId)">
                <div class="group-main-preview">
                  <img v-if="group.latestPreview" :src="group.latestPreview" alt="最新预览" />
                  <div v-else class="no-preview">📄</div>
                </div>
                <div class="group-info">
                  <h3>
                    {{ group.title }}
                  </h3>
                  <p class="group-description">{{ group.description }}</p>
                  <div class="group-meta">
                    <span v-if="group.hasSketch" class="sketch-badge">
                      草图
                    </span>
                    <span v-if="group.hasGeneratedTasks" class="generation-badge">
                      {{ group.taskChainCount }} 个生成链
                    </span>
                    <span v-if="group.reworkCount > 0" class="rework-count-badge">
                      {{ group.reworkCount }} 次重绘
                    </span>
                    <span class="status-badge" :class="group.latestStatus">
                      {{ getStatusText(group.latestStatus) }}
                    </span>
                    <span class="model-badge" v-if="group.modelName">
                      {{ group.modelName }}
                    </span>
                    <span class="date-badge">
                      {{ group.latestDate }}
                    </span>
                  </div>
                </div>
                <div class="group-actions">
                  <button class="btn-primary" @click.stop="viewLatestVersion(group)">
                    查看最新版
                  </button>
                  <button class="btn-expand" @click.stop="toggleGroup(group.rootId)">
                    {{ expandedGroups[group.rootId] ? '收起' : '展开历史' }}
                    <span>{{ expandedGroups[group.rootId] ? '▲' : '▼' }}</span>
                  </button>
                  <button class="btn-delete-group" @click.stop="deleteGroup(group)">
                    删除全部
                  </button>
                </div>
              </div>
              
              <!-- 版本时间线（展开时显示） -->
              <div v-if="expandedGroups[group.rootId]" class="version-timeline">
                <div 
                  v-for="(version, vIndex) in group.versions" 
                  :key="version.id" 
                  class="version-item"
                  :class="{ 
                    'is-sketch': version.is_sketch,
                    'is-root': !version.is_rework && !version.is_sketch,
                    'is-latest': vIndex === group.versions.length - 1
                  }"
                >
                  <div class="version-connector">
                    <div class="connector-line" v-if="vIndex > 0"></div>
                    <div class="version-dot" :class="version.status"></div>
                  </div>
                  <div class="version-preview">
                    <img v-if="version.previewUrl" :src="version.previewUrl" alt="版本预览" />
                    <div v-else class="no-preview-small">📄</div>
                  </div>
                  <div class="version-info">
                    <div class="version-header">
                      <span class="version-label">
                        {{ getVersionLabel(version, vIndex, group) }}
                      </span>
                      <span class="version-status" :class="version.status">
                        {{ getStatusText(version.status) }}
                      </span>
                    </div>
                    <div class="version-detail">
                      <span v-if="version.rework_reason_type" class="reason-tag">
                        返工原因：{{ getReasonText(version.rework_reason_type) }}
                      </span>
                      <span class="version-date">{{ version.date }}</span>
                    </div>
                  </div>
                  <div class="version-actions">
                    <button class="btn-view-small" @click="viewSketch(version)">查看</button>
                    <button class="btn-delete-small" @click="deleteSketch(version)">删除</button>
                  </div>
                </div>
              </div>
            </div>
          </div>

          <!-- 列表视图：传统平铺 -->
          <div v-else class="sketches-grid">
            <div class="sketch-card" v-for="(sketch, index) in filteredSketches" :key="index">
              <div class="sketch-preview">
                <div class="sketch-image" :class="{ 'has-img': !!sketch.previewUrl }">
                  <img v-if="sketch.previewUrl" :src="sketch.previewUrl" alt="草图预览">
                  <span v-else>草图预览 {{ index + 1 }}</span>
                </div>
                <div class="sketch-date">{{ sketch.date }}</div>
                <div v-if="sketch.is_rework" class="rework-badge">
                  v{{ (sketch.rework_attempt_index || 0) + 1 }}
                </div>
              </div>
              <div class="sketch-info">
                <h3>{{ sketch.title }}</h3>
                <p>{{ sketch.description }}</p>
                <div class="sketch-tags">
                  <span class="tag" v-for="(tag, tagIndex) in sketch.tags" :key="tagIndex">{{ tag }}</span>
                </div>
              </div>
              <div class="sketch-actions">
                <button class="btn-view" @click="viewSketch(sketch)">查看</button>
                <button class="btn-rename" @click="renameSketch(sketch)">重命名</button>
                <button class="btn-delete" @click="deleteSketch(sketch)">删除</button>
              </div>
            </div>
          </div>
          
          <div class="empty-state" v-if="!loading && filteredSketches.length === 0">
            <span class="iconfont icon-wujieguo"></span>
            <p>暂无草图，快去首页创建吧！</p>
            <router-link to="/" class="btn-create">创建新草图</router-link>
          </div>
          
          <div class="loading-state" v-if="loading">
            <p>加载中...</p>
          </div>
        </div>
        
        <!-- 右侧：侧边栏（已提取为组件） -->
        <RightSidebar
          :active-menu="activeMenu"
          :is-flip-from-home="isFlipFromHome"
          :is-flip-from-sketches="isFlipFromSketches"
          :is-flip-from-examples="isFlipFromExamples"
          :is-flip-from-excalidraw="isFlipFromExcalidraw"
          :title="isAdmin ? 'My Sketch' : '我的草图'"
          :content="isAdmin ? 'Sketch Management' : '草图管理'"
        />
      </div>
    </div>
  </div>
</template>

<script>
import { ref, computed, onMounted, reactive } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { useNavigationStore, useAuthStore } from '@/store'
import { sketchAPI } from '@/utils/api'
import RightSidebar from '@/components/common/RightSidebar.vue'
import { toast } from '@/utils/toast'
import { confirmDialog, promptDialog } from '@/utils/dialog'

export default {
  name: 'SketchesPage',
  components: { RightSidebar },
  setup() {
    const navigationStore = useNavigationStore()
    const authStore = useAuthStore()
    const sketches = ref([])
    const searchQuery = ref('')
    const loading = ref(false)
    const route = useRoute()
    const viewMode = ref('grouped') // 'grouped' 或 'list'
    const expandedGroups = reactive({}) // 展开状态

    const isAdmin = computed(() => authStore.currentUser?.role === 'admin')

    // 工具函数：转换预览URL
    const toPreviewUrl = (url) => {
      if (!url) return null
      const normalized = url.replace(/^https?:\/\/localhost:8000/, '')
      if (normalized.startsWith('http://') || normalized.startsWith('https://')) return normalized
      const apiBase = process.env.VUE_APP_API_BASE_URL || '/api/v1'
      const host = apiBase.startsWith('http') ? apiBase.replace(/\/api\/v1\/?$/, '') : window.location.origin
      return `${host}${normalized}`
    }

    // 计算属性：过滤后的草图列表
    const filteredSketches = computed(() => {
      if (!searchQuery.value.trim()) {
        return sketches.value
      }
      const query = searchQuery.value.toLowerCase()
      return sketches.value.filter(sketch => 
        sketch.id.toString().includes(query) ||
        (sketch.title && sketch.title.toLowerCase().includes(query)) ||
        (sketch.status && sketch.status.toLowerCase().includes(query)) ||
        (sketch.model_name && sketch.model_name.toLowerCase().includes(query))
      )
    })

    // 计算属性：按任务链分组的任务
    const groupedTasks = computed(() => {
      const allItems = filteredSketches.value
      
      // 分离草图和生成任务
      const sketchItems = allItems.filter(item => item.is_sketch)
      const taskItems = allItems.filter(item => !item.is_sketch)
      
      // 构建任务索引
      const taskMap = new Map()
      taskItems.forEach(item => taskMap.set(item.id, item))

      // 找到根任务（首次生成，没有 rework_from_task_id）并建立父子关系
      const rootTasks = new Set()
      const childToRoot = new Map()

      taskItems.forEach(item => {
        if (!item.is_rework || !item.rework_from_task_id) {
          // 首次生成任务是根
          rootTasks.add(item.id)
        } else {
          // 向上追溯找到根任务
          let current = item
          let visited = new Set([item.id])
          while (current.rework_from_task_id && taskMap.has(current.rework_from_task_id)) {
            if (visited.has(current.rework_from_task_id)) break
            visited.add(current.rework_from_task_id)
            current = taskMap.get(current.rework_from_task_id)
          }
          childToRoot.set(item.id, current.id)
          rootTasks.add(current.id)
        }
      })

      // 构建生成链（每个首次生成 + 其所有重新生成版本）
      const taskChains = []
      rootTasks.forEach(rootId => {
        const rootTask = taskMap.get(rootId)
        if (!rootTask) return

        // 收集该链的所有版本
        const chainVersions = [rootTask]
        taskItems.forEach(item => {
          if (item.id !== rootId && childToRoot.get(item.id) === rootId) {
            chainVersions.push(item)
          }
        })
        chainVersions.sort((a, b) => new Date(a.created_at) - new Date(b.created_at))

        taskChains.push({
          rootId,
          rootTask,
          versions: chainVersions,
          sketchId: rootTask.sketch_id
        })
      })

      // 按sketch_id分组
      const sketchGroups = new Map() // sketch_id -> { sketch, chains }
      const chainsWithoutSketch = []

      // 初始化草图分组
      sketchItems.forEach(sketch => {
        sketchGroups.set(sketch.sketch_id, {
          sketch: sketch,
          chains: []
        })
      })

      // 将生成链分配到对应的草图分组
      taskChains.forEach(chain => {
        if (chain.sketchId && sketchGroups.has(chain.sketchId)) {
          sketchGroups.get(chain.sketchId).chains.push(chain)
        } else if (chain.sketchId) {
          // 有sketch_id但草图不在列表中（可能被删除了）
          if (!sketchGroups.has(chain.sketchId)) {
            sketchGroups.set(chain.sketchId, {
              sketch: null,
              chains: []
            })
          }
          sketchGroups.get(chain.sketchId).chains.push(chain)
        } else {
          chainsWithoutSketch.push(chain)
        }
      })

      // 创建最终的分组结构
      const groups = []

      // 处理草图系列分组
      sketchGroups.forEach((groupData, sketchId) => {
        const { sketch, chains } = groupData
        
        // 收集所有版本（草图 + 所有生成链的所有版本）
        const allVersions = []
        if (sketch) {
          allVersions.push(sketch)
        }
        chains.forEach(chain => {
          allVersions.push(...chain.versions)
        })
        
        if (allVersions.length === 0) return
        
        // 按创建时间排序
        allVersions.sort((a, b) => new Date(a.created_at) - new Date(b.created_at))
        
        const latestVersion = allVersions[allVersions.length - 1]
        const hasGeneratedTasks = chains.length > 0
        
        // 计算重新生成次数（所有链中的重新生成版本总数）
        const reworkCount = chains.reduce((sum, chain) => 
          sum + chain.versions.filter(v => v.is_rework).length, 0)

        groups.push({
          rootId: `sketch_${sketchId}`,
          sketchId: sketchId,
          title: sketch?.title || `草图 #${sketchId}`,
          description: hasGeneratedTasks 
            ? (chains.length === 1 
                ? `已生成${reworkCount > 0 ? ` (含 ${reworkCount} 次重绘)` : ''}`
                : `${chains.length} 次生成`)
            : '尚未生成',
          modelName: hasGeneratedTasks ? latestVersion.model_name : null,
          latestStatus: latestVersion.status || 'saved',
          latestDate: latestVersion.date,
          latestPreview: latestVersion.previewUrl || sketch?.previewUrl,
          originalImage: sketch?.previewUrl,
          versions: allVersions,
          latestVersion: latestVersion,
          isSketchBased: true,
          hasSketch: !!sketch,
          hasGeneratedTasks: hasGeneratedTasks,
          taskChainCount: chains.length,
          reworkCount: reworkCount
        })
      })

      // 处理没有关联草图的独立任务链
      chainsWithoutSketch.forEach(chain => {
        const latestVersion = chain.versions[chain.versions.length - 1]
        const reworkCount = chain.versions.filter(v => v.is_rework).length

        groups.push({
          rootId: chain.rootId,
          title: chain.rootTask.title || `任务 #${chain.rootId}`,
          description: reworkCount > 0 
            ? `${reworkCount} 次重新生成`
            : (chain.rootTask.description || latestVersion.model_name || '生成任务'),
          modelName: latestVersion.model_name,
          latestStatus: latestVersion.status,
          latestDate: latestVersion.date,
          latestPreview: latestVersion.previewUrl,
          originalImage: chain.rootTask.original_image_url,
          versions: chain.versions,
          latestVersion: latestVersion,
          isSketchBased: false,
          hasSketch: false,
          hasGeneratedTasks: true,
          taskChainCount: 1,
          reworkCount: reworkCount
        })
      })

      // 按最新版本的创建时间降序排序
      groups.sort((a, b) => {
        const dateA = new Date(a.latestVersion.created_at)
        const dateB = new Date(b.latestVersion.created_at)
        return dateB - dateA
      })

      return groups
    })
    
    const activeMenu = computed(() => {
      const currentPath = route.path
      if (currentPath === '/') return 'home'
      if (currentPath === '/sketches') return 'sketches'
      if (currentPath === '/examples') return 'examples'
      return ''
    })
    
    // 判断是否从 HomePage 跳转过来
    const isFlipFromHome = computed(() => navigationStore.previousPageName === 'Home')
    
    // 判断是否从 SketchesPage 跳转过来
    const isFlipFromSketches = computed(() => navigationStore.previousPageName === 'Sketches')
    
    // 判断是否从 ExamplesPage 跳转过来
    const isFlipFromExamples = computed(() => navigationStore.previousPageName === 'Examples')

    // 判断是否从 Home 页面跳转到 Excalidraw
    const isFlipFromExcalidraw = computed(() => navigationStore.previousPageName === 'Painting')

    // 辅助函数：获取状态文本
    const getStatusText = (status) => {
      const statusMap = {
        'queued': '排队中',
        'processing': '生成中',
        'success': '成功',
        'completed': '成功',
        'succeeded': '成功',
        'failed': '失败',
        'error': '失败',
        'timeout': '超时',
        'saved': '已保存'
      }
      return statusMap[status] || status
    }

    // 辅助函数：获取返工原因文本
    const getReasonText = (reason) => {
      const reasonMap = {
        'compile_error': '编译错误',
        'layout_issue': '布局问题',
        'style_tuning': '风格微调',
        'missing_elements': '缺失元素',
        'other': '其他原因'
      }
      return reasonMap[reason] || reason
    }

    // 辅助函数：获取版本标签
    const getVersionLabel = (version, vIndex, group) => {
      if (version.is_sketch) {
        return '原始草图'
      }
      
      // 计算这是第几个生成任务
      let generationIndex = 0
      for (let i = 0; i <= vIndex; i++) {
        if (!group.versions[i].is_sketch) {
          generationIndex++
        }
      }

      const getGenerationIndexByTaskId = (taskId) => {
        if (!taskId) return null
        const idx = group.versions.findIndex(v => !v.is_sketch && v.id === taskId)
        if (idx === -1) return null
        let gi = 0
        for (let i = 0; i <= idx; i++) {
          if (!group.versions[i].is_sketch) {
            gi++
          }
        }
        return gi
      }
      
      if (version.is_rework) {
        const fromIndex = getGenerationIndexByTaskId(version.rework_from_task_id)
        // (vX) 表示由 vX 产生；找不到父任务时不展示括号
        return `v${generationIndex} 重新生成${fromIndex ? ` (v${fromIndex})` : ''}`
      } else {
        return `v${generationIndex} 首次生成`
      }
    }

    // 切换分组展开状态
    const toggleGroup = (groupId) => {
      expandedGroups[groupId] = !expandedGroups[groupId]
    }

    // 查看最新版本
    const viewLatestVersion = (group) => {
      viewSketch(group.latestVersion)
    }
    
    // 加载任务列表
    const loadTasks = async () => {
      loading.value = true
      try {
        console.log('开始加载草图列表...')
        // 首先尝试加载草图列表（手绘和上传的）
        let sketchList = []
        try {
          sketchList = await sketchAPI.getSketchList()
          console.log('草图列表加载成功:', sketchList)
        } catch (err) {
          console.warn('草图列表加载失败:', err)
        }

        // 然后加载生成任务列表
        const tasks = await sketchAPI.getTaskList()
        console.log('生成任务列表加载成功:', tasks)

        // 合并草图和生成任务
        const allItems = []
        
        // 添加手绘/上传的草图
        if (sketchList && sketchList.length > 0) {
          allItems.push(...sketchList.map(sketch => {
            // 简短命名：优先用name，否则用 草图#ID
            const shortName = sketch.name && sketch.name.length <= 15 
              ? sketch.name 
              : `草图 #${sketch.id}`
            return {
              id: sketch.id,
              title: shortName,
              description: sketch.upload_method === 'draw' ? '手绘' : '上传',
              date: new Date(sketch.created_at).toLocaleDateString('zh-CN'),
              tags: [sketch.upload_method === 'draw' ? '手绘' : '上传'],
              status: 'saved',
              model_name: null,
              created_at: sketch.created_at,
              completed_at: null,
              previewUrl: toPreviewUrl(sketch.file_url),
              original_image_url: sketch.file_url,
              is_sketch: true,
              is_rework: false,
              rework_from_task_id: null,
              rework_attempt_index: null,
              rework_reason_type: null,
              sketch_id: sketch.id // 草图的sketch_id指向自己，用于分组
            }
          }))
        }

        // 添加生成任务（包含新的任务链字段）
        const taskItems = tasks.map(task => {
          // 列表命名：统一用“草图 #<sketch_id>”作为前缀，再在下方按时间线编号 v1/v2...
          // 这样列表里能直接看出“属于哪个草图”。
          let taskTitle = `任务 #${task.id}`
          if (task.sketch_id) {
            taskTitle = `草图 #${task.sketch_id}`
          }
          return {
            id: task.id,
            title: taskTitle,
            description: task.model_name || '生成任务',
            date: new Date(task.created_at).toLocaleDateString('zh-CN'),
            tags: [task.status, task.model_name || 'Unknown'].filter(Boolean),
            status: task.status,
            model_name: task.model_name,
            created_at: task.created_at,
            completed_at: task.completed_at,
            previewUrl: toPreviewUrl(task.preview_url || task.original_image_url),
            original_image_url: task.original_image_url,
            is_sketch: false,
            // 任务链追踪字段
            is_rework: task.is_rework || false,
            rework_from_task_id: task.rework_from_task_id,
            rework_attempt_index: task.rework_attempt_index,
            rework_reason_type: task.rework_reason_type,
            sketch_id: task.sketch_id // 关联的草图ID
          }
        })

        // 统一给列表任务生成版本号：同一草图下按创建时间排序 -> v1/v2/...；重绘任务追加 (vX) 表示由哪个版本产生。
        const tasksBySketchId = new Map()
        for (const t of taskItems) {
          const sid = t.sketch_id
          if (!sid) continue
          if (!tasksBySketchId.has(sid)) tasksBySketchId.set(sid, [])
          tasksBySketchId.get(sid).push(t)
        }
        const taskIdToV = new Map()
        for (const [sid, list] of tasksBySketchId.entries()) {
          list.sort((a, b) => new Date(a.created_at) - new Date(b.created_at))
          let v = 0
          for (const t of list) {
            v += 1
            taskIdToV.set(t.id, v)
          }
        }
        for (const t of taskItems) {
          const vNum = taskIdToV.get(t.id)
          if (!vNum) continue
          const base = t.sketch_id ? `草图 #${t.sketch_id}` : (t.title || `任务 #${t.id}`)
          const fromV = t.is_rework ? taskIdToV.get(t.rework_from_task_id) : null
          t.title = `${base} v${vNum}${fromV ? ` (v${fromV})` : ''}`
        }

        allItems.push(...taskItems)

        // 按创建时间降序排序
        sketches.value = allItems.sort((a, b) => new Date(b.created_at) - new Date(a.created_at))
      } catch (error) {
        console.error('加载任务列表失败，详细错误:', error)
        if (error.status === 401 || error.isAuthError) {
          return
        }
        toast.error(`加载任务列表失败: ${error.message}`)
      } finally {
        loading.value = false
      }
    }
    
    // 方法
    const router = useRouter()

    const viewSketch = async (sketch) => {
      // 区分手绘草图和生成任务
      if (sketch.is_sketch) {
        // 手绘草图 - 加载详情到首页继续配置
        try {
          const detail = await sketchAPI.getSketchDetail(sketch.id)
          // 将草图信息存储到sessionStorage，传递到首页
          sessionStorage.setItem('loadedSketchDetail', JSON.stringify({
            id: detail.id,
            name: detail.name,
            imageUrl: detail.file_url,
            description: detail.description || '',
            uploadMethod: detail.upload_method
          }))
          router.push({ path: '/' })
        } catch (error) {
          console.error('加载草图详情失败:', error)
          toast.error('加载草图失败: ' + (error.message || '未知错误'))
        }
      } else {
        // 生成任务 - 跳转到首页加载任务详情
        router.push({ path: '/', query: { taskId: String(sketch.id), action: 'view' } })
      }
    }

    
    const deleteSketch = async (sketch) => {
      const isSketchItem = !!sketch?.is_sketch

      const ok = await confirmDialog(
        isSketchItem
          ? `确定要删除草图 #${sketch.id} 吗？这将删除草图文件（不删除关联的生成任务）。`
          : `确定要删除任务 #${sketch.id} 吗？这将删除所有关联的编译文件。`,
        {
          title: isSketchItem ? '删除草图' : '删除任务',
          confirmText: '删除',
          cancelText: '取消'
        }
      )
      if (!ok) return

      try {
        const result = isSketchItem
          ? await sketchAPI.deleteSketch(sketch.id)
          : await sketchAPI.deleteTask(sketch.id)

        if (result?.success) {
          // 从列表中移除
          const index = sketches.value.findIndex(s => s.id === sketch.id && !!s.is_sketch === isSketchItem)
          if (index !== -1) {
            sketches.value.splice(index, 1)
          }
          const label = isSketchItem ? '草图' : '任务'
          toast.success(`${label} #${sketch.id} 已删除${Number.isFinite(result.files_deleted) ? `，清理了 ${result.files_deleted} 个文件` : ''}`)
        }
      } catch (error) {
        console.error(isSketchItem ? '删除草图失败:' : '删除任务失败:', error)
        if (error.status === 401 || error.isAuthError) {
          return
        }
        // 容错：后端 404 通常表示该项已被删除（例如刚删过分组/级联删除/列表过期）。
        if (error?.status === 404) {
          try {
            const index = sketches.value.findIndex(s => s.id === sketch.id && !!s.is_sketch === isSketchItem)
            if (index !== -1) {
              sketches.value.splice(index, 1)
            }
          } catch (_) {}
          const label = isSketchItem ? '草图' : '任务'
          toast.success(`${label} #${sketch.id} 已不存在（可能已删除），已从列表移除`)
          return
        }
        toast.error(`删除失败: ${error.message}`)
      }
    }

    // 删除整个分组（草图 + 所有生成任务）
    const deleteGroup = async (group) => {
      const itemCount = group.versions.length
      const hasSketch = group.hasSketch
      const taskCount = group.versions.filter(v => !v.is_sketch).length
      
      let message = `确定要删除此分组吗？`
      if (hasSketch && taskCount > 0) {
        message = `确定要删除此分组吗？\n将删除 1 个草图和 ${taskCount} 个生成任务。`
      } else if (hasSketch) {
        message = `确定要删除此草图吗？`
      } else {
        message = `确定要删除此分组的 ${taskCount} 个任务吗？`
      }
      
      const ok = await confirmDialog(message, {
        title: '删除分组',
        confirmText: '全部删除',
        cancelText: '取消'
      })
      if (!ok) return

      try {
        // 优先走后端“一键删除分组”接口，保证删除彻底且避免前端多请求造成的误报。
        if (group.hasSketch && group.sketchId) {
          const resp = await sketchAPI.deleteSketchGroup(group.sketchId)
          if (resp && resp.success) {
            toast.success(
              `已删除分组：任务 ${resp.tasks_deleted} 个，任务文件 ${resp.task_files_deleted} 个，草图文件 ${resp.sketch_files_deleted} 个`
            )
            await loadTasks()
            return
          }
        }

        let deletedCount = 0
        let filesDeleted = 0
        const errors = []

        // 删除顺序：先删任务，再删草图。
        // 原因：sketch 删除可能触发 generation_tasks 的 DB 级联删除，随后再删任务会 404 造成“删除失败”误报。
        // 同时对版本去重，避免同一任务被重复加入 versions 时重复删除。
        const uniqueVersions = Array.from(
          new Map(group.versions.map(v => [`${v.is_sketch ? 'sketch' : 'task'}:${v.id}`, v])).values()
        )
        const versionsToDelete = uniqueVersions.slice().sort((a, b) => {
          if (a.is_sketch === b.is_sketch) return 0
          return a.is_sketch ? 1 : -1
        })

        // 删除所有版本（草图和任务）
        for (const version of versionsToDelete) {
          try {
            if (version.is_sketch) {
              // 删除草图
              await sketchAPI.deleteSketch(version.id)
            } else {
              // 删除生成任务
              const result = await sketchAPI.deleteTask(version.id)
              if (result.files_deleted) {
                filesDeleted += result.files_deleted
              }
            }
            deletedCount++
          } catch (err) {
            // 容错：如果后端返回 404，通常表示已被级联/重复删除，视为成功。
            const status = err?.status || err?.response?.status
            if (status === 404) {
              deletedCount++
            } else {
            console.error(`删除 ${version.is_sketch ? '草图' : '任务'} #${version.id} 失败:`, err)
            errors.push(`#${version.id}`)
              continue
            }
          }
          
          // 删除成功后从列表中移除
          try {
            const index = sketches.value.findIndex(s => s.id === version.id && s.is_sketch === version.is_sketch)
            if (index !== -1) {
              sketches.value.splice(index, 1)
            }
          } catch (err) {
            console.warn('从列表移除项失败:', err)
          }
        }

        if (errors.length === 0) {
          toast.success(`已删除 ${deletedCount} 项${filesDeleted > 0 ? `，清理了 ${filesDeleted} 个文件` : ''}`)
        } else {
          toast.error(`已删除 ${deletedCount} 项，${errors.length} 项删除失败: ${errors.join(', ')}`)
        }

        // 最后强制刷新一次，验证列表与后端一致，避免“看似删除但其实未删干净”。
        await loadTasks()
      } catch (error) {
        console.error('删除分组失败:', error)
        if (error.status === 401 || error.isAuthError) {
          return
        }
        toast.error(`删除失败: ${error.message}`)
      }
    }

    const renameSketch = async (sketch) => {
      const newName = await promptDialog(`请输入任务 #${sketch.id} 的新名称`, {
        title: '重命名',
        confirmText: '保存',
        cancelText: '取消',
        defaultValue: sketch.title,
        placeholder: '请输入名称'
      })
      if (!newName || !String(newName).trim()) return
      try {
        const resp = await sketchAPI.renameTask(sketch.id, newName.trim())
        if (resp && resp.success) {
          sketch.title = newName.trim()
          toast.success('重命名成功')
        }
      } catch (error) {
        console.error('重命名失败:', error)
        if (error.status === 401 || error.isAuthError) {
          return
        }
        toast.error(`重命名失败: ${error.message}`)
      }
    }
    
    // 生命周期
    onMounted(() => {
      loadTasks()
    })
    
    return {
      sketches,
      searchQuery,
      filteredSketches,
      activeMenu,
      isFlipFromHome,
      isFlipFromSketches,
      isFlipFromExamples,
      isFlipFromExcalidraw,
      loading,
      isAdmin,
      viewSketch,
      renameSketch,
      deleteSketch,
      // 新增的分组视图相关
      viewMode,
      expandedGroups,
      groupedTasks,
      toggleGroup,
      viewLatestVersion,
      deleteGroup,
      getStatusText,
      getReasonText,
      getVersionLabel
    }
  }
}
</script>

<style scoped>
/* 复用 HomePage 的基础样式 */
li{
     List-style :none;
      } 
.sketches-page {
  margin-top: 0;
  padding-top: 0;
}

.sketches-page .bd {
  margin-top: 0;
  padding-top: 0;
  min-height: calc(100vh - 60px);
}


.sketches-page .wrapper {
  display: flex;
  margin: 0 auto;
  max-width: 1600px;
  width: 100%;
  padding: 0 20px;
}


.sketches-page .bd {  display: flex;  width: 100%;margin-top: 0;}

.sketches-page .wrapper {
  display: flex;
}

.sketches-page .content-area { 
  flex: 1;
  padding: 20px ;
  margin-right: 10px;
}

.content-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 30px;
}

.content-header h1 {
  color: rgba(141, 143, 145, 1);
  font-size: 28px;
}

.search-bar {
  display: flex;
  gap: 10px;
}

.search-bar input {
  padding: 10px 15px;
  border: 2px solid #e2e2e2;
  border-radius: 5px;
  width: 300px;
  font-size: 16px;
}

.search-bar input:focus {
  outline: none;
  border-color: rgba(141, 143, 145, 1);
}

.search-btn {
  padding: 10px 20px;
  background-color: #bddbf1;
  color: rgba(141, 143, 145, 1);
  border: none;
  border-radius: 5px;
  cursor: pointer;
  font-size: 16px;
  font-weight: 400;
}

.search-btn .iconfont{
  font-size: 16px;
  color: rgba(141, 143, 145, 1);
}

.search-btn:hover {
  background-color: rgb(142, 187, 233);
}

.sketches-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(280px, 1fr));
  gap: 20px;
}

.sketch-card {
  background-color: white;
  border-radius: 10px;
  overflow: hidden;
  box-shadow: 0 4px 12px rgba(0,0,0,0.1);
  transition: transform 0.3s, box-shadow 0.3s;
}

.sketch-card:hover {
  transform: translateY(-5px);
  box-shadow: 0 8px 16px rgba(0,0,0,0.15);
}

.sketch-preview {
  height: 150px;
  background: linear-gradient(135deg, #f0f7ff, #e2e2e2);
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  position: relative;
}

.sketch-image {
  font-size: 18px;
  color: #bddbf1;
  font-weight: 600;
  display: flex;
  align-items: center;
  justify-content: center;
  width: 100%;
  height: 100%;
  overflow: hidden;
}

.sketch-image.has-img {
  padding: 0;
}

.sketch-image img {
  width: 100%;
  height: 100%;
  object-fit: cover;
}

.sketch-date {
  position: absolute;
  top: 10px;
  right: 10px;
  background-color: rgba(255,255,255,0.9);
  padding: 5px 10px;
  border-radius: 3px;
  font-size: 12px;
  color: #666;
}

.sketch-info {
  padding: 15px;
}

.sketch-info h3 {
  margin: 0 0 10px 0;
  color: #2c3e50;
  font-size: 18px;
}

.sketch-info p {
  margin: 0 0 15px 0;
  color: #666;
  font-size: 14px;
  line-height: 1.5;
}

.sketch-tags {
  display: flex;
  flex-wrap: wrap;
  gap: 5px;
}

.tag {
  background-color: #f0f7ff;
  color: #1f67ee;
  padding: 4px 10px;
  border-radius: 12px;
  font-size: 12px;
}

.sketch-actions {
  padding: 10px 15px;
  background-color: #f8f9fa;
  border-top: 1px solid #e2e2e2;
  display: flex;
  gap: 5px;
}
.btn-view, .btn-rename, .btn-delete {
  flex: 1;
  padding: 8px 0;
  border: none;
  border-radius: 4px;
  cursor: pointer;
  font-weight: 600;
  font-size: 14px;
}

.btn-view {
  background-color: #bddbf1;
  color: rgba(141, 143, 145, 1);
}

.btn-view:hover {
  background-color: rgb(142, 187, 233);
}

.btn-delete {
  background-color: #bddbf1;
  color: rgba(141, 143, 145, 1);
}

.btn-delete:hover {
  background-color: rgb(142, 187, 233);
}

.empty-state {
  text-align: center;
  padding: 60px 20px;
  background-color: white;
  border-radius: 10px;
  box-shadow: 0 4px 12px rgba(0,0,0,0.05);
}

.empty-state .iconfont {
  font-size: 60px;
  color: #e2e2e2;
  margin-bottom: 20px;
}

.empty-state p {
  font-size: 18px;
  color: #666;
  margin-bottom: 20px;
}

.btn-create {
  display: inline-block;
  padding: 12px 30px;
  background-color: #bddbf1;
  color: rgba(141, 143, 145, 1);
  text-decoration: none;
  border-radius: 5px;
  font-weight: 600;
}

.btn-create:hover {
  background-color: rgb(142, 187, 233);
}

/* 右侧边栏 */
.sketches-page .right {  width: 200px;
  background-color: #bddbf1;
  box-shadow: 0 2px 8px rgba(0,0,0,0.15);
  display: flex;
  flex-direction: column;
  overflow: hidden;
}

.sketches-page .right .top {  height: 120px;
  display: flex;
  flex-direction: column;
  align-items: center;
  padding-top: 15px;
  background-color: #bddbf1;
}

.sketches-page .right .logo {
  height: 40px;
  width: 200px;
  font-size: 0;
  color: rgba(141, 143, 145, 1);
  background: url(./logo2.png) no-repeat center center;
  background-size: 50%;
  margin-top: 10px;
  margin-bottom: 5px;
}

.sketches-page .right h3 {
  color: rgba(141, 143, 145, 1);
  text-align: center;
  font-weight: 500;
  font-size: 18px;
}

.sketches-page .right .content {
  color: rgba(141, 143, 145, 1);
  text-align: center;
  font-size: 12px;
}

.sketches-page .right .bottom {
  flex: 1;
  padding: 10px 0;
}

.sketches-page .right .bottom ul {
  display: flex;
  flex-direction: column;
}

.sketches-page .right .bottom li {
  height: 60px;
  position: relative;
  transform-style: preserve-3d;
  transition: all 0.5s;
}

.sketches-page .right .bottom li .back,
.sketches-page .right .bottom li .front {
  display: block;
  width: 200px;
  height: 60px;
  line-height: 60px;
  align-items: center;
  display: flex;
  padding-left: 20px;
  position: absolute;
  text-decoration: none;
  color: inherit;
}

.sketches-page .right .bottom li .front {
  background-color: #d8d8d8;
  transform: rotateY(-90deg) translateZ(100px);
}

.sketches-page .right .bottom li .back {
  background-color: #bddbf1;
  transform:  translateZ(100px);
}

.sketches-page .right .bottom li  i {
  flex: 1;
}

.sketches-page .right .bottom li  .ico {
  transform: rotate(180deg);
  font-size: 13px;
}

.sketches-page .right .bottom li span {
  font-size: 18px;
  color: rgba(141, 143, 145, 1);
  display: inline-block;
  margin-right: 15px;
}

.sketches-page .right .bottom li i {
  font-style: normal;
  color: rgba(141, 143, 145, 1);
  font-size: 16px;
}

.sketches-page .right .bottom .active,
.sketches-page .right .bottom li:hover {
  transform: rotateY(90deg);
}

/* 从 HomePage 跳转过来时，第一个 li 的翻转动画 */
.sketches-page .right .bottom li.flip-from-home {
  animation: flipFromHome 0.5s ease-out;
}

/* 从 SketchesPage 跳转过来时，第二个 li 的翻转动画 */
.sketches-page .right .bottom li.flip-from-sketches {
  animation: flipFromSketches 0.5s ease-out;
}

/* 从 ExamplesPage 跳转过来时，第三个 li 的翻转动画 */
.sketches-page .right .bottom li.flip-from-examples {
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
  .sketches-page .wrapper {
    flex-direction: column;
  }
  
  .sketches-page .right {
    width: 100%;
    margin-top: 20px;
  }
  
  .stats {
    flex-direction: row;
    justify-content: space-around;
  }

  .group-header {
    flex-direction: column;
    align-items: flex-start;
  }

  .group-actions {
    margin-top: 12px;
    width: 100%;
    justify-content: flex-start;
  }
}

@media (max-width: 768px) {
  .sketches-page .header .wrapper {
    flex-direction: column;
    height: auto;
    padding: 10px;
  }
  
  .sketches-page .header .logo {
    height: 60px;
    line-height: 60px;
    padding-left: 20px;
    min-width: auto;
    width: 100%;
    justify-content: center;
    margin-bottom: 10px;
  }
  
  .sketches-page .header .user {
    margin-top: 0;
    margin-right: 0;
  }
  
  .content-header {
    flex-direction: column;
    align-items: flex-start;
    gap: 15px;
  }

  .sketch-card {
    padding: 12px;
  }
  
  .sketch-card h3 {
    font-size: clamp(14px, 2.5vw, 16px);
  }
}

@media (max-width: 480px) {
  .content-header h1 {
    font-size: clamp(20px, 4vw, 24px);
  }
  
  .stats {
    flex-direction: column;
    gap: 12px;
  }
  
  .stat-item {
    width: 100%;
  }
  
  button {
    font-size: clamp(14px, 2vw, 16px);
    padding: 8px 12px;
  }
  
  input,
  textarea {
    font-size: 16px !important;
  }
}

/* 支持高缩放级别 */
@media (max-width: 640px) {
  .sketches-page {
    font-size: 14px;
  }
  
  .wrapper {
    padding: 0 10px;
  }
  
  .sketch-grid {
    grid-template-columns: 1fr;
    gap: 12px;
  }
  
  .sketch-card {
    min-height: auto;
  }

  .header-controls {
    flex-direction: column;
    width: 100%;
  }

  .view-toggle {
    width: 100%;
    justify-content: center;
  }
  
  .search-bar {
    width: 100%;
  }
  
  .search-bar input {
    width: 100%;
  }
  
  .sketches-grid {
    grid-template-columns: 1fr;
  }

  .version-item {
    flex-wrap: wrap;
  }

  .version-actions {
    width: 100%;
    margin-top: 8px;
    padding-left: 40px;
  }
}

/* ========== 头部控制区域样式 ========== */
.header-controls {
  display: flex;
  align-items: center;
  gap: 16px;
}

.view-toggle {
  display: flex;
  background: #f0f0f0;
  border-radius: 8px;
  overflow: hidden;
}

.view-toggle button {
  display: flex;
  align-items: center;
  gap: 6px;
  padding: 8px 16px;
  border: none;
  background: transparent;
  color: #666;
  cursor: pointer;
  font-size: 14px;
  transition: all 0.2s;
}

.view-toggle button.active {
  background: #1f67ee;
  color: white;
}

.view-toggle button:hover:not(.active) {
  background: #e0e0e0;
}

/* ========== 任务组样式 ========== */
.task-groups {
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.task-group {
  background: white;
  border-radius: 12px;
  box-shadow: 0 2px 8px rgba(0,0,0,0.08);
  overflow: hidden;
  transition: box-shadow 0.2s;
}

.task-group:hover {
  box-shadow: 0 4px 16px rgba(0,0,0,0.12);
}

.task-group.expanded {
  box-shadow: 0 4px 20px rgba(0,0,0,0.15);
}

/* 组头部 */
.group-header {
  display: flex;
  align-items: center;
  padding: 16px;
  cursor: pointer;
  gap: 16px;
  transition: background 0.2s;
}

.group-header:hover {
  background: #f8f9fa;
}

.group-main-preview {
  width: 80px;
  height: 80px;
  border-radius: 8px;
  overflow: hidden;
  background: linear-gradient(135deg, #f0f7ff, #e2e2e2);
  flex-shrink: 0;
}

.group-main-preview img {
  width: 100%;
  height: 100%;
  object-fit: cover;
}

.group-main-preview .no-preview {
  width: 100%;
  height: 100%;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 28px;
}

.group-info {
  flex: 1;
  min-width: 0;
}

.group-info h3 {
  margin: 0 0 4px 0;
  font-size: 16px;
  color: #333;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.group-description {
  margin: 0 0 8px 0;
  font-size: 13px;
  color: #666;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.group-meta {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  align-items: center;
}

.version-badge,
.status-badge,
.model-badge,
.date-badge {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  padding: 3px 8px;
  border-radius: 4px;
  font-size: 12px;
}

.version-badge {
  background: #e8f4ff;
  color: #1f67ee;
}

.version-badge .icon {
  font-size: 11px;
}

.status-badge {
  font-weight: 500;
}

.status-badge.success {
  background: #e8f8e8;
  color: #2e7d32;
}

.status-badge.failed {
  background: #ffebee;
  color: #c62828;
}

.status-badge.processing,
.status-badge.queued {
  background: #fff8e1;
  color: #f57c00;
}

.status-badge.saved {
  background: #f3e5f5;
  color: #7b1fa2;
}

.sketch-badge {
  background: #e0f7fa;
  color: #00796b;
  font-weight: 500;
}

.generation-badge {
  background: #fff3e0;
  color: #e65100;
  font-weight: 500;
}

.rework-count-badge {
  background: #e8f5e9;
  color: #2e7d32;
  font-weight: 500;
}

.sketch-icon {
  font-size: 14px;
  margin-right: 4px;
}

.model-badge {
  background: #f5f5f5;
  color: #666;
}

.date-badge {
  background: transparent;
  color: #999;
  padding-left: 0;
}

.group-actions {
  display: flex;
  gap: 8px;
  flex-shrink: 0;
}

.btn-primary {
  padding: 8px 16px;
  background: linear-gradient(135deg, #1f67ee, #4d8cf7);
  color: white;
  border: none;
  border-radius: 6px;
  cursor: pointer;
  font-size: 13px;
  transition: all 0.2s;
}

.btn-primary:hover {
  background: linear-gradient(135deg, #1a5ad9, #3f7ce8);
  transform: translateY(-1px);
}

.btn-expand {
  display: flex;
  align-items: center;
  gap: 4px;
  padding: 8px 12px;
  background: #f0f0f0;
  color: #666;
  border: none;
  border-radius: 6px;
  cursor: pointer;
  font-size: 13px;
  transition: all 0.2s;
}

.btn-expand:hover {
  background: #e0e0e0;
}

.btn-expand span {
  font-size: 10px;
}

.btn-delete-group {
  padding: 8px 12px;
  background: #fff;
  color: #e53935;
  border: 1px solid #ffcdd2;
  border-radius: 6px;
  cursor: pointer;
  font-size: 13px;
  transition: all 0.2s;
}

.btn-delete-group:hover {
  background: #ffebee;
  border-color: #e53935;
}

/* ========== 版本时间线样式 ========== */
.version-timeline {
  border-top: 1px solid #eee;
  padding: 16px;
  background: #fafafa;
}

.version-item {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 12px 0;
  position: relative;
}

.version-item:first-child {
  padding-top: 0;
}

.version-item:last-child {
  padding-bottom: 0;
}

.version-connector {
  display: flex;
  flex-direction: column;
  align-items: center;
  width: 20px;
  flex-shrink: 0;
  position: relative;
  align-self: stretch;
}

.connector-line {
  position: absolute;
  top: -12px;
  left: 50%;
  transform: translateX(-50%);
  width: 2px;
  height: 24px;
  background: #ddd;
}

.version-dot {
  width: 12px;
  height: 12px;
  border-radius: 50%;
  background: #ddd;
  border: 2px solid white;
  box-shadow: 0 0 0 2px #ddd;
  z-index: 1;
}

.version-dot.success {
  background: #4caf50;
  box-shadow: 0 0 0 2px #4caf50;
}

.version-dot.failed {
  background: #f44336;
  box-shadow: 0 0 0 2px #f44336;
}

.version-dot.processing,
.version-dot.queued {
  background: #ff9800;
  box-shadow: 0 0 0 2px #ff9800;
}

.version-preview {
  width: 60px;
  height: 60px;
  border-radius: 6px;
  overflow: hidden;
  background: white;
  border: 1px solid #e0e0e0;
  flex-shrink: 0;
}

.version-preview img {
  width: 100%;
  height: 100%;
  object-fit: cover;
}

.no-preview-small {
  width: 100%;
  height: 100%;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 20px;
  background: #f5f5f5;
}

.version-info {
  flex: 1;
  min-width: 0;
}

.version-header {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-bottom: 4px;
}

.version-label {
  font-size: 14px;
  font-weight: 500;
  color: #333;
}

.version-item.is-root .version-label {
  color: #1f67ee;
}

.version-item.is-latest .version-label {
  font-weight: 600;
}

.version-status {
  font-size: 11px;
  padding: 2px 6px;
  border-radius: 3px;
}

.version-status.success {
  background: #e8f8e8;
  color: #2e7d32;
}

.version-status.failed {
  background: #ffebee;
  color: #c62828;
}

.version-status.processing,
.version-status.queued {
  background: #fff8e1;
  color: #f57c00;
}

.version-detail {
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 12px;
  color: #999;
}

.reason-tag {
  background: #f0f0f0;
  padding: 2px 6px;
  border-radius: 3px;
  color: #666;
}

.version-actions {
  display: flex;
  gap: 6px;
  flex-shrink: 0;
}

.btn-view-small,
.btn-delete-small {
  padding: 6px 12px;
  border: none;
  border-radius: 4px;
  cursor: pointer;
  font-size: 12px;
  transition: all 0.2s;
}

.btn-view-small {
  background: #e8f4ff;
  color: #1f67ee;
}

.btn-view-small:hover {
  background: #d0e8ff;
}

.btn-delete-small {
  background: #ffebee;
  color: #c62828;
}

.btn-delete-small:hover {
  background: #ffcdd2;
}

/* ========== 列表视图中的版本标记 ========== */
.rework-badge {
  position: absolute;
  top: 10px;
  left: 10px;
  background: #1f67ee;
  color: white;
  padding: 2px 8px;
  border-radius: 4px;
  font-size: 11px;
  font-weight: 600;
}
</style>