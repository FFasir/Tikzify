<template>
  <div class="auth-container">
    <div class="auth-card">
      <h1 class="auth-title">忘记密码</h1>

      <form v-if="step === 1" @submit.prevent="handleRequestReset" class="auth-form">
        <div class="form-group">
          <label for="email">电子邮箱</label>
          <input
            type="email"
            id="email"
            v-model="form.email"
            placeholder="请输入注册时使用的邮箱"
            required
          />
        </div>

        <button type="submit" class="btn btn-primary btn-block" :disabled="loading">
          {{ loading ? '发送中...' : '发送重置邮件' }}
        </button>

        <div class="form-error" v-if="error">{{ error }}</div>
      </form>

      <form v-else @submit.prevent="handleResetPassword" class="auth-form">
        <div class="form-group">
          <label for="token">重置令牌（邮箱中的链接或令牌）</label>
          <input type="text" id="token" v-model="form.token" placeholder="输入重置令牌或从链接打开此页面" required />
        </div>

        <div class="form-group">
          <label for="newPassword">新密码</label>
          <input type="password" id="newPassword" v-model="form.newPassword" placeholder="请输入新密码" required minlength="6" />
        </div>

        <button type="submit" class="btn btn-primary btn-block" :disabled="loading">
          {{ loading ? '提交中...' : '重置密码' }}
        </button>

        <div class="form-error" v-if="error">{{ error }}</div>
      </form>

      <div class="auth-footer">
        <p><router-link to="/login">返回登录</router-link> | <router-link to="/login">还没有账号？立即注册</router-link></p>
      </div>
    </div>
  </div>
</template>

<script>
import { ref } from 'vue'
import { useRouter, useRoute } from 'vue-router'
import { userAPI } from '@/utils/api'
import { toast } from '@/utils/toast'

export default {
  name: 'ForgotPassword',
  setup() {
    const router = useRouter()
    const route = useRoute()
    const step = ref(1) // 1: 请求重置邮件, 2: 输入token+新密码

    const form = ref({
      email: '',
      token: '',
      newPassword: ''
    })

    const loading = ref(false)
    const error = ref('')

    // 如果是从邮件链接打开（URL 携带 token），自动进入第二步并预填 token
    const tokenFromQuery = route?.query?.token
    if (typeof tokenFromQuery === 'string' && tokenFromQuery.trim()) {
      form.value.token = tokenFromQuery.trim()
      step.value = 2
    }

    const handleRequestReset = async () => {
      error.value = ''
      const email = form.value.email.trim()
      if (!email) {
        error.value = '请输入邮箱'
        return
      }
      // 严格的邮箱格式验证：要求 @ 后面有点号（域名）
      const emailRegex = /^[^\s@]+@[^\s@]+\.[^\s@]+$/
      if (!emailRegex.test(email)) {
        error.value = '请输入有效的邮箱地址（如：example@domain.com）'
        return
      }
      loading.value = true
      try {
        const response = await userAPI.forgotPassword(email)
        // 检查是否返回了 reset_link（DEBUG 模式）
        if (response?.reset_link) {
          toast.success(`重置链接已生成（开发模式）：${response.reset_link}`, { duration: 10000 })
          // 自动填充 token
          const tokenMatch = response.reset_link.match(/token=([^&]+)/)
          if (tokenMatch) {
            form.value.token = tokenMatch[1]
          }
        } else {
          toast.success('如果该邮箱已注册，我们将发送重置邮件到您的邮箱。请检查收件箱和垃圾邮件文件夹。', { duration: 8000 })
        }
        step.value = 2
      } catch (err) {
        console.error('发送重置邮件失败', err)
        // 处理后端返回的错误信息
        let errorMsg = err.message || '发送失败，请稍后重试'
        // 将后端的英文验证错误转换为中文
        if (err.status === 404 || errorMsg.includes('未注册') || errorMsg.includes('not found')) {
          errorMsg = '该邮箱未注册，请检查邮箱地址或前往注册'
        } else if (errorMsg.includes('not a valid email') || errorMsg.includes('email address')) {
          errorMsg = '邮箱地址格式不正确，请输入有效的邮箱地址'
        } else if (errorMsg.includes('SMTP') || errorMsg.includes('配置')) {
          errorMsg = '邮件服务暂时不可用，请稍后重试或联系管理员'
        }
        error.value = errorMsg
      } finally {
        loading.value = false
      }
    }

    const handleResetPassword = async () => {
      error.value = ''
      const token = form.value.token.trim()
      const newPassword = form.value.newPassword
      
      if (!token) {
        error.value = '请输入重置令牌'
        return
      }
      if (!newPassword || newPassword.length < 6) {
        error.value = '请输入至少6位的新密码'
        return
      }
      // 验证密码至少包含1个字母
      if (!/[a-zA-Z]/.test(newPassword)) {
        error.value = '密码至少包含1个字母'
        return
      }

      loading.value = true
      try {
        await userAPI.resetPassword(token, newPassword)
        toast.success('密码重置成功，请使用新密码登录')
        router.push('/login')
      } catch (err) {
        console.error('重置密码失败', err)
        // 处理后端返回的错误信息，转换为中文
        let errorMsg = err.message || '重置失败，请检查令牌或稍后重试'
        if (errorMsg.includes('invalid') || errorMsg.includes('expired')) {
          errorMsg = '重置令牌无效或已过期，请重新申请'
        } else if (errorMsg.includes('not found')) {
          errorMsg = '重置令牌不存在，请重新申请'
        }
        error.value = errorMsg
      } finally {
        loading.value = false
      }
    }

    return {
      step,
      form,
      loading,
      error,
      handleRequestReset,
      handleResetPassword
    }
  }
}
</script>

<style scoped>
/* 复用注册/登录的样式 */
.auth-container { 
  display: flex; 
  justify-content: center; 
  align-items: center; 
  min-height: calc(100vh - 160px); 
  padding: 20px; 
}

.auth-card { 
  width: 100%; 
  max-width: 420px; 
  background: white; 
  border-radius: 12px; 
  box-shadow: 0 10px 30px rgba(0, 0, 0, 0.1); 
  padding: clamp(20px, 5vw, 40px); 
}

.auth-title { 
  text-align: center; 
  margin-bottom: 30px; 
  color: #2c3e50; 
  font-size: clamp(20px, 4vw, 24px); 
  font-weight: 600; 
}

.form-group { 
  margin-bottom: 20px; 
}

.form-group label { 
  display:block; 
  margin-bottom:8px; 
  font-weight:600;
  font-size: clamp(14px, 2vw, 16px);
}

.form-group input { 
  width:100%; 
  padding:12px; 
  border:2px solid #e1e5e9; 
  border-radius:8px;
  font-size: 16px;
}

.form-error {
  color:#e74c3c;
  margin-top:12px;
  line-height: 1.4;
  overflow-wrap: anywhere;
  word-break: break-word;
  white-space: normal;
  font-size: clamp(12px, 2vw, 14px);
}

.auth-footer { 
  text-align:center; 
  padding-top:20px; 
  border-top:1px solid #eee;
  font-size: clamp(12px, 2vw, 14px);
}

/* 响应式 */
@media (max-width: 480px) {
  .auth-container {
    padding: 10px;
  }
  
  .auth-card {
    padding: 20px;
  }
  
  .btn {
    font-size: 16px;
  }
}
</style>
