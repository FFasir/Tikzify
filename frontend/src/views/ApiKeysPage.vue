<template>
  <div class="api-keys-page">
    <div class="card">
      <h2 class="title">API Key 配置</h2>
      <div class="hint">密钥仅用于你自己的调用，不会回显已保存的值。</div>

      <div class="form-group">
        <label class="label" for="openaiKey">OpenAI Key（GPT）</label>
        <input
          id="openaiKey"
          v-model="openaiKey"
          class="input"
          type="password"
          :disabled="loading"
          placeholder="粘贴你的 OpenAI API Key"
        />
        <div class="hint">当前状态：{{ openaiConfigured ? '已配置' : '未配置' }}</div>
      </div>

      <div class="form-group">
        <label class="label" for="anthropicKey">Claude Key（Anthropic）</label>
        <input
          id="anthropicKey"
          v-model="anthropicKey"
          class="input"
          type="password"
          :disabled="loading"
          placeholder="粘贴你的 Anthropic API Key"
        />
        <div class="hint">当前状态：{{ anthropicConfigured ? '已配置' : '未配置' }}</div>
      </div>

      <button class="btn" type="button" :disabled="loading" @click="saveKeys">
        {{ loading ? '保存中…' : '保存密钥' }}
      </button>
    </div>
  </div>
</template>

<script>
import { ref } from 'vue'
import { userAPI } from '@/utils/api'
import { toast } from '@/utils/toast'

export default {
  name: 'ApiKeysPage',
  setup() {
    const loading = ref(false)
    const openaiKey = ref('')
    const anthropicKey = ref('')
    const openaiConfigured = ref(false)
    const anthropicConfigured = ref(false)

    const loadKeyStatus = async () => {
      try {
        const res = await userAPI.getProviderKeys()
        const list = Array.isArray(res) ? res : []
        openaiConfigured.value = !!list.find(x => x.provider === 'openai')?.configured
        anthropicConfigured.value = !!list.find(x => x.provider === 'anthropic')?.configured
      } catch (e) {
        // 不阻塞页面
      }
    }

    const saveKeys = async () => {
      loading.value = true
      try {
        if (openaiKey.value) {
          await userAPI.setProviderKey('openai', openaiKey.value)
          openaiKey.value = ''
        }
        if (anthropicKey.value) {
          await userAPI.setProviderKey('anthropic', anthropicKey.value)
          anthropicKey.value = ''
        }
        await loadKeyStatus()
        toast('密钥已保存', { type: 'success' })
      } catch (e) {
        toast(e?.message || '保存失败，请稍后重试', { type: 'error' })
      } finally {
        loading.value = false
      }
    }

    loadKeyStatus()

    return {
      loading,
      openaiKey,
      anthropicKey,
      openaiConfigured,
      anthropicConfigured,
      saveKeys
    }
  }
}
</script>

<style scoped>
.api-keys-page {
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

.title {
  margin: 0 0 16px;
  font-size: 20px;
  font-weight: 700;
  color: #333;
}

.form-group {
  margin-bottom: 14px;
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
