<template>
  <div class="change-password-page">
    <div class="card">
      <h2 class="title">修改密码</h2>

      <form @submit.prevent="handleSubmit">
        <div class="form-group">
          <label class="label" for="oldPassword">旧密码</label>
          <div class="password-wrapper">
            <input
              id="oldPassword"
              v-model="oldPassword"
              class="input password-input"
              :type="oldPasswordVisible ? 'text' : 'password'"
              autocomplete="current-password"
              :disabled="loading"
              placeholder="请输入旧密码"
            />
            <button class="password-toggle" type="button" @click="oldPasswordVisible = !oldPasswordVisible" :disabled="loading">
              {{ oldPasswordVisible ? '隐藏' : '显示' }}
            </button>
          </div>
        </div>

        <div class="form-group">
          <label class="label" for="newPassword">新密码</label>
          <div class="password-wrapper">
            <input
              id="newPassword"
              v-model="newPassword"
              class="input password-input"
              :type="newPasswordVisible ? 'text' : 'password'"
              autocomplete="new-password"
              :disabled="loading"
              placeholder="请输入新密码"
            />
            <button class="password-toggle" type="button" @click="newPasswordVisible = !newPasswordVisible" :disabled="loading">
              {{ newPasswordVisible ? '隐藏' : '显示' }}
            </button>
          </div>
          <div class="hint">至少6位，且包含至少1个字母</div>
        </div>

        <div class="form-group">
          <label class="label" for="confirmPassword">确认新密码</label>
          <div class="password-wrapper">
            <input
              id="confirmPassword"
              v-model="confirmPassword"
              class="input password-input"
              :type="confirmPasswordVisible ? 'text' : 'password'"
              autocomplete="new-password"
              :disabled="loading"
              placeholder="请再次输入新密码"
            />
            <button class="password-toggle" type="button" @click="confirmPasswordVisible = !confirmPasswordVisible" :disabled="loading">
              {{ confirmPasswordVisible ? '隐藏' : '显示' }}
            </button>
          </div>
        </div>

        <button class="btn" type="submit" :disabled="loading">
          {{ loading ? '提交中…' : '确认修改' }}
        </button>
      </form>
    </div>
  </div>
</template>

<script>
import { ref } from 'vue'
import { useRouter } from 'vue-router'
import { userAPI } from '@/utils/api'
import { toast } from '@/utils/toast'

export default {
  name: 'ChangePassword',
  setup() {
    const router = useRouter()
    const loading = ref(false)

    const oldPassword = ref('')
    const newPassword = ref('')
    const confirmPassword = ref('')
    
    const oldPasswordVisible = ref(false)
    const newPasswordVisible = ref(false)
    const confirmPasswordVisible = ref(false)

    const handleSubmit = async () => {
      if (!oldPassword.value || !newPassword.value || !confirmPassword.value) {
        toast('请填写完整信息', { type: 'warning' })
        return
      }
      if (newPassword.value.length < 6) {
        toast('新密码至少6位', { type: 'warning' })
        return
      }
      if (!/[a-zA-Z]/.test(newPassword.value)) {
        toast('新密码至少包含1个字母', { type: 'warning' })
        return
      }
      if (newPassword.value !== confirmPassword.value) {
        toast('两次输入的新密码不一致', { type: 'warning' })
        return
      }
      if (oldPassword.value === newPassword.value) {
        toast('新密码不能与旧密码相同', { type: 'warning' })
        return
      }

      loading.value = true
      try {
        await userAPI.changePassword(oldPassword.value, newPassword.value)
        toast('密码修改成功', { type: 'success' })
        oldPassword.value = ''
        newPassword.value = ''
        confirmPassword.value = ''
        router.push('/')
      } catch (e) {
        // 处理后端返回的错误信息，转换为中文
        let errorMsg = e?.message || '修改密码失败，请稍后重试'
        if (errorMsg.includes('密码长度') || errorMsg.includes('min_length')) {
          errorMsg = '新密码至少6位'
        } else if (errorMsg.includes('字母') || errorMsg.includes('letter')) {
          errorMsg = '新密码至少包含1个字母'
        } else if (errorMsg.includes('incorrect') || errorMsg.includes('wrong')) {
          errorMsg = '旧密码不正确'
        }
        toast(errorMsg, { type: 'error' })
      } finally {
        loading.value = false
      }
    }

    return {
      loading,
      oldPassword,
      newPassword,
      confirmPassword,
      handleSubmit
    }
  }
}
</script>

<style scoped>
.change-password-page {
  min-height: calc(100vh - 80px);
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 24px;
}

.card {
  width: 100%;
  max-width: 420px;
  background: rgba(255, 255, 255, 0.9);
  border-radius: 10px;
  padding: 24px;
  box-shadow: 0 4px 16px rgba(0, 0, 0, 0.15);
}

.card + .card {
  margin-top: 16px;
}

.title {
  margin: 0 0 16px;
  font-size: 20px;
  font-weight: 700;
  color: #333;
}

.form-group {
  margin-bottom: 14px;
}

.password-wrapper {
  position: relative;
}

.label {
  display: block;
  margin-bottom: 6px;
  font-size: 14px;
  color: #555;
}

.input {
  width: 100%;
  border: 1px solid #d0d0d0;
  border-radius: 6px;
  padding: 10px 12px;
  font-size: 14px;
  outline: none;
}

.input.password-input {
  padding-right: 64px;
}

.password-toggle {
  position: absolute;
  right: 10px;
  top: 0;
  height: 40px;
  padding: 0 12px;
  border: none;
  background: transparent;
  cursor: pointer;
  color: #777;
  font-size: 13px;
}

.password-toggle:hover:not(:disabled) {
  color: #333;
}

.password-toggle:disabled {
  cursor: not-allowed;
  opacity: 0.5;
}

.input:focus {
  border-color: #9b9b9b;
}

.hint {
  margin-top: 6px;
  font-size: 12px;
  color: #777;
}

.btn {
  width: 100%;
  border: none;
  border-radius: 6px;
  padding: 10px 12px;
  background: rgba(141, 143, 145, 0.95);
  color: #fff;
  font-weight: 700;
  cursor: pointer;
}

.btn:disabled {
  opacity: 0.7;
  cursor: not-allowed;
}
</style>
