/**
 * API工具类 - 用于与后端通信
 */

import { scheduleTokenExpiryLogout } from './auth'
import { toast } from './toast'
const API_BASE_URL = process.env.VUE_APP_API_BASE_URL || '/api/v1'

/**
 * 处理认证失败（401）- 清除token并跳转登录
 * @param {Response} response - fetch 响应对象
 */
function handleAuthFailure(response, { redirect = true } = {}) {
  // 从响应头读取错误类型（后端设置）
  const errorType = response.headers.get('X-Error-Type')
  const message = errorType === 'token_expired'
    ? '登录已过期，请重新登录'
    : '未登录，请先登录'
  
  // 区分错误类型：
  // - token_expired: token 已过期（曾经登录过）
  // - invalid_token: token 无效（未登录或 token 格式错误）
  
  // 防抖：2 秒内只弹一次认证相关 toast，避免并发请求重复提示
  const now = Date.now()
  if (!window.__lastAuthToastAt || (now - window.__lastAuthToastAt > 2000)) {
    window.__lastAuthToastAt = now
    if (errorType === 'token_expired') {
      toast.error(message)
    } else {
      toast.info(message)
    }
  }
  
  localStorage.removeItem('access_token')
  localStorage.removeItem('isLoggedIn')
  localStorage.removeItem('currentUser')
  try {
    window.dispatchEvent(new Event('auth:logout'))
  } catch (_) {}
  // 仅在非登录页时跳转（避免登录页本身返回401时进入死循环）
  if (redirect) {
    const atLogin =
      window.location.pathname === '/login' ||
      window.location.hash === '#/login' ||
      window.location.hash === '#/login/'

    if (!atLogin) {
      // 项目使用 history 路由为主，但保留 hash 兼容
      try {
        window.location.assign('/login')
      } catch (e) {
        window.location.hash = '#/login'
      }
    }
  }

  return { message, errorType }
}

/**
 * 通用请求函数（返回 data + response，用于读取分页等响应头信息）
 */
async function requestWithResponse(url, options = {}) {
  const token = localStorage.getItem('access_token')

  const config = {
    headers: {
      'Content-Type': 'application/json',
      ...options.headers
    },
    ...options
  }

  if (token) {
    config.headers['Authorization'] = `Bearer ${token}`
  }

  try {
    const response = await fetch(`${API_BASE_URL}${url}`, config)

    let data
    const contentType = response.headers.get('content-type')
    if (contentType && contentType.includes('application/json')) {
      data = await response.json()
    } else {
      data = await response.text()
    }

    if (response.status === 401) {
      if (url === '/user/login') {
        const msg = (data && (data.detail || data.message)) || '用户名或密码错误'
        const error = new Error(msg)
        error.status = response.status
        error.data = data
        throw error
      }
      const authInfo = handleAuthFailure(response, { redirect: !options.noRedirectOn401 })
      const message = authInfo?.message || '登录已过期，请重新登录'
      const error = new Error(message)
      error.status = response.status
      error.data = data
      error.isAuthError = true
      throw error
    }

    if (!response.ok) {
      let errorMessage = data.detail || data.message || '请求失败'
      if (response.status === 422 && Array.isArray(data.detail)) {
        const fieldErrors = data.detail.map(err => {
          const field = err.loc ? err.loc.join('.') : 'unknown'
          return `${field}: ${err.msg}`
        }).join('; ')
        errorMessage = fieldErrors || errorMessage
      }
      const error = new Error(errorMessage)
      error.status = response.status
      error.data = data
      throw error
    }

    return { data, response }
  } catch (error) {
    if (error.name === 'TypeError' && error.message.includes('fetch')) {
      throw new Error('无法连接到服务器，请检查后端服务是否运行')
    }
    throw error
  }
}

/**
 * 通用请求函数
 */
async function request(url, options = {}) {
  const token = localStorage.getItem('access_token')
  
  const config = {
    headers: {
      'Content-Type': 'application/json',
      ...options.headers
    },
    ...options
  }
  
  // 如果有token，添加到请求头
  if (token) {
    config.headers['Authorization'] = `Bearer ${token}`
  }
  
  try {
    const response = await fetch(`${API_BASE_URL}${url}`, config)

    // 处理响应
    let data
    const contentType = response.headers.get('content-type')
    if (contentType && contentType.includes('application/json')) {
      data = await response.json()
    } else {
      data = await response.text()
    }

    // 处理401认证失败（token过期或无效）
    // 注意：登录接口本身的 401 是“用户名/密码错误”，不应提示“登录已过期”
    if (response.status === 401) {
      if (url === '/user/login') {
        const msg = (data && (data.detail || data.message)) || '用户名或密码错误'
        const error = new Error(msg)
        error.status = response.status
        error.data = data
        throw error
      }
      const authInfo = handleAuthFailure(response, { redirect: !options.noRedirectOn401 })
      const message = authInfo?.message || '登录已过期，请重新登录'
      const error = new Error(message)
      error.status = response.status
      error.data = data
      error.isAuthError = true
      throw error
    }
    
    // 如果响应不成功，抛出错误
    if (!response.ok) {
      // 处理422验证错误，提取详细的字段错误信息
      let errorMessage = data.detail || data.message || '请求失败'
      
      if (response.status === 422 && Array.isArray(data.detail)) {
        // FastAPI的422错误包含字段验证详情
        const fieldErrors = data.detail.map(err => {
          const field = err.loc ? err.loc.join('.') : 'unknown'
          return `${field}: ${err.msg}`
        }).join('; ')
        errorMessage = fieldErrors || errorMessage
      }
      
      const error = new Error(errorMessage)
      error.status = response.status
      error.data = data
      throw error
    }
    
    return data
  } catch (error) {
    // 网络错误或其他错误
    if (error.name === 'TypeError' && error.message.includes('fetch')) {
      throw new Error('无法连接到服务器，请检查后端服务是否运行')
    }
    throw error
  }
}

/**
 * GET请求
 */
export function get(url, options = {}) {
  return request(url, {
    method: 'GET',
    ...options
  })
}

/**
 * POST请求
 */
export function post(url, data, options = {}) {
  return request(url, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
      ...options.headers
    },
    body: JSON.stringify(data),
    ...options
  })
}

/**
 * PUT请求
 */
export function put(url, data, options = {}) {
  return request(url, {
    method: 'PUT',
    headers: {
      'Content-Type': 'application/json',
      ...options.headers
    },
    body: JSON.stringify(data),
    ...options
  })
}

/**
 * PATCH请求
 */
export function patch(url, data, options = {}) {
  const hasBody = typeof data !== 'undefined'
  return request(url, {
    method: 'PATCH',
    ...(hasBody ? { body: JSON.stringify(data) } : {}),
    ...options
  })
}

/**
 * DELETE请求
 */
export function del(url, options = {}) {
  return request(url, {
    method: 'DELETE',
    ...options
  })
}

/**
 * 用户API
 */
export const userAPI = {
  /**
   * 用户注册
   */
  async register(userData) {
    const response = await post('/user/register', userData)
    // 保存token
    if (response.access_token) {
      localStorage.setItem('access_token', response.access_token)
      // 标记用户已登录过（用于区分未登录与token过期）
      window.__userEverLoggedIn = true
      // 安排过期自动退出
      scheduleTokenExpiryLogout()
    }
    return response
  },
  
  /**
   * 用户登录
   */
  async login(username, password) {
    const response = await post('/user/login', { username, password })
    // 保存token
    if (response.access_token) {
      localStorage.setItem('access_token', response.access_token)
      // 标记用户已登录过（用于区分未登录与token过期）
      window.__userEverLoggedIn = true
      // 安排过期自动退出
      scheduleTokenExpiryLogout()
    }
    return response
  },
  
  /**
   * 获取当前用户信息
   */
  async getCurrentUser(options = { noRedirectOn401: true }) {
    return get('/user/me', options)
  },
  
  /**
   * 退出登录
   */
  logout() {
    localStorage.removeItem('access_token')
    localStorage.removeItem('isLoggedIn')
    localStorage.removeItem('currentUser')
    window.__userEverLoggedIn = false
    window.__expiredAlertShown = false
    try {
      window.dispatchEvent(new Event('auth:logout'))
    } catch (_) {}
  }
  ,

  /**
   * 发送注册邮箱验证码
   * @param {string} email
   */
  async sendCaptcha(email) {
    return post('/user/captcha/send', { email })
  },

  /**
   * 发送重置密码邮件
   * @param {string} email
   */
  async forgotPassword(email) {
    // 后端路由：/api/v1/user/forgot
    return post('/user/forgot', { email })
  },

  /**
   * 使用令牌重置密码
   * @param {string} token
   * @param {string} newPassword
   */
  async resetPassword(token, newPassword) {
    // 后端路由：/api/v1/user/reset
    return post('/user/reset', { token, new_password: newPassword })
  },

  /**
   * 已登录用户修改密码
   * @param {string} oldPassword
   * @param {string} newPassword
   */
  async changePassword(oldPassword, newPassword) {
    return post('/user/change-password', { old_password: oldPassword, new_password: newPassword })
  }

  ,

  /**
   * 获取当前用户的 provider key 配置状态（不回显密钥）
   */
  async getProviderKeys(options = { noRedirectOn401: true }) {
    return get('/user/provider-keys', options)
  }

  ,

  /**
   * 设置/更新当前用户的 provider key
   */
  async setProviderKey(provider, apiKey) {
    return put('/user/provider-keys', { provider, api_key: apiKey })
  }

  ,

  /**
   * 删除当前用户的 provider key
   */
  async deleteProviderKey(provider) {
    return del(`/user/provider-keys/${provider}`)
  }
}

/**
 * 草图API
 */
export const sketchAPI = {
  /**
   * 上传草图文件
   */
  async uploadFile(file, description = null, options = {}) {
    const formData = new FormData()
    formData.append('file', file)
    if (description) {
      formData.append('description', description)
    }
    
    const token = localStorage.getItem('access_token')
    const response = await fetch(`${API_BASE_URL}/sketch/upload/file`, {
      method: 'POST',
      headers: {
        'Authorization': `Bearer ${token}`
      },
      body: formData
    })
    
    // 处理401认证失败
    if (response.status === 401) {
      const authInfo = handleAuthFailure(response, { redirect: !options.noRedirectOn401 })
      const message = authInfo?.message || '登录已过期，请重新登录'
      const error = new Error(message)
      error.status = response.status
      error.isAuthError = true
      throw error
    }
    
    if (!response.ok) {
      const error = await response.json()
      throw new Error(error.detail || '上传失败')
    }
    
    return response.json()
  },
  
  /**
   * 生成TikZ代码
   */
  async generateTikZ(description, file = null, modelName, options = {}, sketchId = null) {
    if (!modelName) {
      throw new Error('请选择模型')
    }
    const formData = new FormData()
    formData.append('description', description)
    formData.append('model_name', modelName)
    if (file) {
      formData.append('file', file)
    }
    if (sketchId) {
      formData.append('sketch_id', sketchId)
    }
    
    const token = localStorage.getItem('access_token')
    const response = await fetch(`${API_BASE_URL}/sketch/generate`, {
      method: 'POST',
      headers: {
        'Authorization': `Bearer ${token}`
      },
      body: formData
    })
    
    // 处理401认证失败
    if (response.status === 401) {
      const authInfo = handleAuthFailure(response, { redirect: !options.noRedirectOn401 })
      const message = authInfo?.message || '登录已过期，请重新登录'
      const error = new Error(message)
      error.status = response.status
      error.isAuthError = true
      throw error
    }
    
    if (!response.ok) {
      let data = null
      try {
        data = await response.json()
      } catch (_) {
        data = null
      }
      const errorMessage =
        (data && (typeof data.detail === 'string' ? data.detail : (data.detail && data.detail.message) || data.message))
        || '生成失败'

      const error = new Error(errorMessage)
      error.status = response.status
      error.data = data
      throw error
    }
    
    return response.json()
  },

  /**
   * 获取可用模型列表（仅 enabled）
   */
  async getAvailableModels() {
    return get('/sketch/models', { noRedirectOn401: true })
  },

  /**
   * 获取单个任务元信息（继续绘制预填）
   */
  async getTaskMeta(taskId, options = {}) {
    return get(`/sketch/${taskId}/meta`, options)
  },
  
  /**
   * 获取任务状态
   */
  async getTaskStatus(taskId) {
    return get(`/sketch/${taskId}/status`, { noRedirectOn401: true })
  },
  
  /**
   * 获取任务结果
   */
  async getTaskResult(taskId) {
    return get(`/sketch/${taskId}/result`, { noRedirectOn401: true })
  },

  /**
   * 从示例模板创建一个任务（示例库 -> 任务）
   */
  async createTemplateTask(payload, options = {}) {
    return post('/sketch/template', payload, { noRedirectOn401: true, ...options })
  },

  /**
   * 基于已有任务发起返工
   */
  async reworkTask(taskId, payload, options = {}) {
    return post(`/sketch/${taskId}/rework`, payload, options)
  },

  /**
   * 重新编译：用户编辑 TikZ 后触发后端编译
   */
  async recompileTask(taskId, payload, options = {}) {
    return post(`/sketch/${taskId}/recompile`, payload, { noRedirectOn401: true, ...options })
  },
  
  /**
   * 获取用户的所有任务列表
   */
  async getTaskList() {
    return get(`/sketch/list`, { noRedirectOn401: true })
  },

  /**
   * 获取任务链（包含原始任务及所有重新生成版本）
   */
  async getTaskChain(taskId) {
    return get(`/sketch/${taskId}/chain`, { noRedirectOn401: true })
  },
  
  /**
   * 删除指定任务（包括数据库记录和编译文件）
   */
  async deleteTask(taskId) {
    return del(`/sketch/${taskId}`)
  },

  /**
   * 删除指定草图
   */
  async deleteSketch(sketchId) {
    return del(`/sketch/item/${sketchId}`)
  },

  /**
   * 删除草图分组（草图 + 关联生成任务 + 编译产物）
   */
  async deleteSketchGroup(sketchId) {
    return del(`/sketch/group/${sketchId}`)
  },

  /**
   * 重命名草图（基于任务ID）
   */
  async renameTask(taskId, name) {
    return put(`/sketch/${taskId}/rename`, { name })
  },

  /**
   * 保存手绘草图（来自 Excalidraw）
   */
  async savePaintedSketch(data) {
    return post('/sketch/upload/drawing', {
      image_base64: data.imageBase64,
      elements: data.elements,
      app_state: data.appState,
      name: data.name || '手绘草图',
      description: data.description || null
    })
  },

  /**
   * 获取草图列表（包括手绘和上传的）
   */
  async getSketchList() {
    return get(`/sketch/list/sketches`, { noRedirectOn401: true })
  },

  /**
   * 获取单个草图的详细信息
   */
  async getSketchDetail(sketchId) {
    return get(`/sketch/detail/${sketchId}`, { noRedirectOn401: true })
  },

  /**
   * 更新草图的描述
   */
  async updateSketchDescription(sketchId, description) {
    return request(`/sketch/update/${sketchId}/description`, {
      method: 'PUT',
      body: JSON.stringify({ description }),
      noRedirectOn401: true
    })
  },
  
  /**
   * 轮询任务状态直到完成
   */
  async pollTaskStatus(taskId, onProgress = null, maxAttempts = 60, interval = 2000) {
    let attempts = 0
    while (attempts < maxAttempts) {
      try {
        const status = await this.getTaskStatus(taskId)
        if (onProgress) {
          onProgress(status)
        }
        
        if (status.status === 'success' || status.status === 'failed') {
          return status
        }
        
        // 等待后重试
        await new Promise(resolve => setTimeout(resolve, interval))
        attempts++
      } catch (error) {
        console.error('轮询任务状态失败:', error)
        throw error
      }
    }
    throw new Error('任务超时')
  }
}

/**
 * 管理员API
 */
export const adminAPI = {
  /**
   * 获取当前管理员信息（验证权限）
   */
  async getAdminInfo() {
    return get('/admin/me')
  },

  /**
   * 获取所有模型配置列表
   */
  async getModels() {
    return get('/admin/models')
  },

  /**
   * 获取模型配置列表（分页 + meta）
   */
  async getModelsPaged({ page = 1, pageSize = 20 } = {}) {
    const skip = Math.max(0, (page - 1) * pageSize)
    const limit = Math.max(1, pageSize)
    const { data, response } = await requestWithResponse(`/admin/models?skip=${skip}&limit=${limit}`)
    const total = parseInt(response.headers.get('X-Total-Count') || '', 10)
    return {
      items: Array.isArray(data) ? data : [],
      total: Number.isFinite(total) ? total : (Array.isArray(data) ? data.length : 0),
      page,
      pageSize
    }
  },

  /**
   * 获取模型详情（包括参数）
   */
  async getModelDetail(modelId) {
    return get(`/admin/models/${modelId}`)
  },

  /**
   * 创建模型配置
   */
  async createModel(modelData) {
    return post('/admin/models', modelData)
  },

  /**
   * 更新模型配置
   */
  async updateModel(modelId, modelData) {
    return put(`/admin/models/${modelId}`, modelData)
  },

  /**
   * 启用/停用模型
   */
  async toggleModelStatus(modelId, status) {
    // 使用 PATCH 方法并通过 query 参数传递状态（复用 request() 的 401 处理）
    return patch(`/admin/models/${modelId}/status?status=${status}`)
  },

  /**
   * 删除模型配置
   */
  async deleteModel(modelId) {
    return del(`/admin/models/${modelId}`)
  },

  /**
   * 获取模型参数列表
   */
  async getModelParameters(modelId) {
    return get(`/admin/models/${modelId}/parameters`)
  },

  /**
   * 创建模型参数
   */
  async createModelParameter(modelId, paramData) {
    return post(`/admin/models/${modelId}/parameters`, paramData)
  },

  /**
   * 更新模型参数
   */
  async updateModelParameter(modelId, paramId, paramData) {
    // 后端更新 schema 仅允许更新少数字段，避免传多余字段导致 422
    const payload = {
      parameter_value: paramData?.parameter_value,
      description: paramData?.description,
      min_value: paramData?.min_value,
      max_value: paramData?.max_value
    }
    return put(`/admin/models/${modelId}/parameters/${paramId}`, payload)
  },

  /**
   * 删除模型参数
   */
  async deleteModelParameter(modelId, paramId) {
    return del(`/admin/models/${modelId}/parameters/${paramId}`)
  },

  /**
   * 获取所有用户列表
   */
  async getUsers() {
    return get('/admin/users')
  },

  /**
   * 获取用户列表（分页 + meta）
   */
  async getUsersPaged({ page = 1, pageSize = 20 } = {}) {
    const skip = Math.max(0, (page - 1) * pageSize)
    const limit = Math.max(1, pageSize)
    const { data, response } = await requestWithResponse(`/admin/users?skip=${skip}&limit=${limit}`)
    const total = parseInt(response.headers.get('X-Total-Count') || '', 10)
    return {
      items: Array.isArray(data) ? data : [],
      total: Number.isFinite(total) ? total : (Array.isArray(data) ? data.length : 0),
      page,
      pageSize
    }
  },

  /**
   * 更新用户角色
   */
  async updateUserRole(userId, role) {
    return patch(`/admin/users/${userId}/role`, { role })
  }
}

export default {
  get,
  post,
  put,
  patch,
  del,
  userAPI,
  sketchAPI,
  adminAPI
}

