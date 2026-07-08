<template>
  <div class="section-content">
    <div class="section-header">
      <h2>模型管理</h2>
      <button class="btn-primary" @click="openModelDialog()">
        <i class="iconfont icon-bianji"></i>
        添加模型
      </button>
    </div>

    <div class="models-list">
      <div v-if="models.length === 0" class="empty-state">
        <p>暂无模型配置</p>
      </div>
      <div v-else class="model-cards">
        <div
          v-for="model in models"
          :key="model.id"
          class="model-card"
          :class="{ disabled: model.status === 'disabled' }"
        >
          <div class="model-header">
            <h3>{{ model.display_name || model.model_name }}</h3>
            <div class="model-actions">
              <button
                class="btn-toggle"
                :class="model.status === 'enabled' ? 'enabled' : 'disabled'"
                @click="toggleModelStatus(model)"
              >
                {{ model.status === 'enabled' ? '已启用' : '已停用' }}
              </button>
              <button class="btn-icon" @click="openModelDialog(model)" title="编辑">
                <i class="iconfont icon-bianji"></i>
              </button>
              <button class="btn-icon" @click="openParametersDialog(model)" title="参数配置">
                <i class="iconfont icon-code_daima"></i>
              </button>
              <button class="btn-icon btn-danger" @click="deleteModel(model)" title="删除" aria-label="删除" type="button">
                <i class="iconfont icon-icon1" aria-hidden="true"></i>
                <span class="sr-only">删除</span>
              </button>
            </div>
          </div>
          <div class="model-info">
            <p><strong>提供方：</strong>{{ model.provider || inferProviderFromName(model.model_name) }}</p>
            <p v-if="model.display_name"><strong>展示名：</strong>{{ model.display_name }}</p>
            <p><strong>排序权重：</strong>{{ model.priority }}</p>
            <p><strong>创建时间：</strong>{{ formatDate(model.created_at) }}</p>
          </div>
        </div>
      </div>

      <div v-if="totalPages > 1" class="pager">
        <button class="btn-secondary btn-sm" type="button" :disabled="page <= 1" @click="page--">
          上一页
        </button>
        <span class="pager-text">第 {{ page }} / {{ totalPages }} 页（共 {{ total }} 条）</span>
        <button class="btn-secondary btn-sm" type="button" :disabled="page >= totalPages" @click="page++">
          下一页
        </button>
      </div>
    </div>

    <!-- 模型编辑对话框 -->
    <div v-if="showModelDialog" class="dialog-overlay" @click.self="closeModelDialog">
      <div class="dialog">
        <div class="dialog-header">
          <h3>{{ editingModel ? '编辑模型' : '添加模型' }}</h3>
          <button class="btn-close" @click="closeModelDialog">&times;</button>
        </div>
        <div class="dialog-body">
          <div class="form-group">
            <label>模型类型（提供方）</label>
            <select v-model="modelForm.provider">
              <option value="openai">OpenAI（GPT）</option>
              <option value="anthropic">Anthropic（Claude）</option>
              <option value="local">本地/自建</option>
            </select>
            <div class="form-hint">用于后端分发调用：openai=GPT；anthropic=Claude；local=本地（如 LLaVA）。</div>
          </div>
          <div class="form-group">
            <label>模型名称</label>
            <input v-model="modelForm.model_name" type="text" placeholder="例如：gpt-5.2 / gpt-5.1 / gpt-4o / llava-1.5-7b" />
            <div class="form-hint">模型调用名：必须与实际 API 调用时传入的 model 参数一致（例如 gpt-4o / claude-3-5-sonnet-20241022）。用户端下拉框显示的也是这个字段（除非填写“展示名”）。</div>
          </div>
          <div class="form-group">
            <label>展示名（可选）</label>
            <input v-model="modelForm.display_name" type="text" placeholder="例如：GPT-4o（推荐）" />
            <div class="form-hint">仅用于前端展示；调用时仍使用“模型名称”。</div>
          </div>
          <div class="form-group">
            <label>API地址</label>
            <input v-model="modelForm.api_url" type="text" placeholder="OpenAI: https://api.openai.com/v1 ；本地: http://localhost:8001" />
            <div class="form-hint">当前版本主要用于记录与管理；用户端是否可选取决于“状态”。</div>
          </div>
          <div class="form-group">
            <label>状态</label>
            <select v-model="modelForm.status">
              <option value="enabled">启用</option>
              <option value="disabled">停用</option>
            </select>
            <div class="form-hint">只有“启用”的模型才会出现在用户端下拉框中。</div>
          </div>
          <div class="form-group">
            <label>排序权重（1-10）</label>
            <input v-model.number="modelForm.priority" type="number" min="1" max="10" />
            <div class="form-hint">用于用户端下拉排序：数值越大越靠前（推荐模型可设更高）。</div>
          </div>
        </div>
        <div class="dialog-footer">
          <button class="btn-secondary" @click="closeModelDialog">取消</button>
          <button class="btn-primary" @click="saveModel">保存</button>
        </div>
      </div>
    </div>

    <!-- 参数配置对话框 -->
    <div v-if="showParametersDialog" class="dialog-overlay" @click.self="closeParametersDialog">
      <div class="dialog dialog-large">
        <div class="dialog-header">
          <h3>{{ currentModel?.model_name }} - 参数配置</h3>
          <button class="btn-close" @click="closeParametersDialog">&times;</button>
        </div>
        <div class="dialog-body">
          <div class="form-group">
            <label>max_tokens</label>
            <input v-model.number="paramsForm.max_tokens" :disabled="isLoadingParameters || isSavingParameters" type="number" min="1" step="1" placeholder="例如：2000" />
            <div class="form-hint">最大输出 token（常用：GPT）。</div>
          </div>
          <div class="form-group">
            <label>temperature</label>
            <input v-model.number="paramsForm.temperature" :disabled="isLoadingParameters || isSavingParameters" type="number" min="0" max="2" step="0.1" placeholder="0 ~ 2" />
            <div class="form-hint">采样温度（0~2）。</div>
          </div>
        </div>
        <div class="dialog-footer">
          <button class="btn-secondary" @click="closeParametersDialog">关闭</button>
          <button class="btn-primary" :disabled="isSavingParameters" @click="saveParameters">
            {{ isSavingParameters ? '保存中...' : '保存' }}
          </button>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { computed, onMounted, ref, watch } from 'vue'
import { adminAPI } from '@/utils/api'
import { toast } from '@/utils/toast'
import { confirmDialog } from '@/utils/dialog'

const models = ref([])
const total = ref(0)
const page = ref(1)
const pageSize = ref(20)

const totalPages = computed(() => Math.max(1, Math.ceil((total.value || 0) / pageSize.value)))

const showModelDialog = ref(false)
const showParametersDialog = ref(false)

const editingModel = ref(null)
const currentModel = ref(null)

const modelForm = ref({
  provider: 'openai',
  model_name: '',
  display_name: '',
  api_url: 'https://api.openai.com/v1',
  status: 'disabled',
  priority: 5
})

const inferProviderFromName = (name) => {
  const s = String(name || '').toLowerCase()
  if (s.includes('claude') || s.startsWith('anthropic-')) return 'anthropic'
  if (s.includes('llava')) return 'local'
  if (s.startsWith('gpt') || s.startsWith('openai-')) return 'openai'
  return 'local'
}

const parameters = ref([])
const paramsForm = ref({
  max_tokens: null,
  temperature: null
})

const parameterIdMap = ref({
  max_tokens: null,
  temperature: null
})

const isSavingParameters = ref(false)
const isLoadingParameters = ref(false)

const loadModels = async () => {
  try {
    const res = await adminAPI.getModelsPaged({ page: page.value, pageSize: pageSize.value })
    models.value = res.items
    total.value = res.total
  } catch (error) {
    console.error('加载模型列表失败:', error)
    toast.error('加载模型列表失败')
  }
}

watch([page, pageSize], async () => {
  // 防止越界
  if (page.value < 1) page.value = 1
  await loadModels()
})

const openModelDialog = async (model = null) => {
  editingModel.value = model
  if (model) {
    try {
      const detail = await adminAPI.getModelDetail(model.id)
      const provider = detail.provider || inferProviderFromName(detail.model_name)
      modelForm.value = {
        provider,
        model_name: detail.model_name,
        display_name: detail.display_name || '',
        api_url: detail.api_url || '',
        status: detail.status,
        priority: detail.priority
      }
    } catch (error) {
      console.error('加载模型详情失败:', error)
      toast.error('加载模型详情失败')
      return
    }
  } else {
    modelForm.value = {
      provider: 'openai',
      model_name: '',
      display_name: '',
      api_url: 'https://api.openai.com/v1',
      status: 'disabled',
      priority: 5
    }
  }
  showModelDialog.value = true
}

const closeModelDialog = () => {
  showModelDialog.value = false
  editingModel.value = null
}

const saveModel = async () => {
  try {
    if (!modelForm.value.model_name || !modelForm.value.api_url) {
      toast.error('请填写模型名称和API地址')
      return
    }

    const payload = { ...modelForm.value }

    if (editingModel.value) {
      await adminAPI.updateModel(editingModel.value.id, payload)
      toast.success('模型更新成功')
    } else {
      await adminAPI.createModel(payload)
      toast.success('模型创建成功')
    }

    closeModelDialog()
    await loadModels()
  } catch (error) {
    console.error('保存模型失败:', error)
    toast.error(error.message || '保存模型失败')
  }
}

const toggleModelStatus = async (model) => {
  try {
    const newStatus = model.status === 'enabled' ? 'disabled' : 'enabled'
    await adminAPI.toggleModelStatus(model.id, newStatus)
    toast.success(`模型已${newStatus === 'enabled' ? '启用' : '停用'}`)
    await loadModels()
  } catch (error) {
    console.error('切换模型状态失败:', error)
    toast.error('切换模型状态失败')
  }
}

const deleteModel = async (model) => {
  const ok = await confirmDialog(`确定要删除模型 "${model.model_name}" 吗？`, {
    title: '删除模型',
    confirmText: '删除',
    cancelText: '取消'
  })
  if (!ok) return

  try {
    await adminAPI.deleteModel(model.id)
    toast.success('模型删除成功')
    await loadModels()
  } catch (error) {
    console.error('删除模型失败:', error)
    toast.error('删除模型失败')
  }
}

const openParametersDialog = async (model) => {
  currentModel.value = model
  showParametersDialog.value = true
  isLoadingParameters.value = true
  try {
    // 同时取“模型配置表中的默认值”与“参数表中的覆盖值”
    const detail = await adminAPI.getModelDetail(model.id)
    await loadParameters(model.id, detail)
  } finally {
    isLoadingParameters.value = false
  }
}

const closeParametersDialog = () => {
  showParametersDialog.value = false
  currentModel.value = null
  parameters.value = []
  paramsForm.value = { max_tokens: null, temperature: null }
  parameterIdMap.value = { max_tokens: null, temperature: null }
}

const loadParameters = async (modelId, modelDetail = null) => {
  try {
    parameters.value = await adminAPI.getModelParameters(modelId)
    const map = {
      max_tokens: (modelDetail && modelDetail.max_tokens != null) ? modelDetail.max_tokens : null,
      temperature: (modelDetail && modelDetail.temperature != null) ? modelDetail.temperature : null
    }
    const ids = { max_tokens: null, temperature: null }
    for (const p of (parameters.value || [])) {
      const name = String(p?.parameter_name || '').toLowerCase()
      if (name === 'max_tokens') {
        map.max_tokens = p.parameter_value
        ids.max_tokens = p.id
      } else if (name === 'temperature') {
        map.temperature = p.parameter_value
        ids.temperature = p.id
      }
    }
    paramsForm.value = map
    parameterIdMap.value = ids
  } catch (error) {
    console.error('加载参数列表失败:', error)
    toast.error('加载参数列表失败')
  }
}

const saveParameters = async () => {
  if (!currentModel.value) return

  const modelId = currentModel.value.id
  const maxTokens = paramsForm.value.max_tokens
  const temperature = paramsForm.value.temperature

  const updates = []

  if (Number.isFinite(maxTokens) && maxTokens !== null) {
    const v = Math.floor(Number(maxTokens))
    if (v < 1) {
      toast.error('max_tokens 必须 >= 1')
      return
    }
    updates.push({
      key: 'max_tokens',
      id: parameterIdMap.value.max_tokens,
      create: {
        parameter_name: 'max_tokens',
        parameter_value: v,
        parameter_type: 'int',
        description: '最大输出 token',
        min_value: 1,
        max_value: null
      },
      update: {
        parameter_value: v,
        description: '最大输出 token',
        min_value: 1,
        max_value: null
      }
    })
  }

  if (Number.isFinite(temperature) && temperature !== null) {
    const v = Number(temperature)
    if (v < 0 || v > 2) {
      toast.error('temperature 必须在 0~2 之间')
      return
    }
    updates.push({
      key: 'temperature',
      id: parameterIdMap.value.temperature,
      create: {
        parameter_name: 'temperature',
        parameter_value: v,
        parameter_type: 'float',
        description: '采样温度（0~2）',
        min_value: 0,
        max_value: 2
      },
      update: {
        parameter_value: v,
        description: '采样温度（0~2）',
        min_value: 0,
        max_value: 2
      }
    })
  }

  if (!updates.length) {
    toast.info('未修改任何可保存的参数')
    return
  }

  isSavingParameters.value = true
  try {
    for (const item of updates) {
      if (item.id) {
        await adminAPI.updateModelParameter(modelId, item.id, item.update)
      } else {
        await adminAPI.createModelParameter(modelId, item.create)
      }
    }
    toast.success('参数保存成功')
    closeParametersDialog()
  } catch (error) {
    console.error('保存参数失败:', error)
    toast.error(error?.message || '保存参数失败')
  } finally {
    isSavingParameters.value = false
  }
}

const formatDate = (dateString) => {
  if (!dateString) return '-'
  const date = new Date(dateString)
  return date.toLocaleString('zh-CN', {
    year: 'numeric',
    month: '2-digit',
    day: '2-digit',
    hour: '2-digit',
    minute: '2-digit'
  })
}

onMounted(async () => {
  await loadModels()
})
</script>

<style scoped>
.section-content {
  background: white;
  border-radius: 8px;
  padding: 30px;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.1);
}

.section-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 30px;
}

.section-header h2 {
  margin: 0;
  font-size: 24px;
  color: #333;
}

.btn-primary,
.btn-secondary {
  padding: 10px 20px;
  border: none;
  border-radius: 6px;
  cursor: pointer;
  font-size: 14px;
  transition: all 0.3s;
  display: inline-flex;
  align-items: center;
  gap: 6px;
}

.btn-primary {
  background: #bddbf1;
  color: #333;
}

.btn-primary:hover {
  background: #8ebce3;
}

.btn-secondary {
  background: #e0e0e0;
  color: #666;
}

.btn-secondary:hover {
  background: #d0d0d0;
}

.btn-sm {
  padding: 6px 12px;
  font-size: 13px;
}

.btn-icon {
  background: none;
  border: none;
  cursor: pointer;
  padding: 6px;
  color: #666;
  transition: color 0.3s;
  display: inline-flex;
  align-items: center;
  gap: 4px;
}

.btn-icon:hover {
  color: #333;
}


.sr-only {
  position: absolute;
  width: 1px;
  height: 1px;
  padding: 0;
  margin: -1px;
  overflow: hidden;
  clip: rect(0, 0, 0, 0);
  white-space: nowrap;
  border: 0;
}

.btn-icon.btn-danger {
  color: #666;
}

.btn-icon.btn-danger:hover {
  color: #ff6b6b;
}



.btn-toggle {
  padding: 6px 12px;
  border: none;
  border-radius: 4px;
  cursor: pointer;
  font-size: 13px;
  transition: all 0.3s;
}

.btn-toggle.enabled {
  background: #4caf50;
  color: white;
}

.btn-toggle.disabled {
  background: #9e9e9e;
  color: white;
}

.model-cards {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(350px, 1fr));
  gap: 20px;
}

.model-card {
  background: #f9f9f9;
  border-radius: 8px;
  padding: 20px;
  border: 2px solid transparent;
  transition: all 0.3s;
}

.model-card:hover {
  border-color: #bddbf1;
}

.model-card.disabled .model-info {
  opacity: 0.6;
}

.model-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 15px;
}

.model-header h3 {
  margin: 0;
  font-size: 18px;
  color: #333;
}

.model-actions {
  display: flex;
  gap: 8px;
}

.model-info p {
  margin: 8px 0;
  font-size: 14px;
  color: #666;
}

.status-passed {
  color: #4caf50;
}

.status-failed {
  color: #ff6b6b;
}

.status-untested {
  color: #9e9e9e;
}

.dialog-overlay {
  position: fixed;
  top: 0;
  left: 0;
  right: 0;
  bottom: 0;
  background: rgba(0, 0, 0, 0.5);
  display: flex;
  align-items: center;
  justify-content: center;
  z-index: 1000;
}

.dialog {
  background: white;
  border-radius: 8px;
  width: 90%;
  max-width: 500px;
  max-height: 90vh;
  overflow: auto;
}

.dialog-large {
  max-width: 800px;
}

.dialog-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 20px;
  border-bottom: 1px solid #e0e0e0;
}

.dialog-header h3 {
  margin: 0;
  font-size: 20px;
  color: #333;
}

.btn-close {
  background: none;
  border: none;
  font-size: 28px;
  cursor: pointer;
  color: #999;
  line-height: 1;
}

.btn-close:hover {
  color: #333;
}

.dialog-body {
  padding: 20px;
}

.dialog-footer {
  display: flex;
  justify-content: flex-end;
  gap: 10px;
  padding: 20px;
  border-top: 1px solid #e0e0e0;
}

.form-group {
  margin-bottom: 20px;
}

.form-group label {
  display: block;
  margin-bottom: 8px;
  font-weight: 500;
  color: #333;
}

.form-hint {
  margin-top: 6px;
  color: #666;
  font-size: 12px;
  line-height: 1.4;
}

.form-group input,
.form-group select {
  width: 100%;
  padding: 10px;
  border: 1px solid #e0e0e0;
  border-radius: 4px;
  font-size: 14px;
}

.form-group input:focus,
.form-group select:focus {
  outline: none;
  border-color: #bddbf1;
}

.parameters-header {
  margin-bottom: 20px;
  display: flex;
  align-items: center;
  justify-content: space-between;
}

.parameters-tools {
  display: flex;
  align-items: center;
  gap: 10px;
}

.parameters-table {
  border: 1px solid #e0e0e0;
  border-radius: 6px;
  overflow: hidden;
}

.parameters-row {
  display: grid;
  grid-template-columns: 1.2fr 0.8fr 0.7fr 1.6fr 1fr 0.8fr;
  gap: 10px;
  align-items: center;
  padding: 12px 14px;
  background: #fff;
  border-top: 1px solid #e0e0e0;
}

.parameters-row.header {
  background: #f9f9f9;
  border-top: none;
  font-size: 13px;
  color: #666;
}

.parameters-row .cell {
  min-width: 0;
}

.parameters-row .cell.name strong {
  color: #333;
  font-size: 14px;
}

.param-value {
  color: #4caf50;
  font-weight: 600;
}

.param-type {
  color: #9e9e9e;
  font-size: 12px;
}

.param-desc {
  color: #666;
  font-size: 13px;
}

.param-range {
  color: #666;
  font-size: 13px;
}

.param-actions {
  display: flex;
  gap: 8px;
  justify-content: flex-end;
}

.empty-state {
  text-align: center;
  padding: 40px;
  color: #999;
}

.empty-state p {
  margin: 0;
  font-size: 16px;
}

.pager {
  margin-top: 18px;
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 12px;
}

.pager-text {
  color: #666;
  font-size: 13px;
}
</style>
