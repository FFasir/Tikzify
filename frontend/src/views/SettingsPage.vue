<template>
  <div class="settings-page">
    <div class="bd">
      <div class="wrapper">
        <div class="content-area">
          <div class="content-header">
            <div class="header-text">
              <h1>设置</h1>
              <p class="subtitle">管理你的账号安全与模型调用密钥</p>
            </div>
          </div>

          <div class="settings-grid">
            <div class="card settings-card">
              <div class="card-head">
                <h2 class="title">API Key 配置</h2>
                <div class="hint">密钥仅用于你自己的调用，不会回显已保存的值。</div>
              </div>

              <div class="form-group">
                <label for="openaiKey">OpenAI Key（GPT）</label>
                <input
                  id="openaiKey"
                  v-model="openaiKey"
                  type="password"
                  :disabled="loading"
                  placeholder="粘贴你的 OpenAI API Key"
                />
                <div class="meta-row">
                  <span class="meta-label">OpenAI：</span>
                  <span class="status-pill" :class="{ on: openaiConfigured }">
                    {{ openaiConfigured ? '已配置' : '未配置' }}
                  </span>
                </div>
                <div class="button-group">
                  <button class="btn btn-primary" type="button" :disabled="loading || !openaiKey" @click="saveKey('openai')">
                    {{ savingKeyProvider === 'openai' ? '保存中…' : '保存 OpenAI Key' }}
                  </button>
                  <button v-if="openaiConfigured" class="btn btn-danger" type="button" :disabled="loading" @click="deleteKey('openai')">
                    {{ deletingKeyProvider === 'openai' ? '删除中…' : '删除' }}
                  </button>
                </div>
              </div>

              <div class="form-group">
                <label for="anthropicKey">Claude Key（Anthropic）</label>
                <input
                  id="anthropicKey"
                  v-model="anthropicKey"
                  type="password"
                  :disabled="loading"
                  placeholder="粘贴你的 Anthropic API Key"
                />
                <div class="meta-row">
                  <span class="meta-label">Anthropic：</span>
                  <span class="status-pill" :class="{ on: anthropicConfigured }">
                    {{ anthropicConfigured ? '已配置' : '未配置' }}
                  </span>
                </div>
                <div class="button-group">
                  <button class="btn btn-primary" type="button" :disabled="loading || !anthropicKey" @click="saveKey('anthropic')">
                    {{ savingKeyProvider === 'anthropic' ? '保存中…' : '保存 Claude Key' }}
                  </button>
                  <button v-if="anthropicConfigured" class="btn btn-danger" type="button" :disabled="loading" @click="deleteKey('anthropic')">
                    {{ deletingKeyProvider === 'anthropic' ? '删除中…' : '删除' }}
                  </button>
                </div>
              </div>
            </div>

            <div class="card settings-card">
              <div class="card-head">
                <h2 class="title">修改密码</h2>
                <div class="hint">建议定期更新密码以提升账号安全。</div>
              </div>

              <form @submit.prevent="handleChangePassword">
                <div class="form-group">
                  <label for="oldPassword">旧密码</label>
                  <div class="password-wrapper">
                    <input
                      id="oldPassword"
                      v-model="oldPassword"
                      :type="oldPasswordVisible ? 'text' : 'password'"
                      class="password-input"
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
                  <label for="newPassword">新密码</label>
                  <div class="password-wrapper">
                    <input
                      id="newPassword"
                      v-model="newPassword"
                      :type="newPasswordVisible ? 'text' : 'password'"
                      class="password-input"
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
                  <label for="confirmPassword">确认新密码</label>
                  <div class="password-wrapper">
                    <input
                      id="confirmPassword"
                      v-model="confirmPassword"
                      :type="confirmPasswordVisible ? 'text' : 'password'"
                      class="password-input"
                      autocomplete="new-password"
                      :disabled="loading"
                      placeholder="请再次输入新密码"
                    />
                    <button class="password-toggle" type="button" @click="confirmPasswordVisible = !confirmPasswordVisible" :disabled="loading">
                      {{ confirmPasswordVisible ? '隐藏' : '显示' }}
                    </button>
                  </div>
                </div>

                <button class="btn btn-primary btn-block" type="submit" :disabled="loading">
                  {{ loading ? '提交中…' : '确认修改' }}
                </button>
              </form>
            </div>
          </div>
        </div>

        <RightSidebar
          :active-menu="activeMenu"
          :is-flip-from-home="isFlipFromHome"
          :is-flip-from-sketches="isFlipFromSketches"
          :is-flip-from-examples="isFlipFromExamples"
          title="设置"
          content="账号设置"
        />
      </div>
    </div>
  </div>
</template>

<script>
import { ref, computed, onMounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { useNavigationStore, useAuthStore } from '@/store'
import RightSidebar from '@/components/common/RightSidebar.vue'
import { userAPI } from '@/utils/api'
import { toast } from '@/utils/toast'

export default {
  name: 'SettingsPage',
  components: { RightSidebar },
  setup() {
    const route = useRoute()
    const router = useRouter()
    const navigationStore = useNavigationStore()
    const authStore = useAuthStore()

    const activeMenu = computed(() => {
      if (route.path === '/settings') return 'settings'
      return ''
    })

    const isFlipFromHome = computed(() => navigationStore.previousPageName === 'Home')
    const isFlipFromSketches = computed(() => navigationStore.previousPageName === 'Sketches')
    const isFlipFromExamples = computed(() => navigationStore.previousPageName === 'Examples')

    const loading = ref(false)
    const savingKeyProvider = ref(null)
    const deletingKeyProvider = ref(null)
    const openaiKey = ref('')
    const anthropicKey = ref('')
    const openaiConfigured = ref(false)
    const anthropicConfigured = ref(false)

    const oldPassword = ref('')
    const newPassword = ref('')
    const confirmPassword = ref('')
    
    const oldPasswordVisible = ref(false)
    const newPasswordVisible = ref(false)
    const confirmPasswordVisible = ref(false)

    const loadKeyStatus = async () => {
      try {
        const res = await userAPI.getProviderKeys({ noRedirectOn401: true })
        const list = Array.isArray(res) ? res : []
        openaiConfigured.value = !!list.find(x => x.provider === 'openai')?.configured
        anthropicConfigured.value = !!list.find(x => x.provider === 'anthropic')?.configured
      } catch (_) {
        // 不阻塞
      }
    }

    const saveKey = async (provider) => {
      loading.value = true
      savingKeyProvider.value = provider
      try {
        const key = provider === 'openai' ? openaiKey.value : anthropicKey.value
        if (!key) {
          toast('请输入密钥', { type: 'warning' })
          return
        }
        
        await userAPI.setProviderKey(provider, key)
        
        if (provider === 'openai') {
          openaiKey.value = ''
        } else {
          anthropicKey.value = ''
        }
        
        await loadKeyStatus()
        const providerName = provider === 'openai' ? 'OpenAI' : 'Claude'
        toast(`${providerName} 密钥已保存`, { type: 'success' })
      } catch (e) {
        toast(e?.message || '保存失败，请稍后重试', { type: 'error' })
      } finally {
        loading.value = false
        savingKeyProvider.value = null
      }
    }

    const deleteKey = async (provider) => {
      const providerName = provider === 'openai' ? 'OpenAI' : 'Claude'
      const confirmed = confirm(`确认删除 ${providerName} 密钥吗？删除后将无法使用该平台的模型。`)
      if (!confirmed) return

      loading.value = true
      deletingKeyProvider.value = provider
      try {
        await userAPI.deleteProviderKey(provider)
        await loadKeyStatus()
        toast(`${providerName} 密钥已删除`, { type: 'success' })
      } catch (e) {
        toast(e?.message || '删除失败，请稍后重试', { type: 'error' })
      } finally {
        loading.value = false
        deletingKeyProvider.value = null
      }
    }

    const handleChangePassword = async () => {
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
      } catch (e) {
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

    onMounted(async () => {
      if (!authStore.isLoggedIn) {
        toast.info('请先登录后再进入设置')
        router.push('/login')
        return
      }
      await loadKeyStatus()
    })

    return {
      activeMenu,
      isFlipFromHome,
      isFlipFromSketches,
      isFlipFromExamples,
      loading,
      savingKeyProvider,
      deletingKeyProvider,
      openaiKey,
      anthropicKey,
      openaiConfigured,
      anthropicConfigured,
      oldPassword,
      newPassword,
      confirmPassword,
      oldPasswordVisible,
      newPasswordVisible,
      confirmPasswordVisible,
      saveKey,
      deleteKey,
      handleChangePassword
    }
  }
}
</script>

<style scoped>
li{ List-style:none; }

.settings-page {
  margin-top: -60px;
  padding-top: 60px;
}

.settings-page .bd {
  margin-top: 0;
  padding-top: 0;
  min-height: calc(100vh - 60px);
}

.settings-page .wrapper {
  display: flex;
  margin: 0 auto;
  max-width: 1600px;
  width: 100%;
  padding: 0 20px;
}

.settings-page .content-area {
  flex: 1;
  padding: 24px 20px;
}

.content-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin: 0 auto 24px;
  max-width: 1100px;
}

.content-header h1 {
  color: rgba(141, 143, 145, 1);
  font-size: 28px;
}

.header-text {
  display: flex;
  flex-direction: column;
  gap: 6px;
}

.subtitle {
  margin: 0;
  font-size: 14px;
  color: rgba(141, 143, 145, 0.9);
}

.settings-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 18px;
  align-items: start;
  max-width: 1100px;
  width: 100%;
  margin: 0 auto;
}

.settings-card.card {
  margin-bottom: 0;
  border-radius: 12px;
}

.card-head {
  margin-bottom: 12px;
}

.title {
  margin: 0 0 6px;
  font-size: 18px;
  font-weight: 700;
  color: #2c3e50;
}

.hint {
  margin-top: 0;
  font-size: 12px;
  color: #777;
}

.meta-row {
  margin-top: 10px;
  display: flex;
  gap: 10px;
  align-items: center;
}

.meta-label {
  font-size: 12px;
  color: #777;
}

.status-pill {
  font-size: 12px;
  padding: 4px 10px;
  border-radius: 999px;
  border: 1px solid #ddd;
  background: #ecf0f1;
  color: #2c3e50;
}

.status-pill.on {
  border-color: rgba(52, 152, 219, 0.35);
  background: rgba(52, 152, 219, 0.12);
  color: #2c3e50;
}

.password-wrapper {
  position: relative;
}

.password-input {
  padding-right: 64px !important;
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

.button-group {
  display: flex;
  gap: 10px;
  margin-top: 12px;
}

.button-group .btn {
  flex: 1;
  margin: 0;
}

.btn-danger {
  background: #e74c3c;
  color: white;
  border: none;
  cursor: pointer;
}

.btn-danger:hover:not(:disabled) {
  background: #c0392b;
}

.btn-danger:disabled {
  background: #95a5a6;
  cursor: not-allowed;
}

@media (max-width: 1200px) {
  .settings-page .wrapper {
    flex-direction: column;
  }
}

@media (max-width: 980px) {
  .settings-grid {
    grid-template-columns: 1fr;
    max-width: 720px;
  }
}

@media (max-width: 480px) {
  .settings-page .content-area {
    padding: 18px 12px;
  }
  .content-header h1 {
    font-size: clamp(20px, 4vw, 24px);
  }
  
  .setting-card {
    padding: 16px;
  }
  
  .setting-card h3 {
    font-size: clamp(16px, 3vw, 18px);
  }
  
  button {
    font-size: clamp(14px, 2vw, 16px);
    padding: 10px 16px;
  }
  
  input,
  select,
  textarea {
    font-size: 16px !important;
  }
}

/* 支持高缩放级别 */
@media (max-width: 640px) {
  .settings-page {
    font-size: 14px;
  }
  
  .wrapper {
    padding: 0 10px;
  }
  
  .setting-card {
    margin-bottom: 12px;
  }
}
</style>
