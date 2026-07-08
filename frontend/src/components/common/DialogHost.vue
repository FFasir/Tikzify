<template>
  <div v-if="active" class="dialog-backdrop" @click.self="cancel">
    <div class="dialog" role="dialog" aria-modal="true">
      <div class="dialog__title">{{ active.title }}</div>
      <div class="dialog__message">{{ active.message }}</div>

      <input
        v-if="active.mode === 'prompt'"
        v-model="inputValue"
        class="dialog__input"
        type="text"
        :placeholder="active.placeholder || ''"
        @keyup.enter="confirm"
      />

      <div class="dialog__actions">
        <button type="button" class="dialog__btn dialog__btn--ghost" @click="cancel">
          {{ active.cancelText || '取消' }}
        </button>
        <button type="button" class="dialog__btn dialog__btn--primary" @click="confirm">
          {{ active.confirmText || '确定' }}
        </button>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted, onBeforeUnmount, watch } from 'vue'

const active = ref(null)
const inputValue = ref('')

const close = () => {
  active.value = null
  inputValue.value = ''
}

const confirm = () => {
  if (!active.value) return
  const d = active.value
  try {
    if (d.mode === 'prompt') {
      d.onResult && d.onResult(String(inputValue.value))
    } else {
      d.onResult && d.onResult(true)
    }
  } finally {
    close()
  }
}

const cancel = () => {
  if (!active.value) return
  const d = active.value
  try {
    if (d.mode === 'prompt') {
      d.onResult && d.onResult(null)
    } else {
      d.onResult && d.onResult(false)
    }
  } finally {
    close()
  }
}

const onDialog = (e) => {
  const detail = e?.detail || null
  if (!detail || !detail.mode) return
  active.value = detail
}

watch(active, (d) => {
  if (d && d.mode === 'prompt') {
    inputValue.value = d.defaultValue || ''
  }
})

onMounted(() => {
  window.addEventListener('app-dialog', onDialog)
})

onBeforeUnmount(() => {
  window.removeEventListener('app-dialog', onDialog)
})
</script>

<style scoped>
.dialog-backdrop {
  position: fixed;
  inset: 0;
  background: rgba(0, 0, 0, 0.35);
  z-index: 2100;
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 16px;
}

.dialog {
  width: min(420px, 100%);
  background: #fff;
  border-radius: 12px;
  box-shadow: 0 10px 30px rgba(0, 0, 0, 0.18);
  padding: 18px 18px;
}

.dialog__title {
  font-size: 16px;
  font-weight: 700;
  color: #2c3e50;
  margin-bottom: 10px;
}

.dialog__message {
  font-size: 14px;
  color: #2c3e50;
  line-height: 1.5;
  margin-bottom: 14px;
  word-break: break-word;
}

.dialog__input {
  width: 100%;
  box-sizing: border-box;
  padding: 10px 12px;
  border: 2px solid #e1e5e9;
  border-radius: 8px;
  outline: none;
  margin-bottom: 14px;
}

.dialog__actions {
  display: flex;
  justify-content: flex-end;
  gap: 10px;
}

.dialog__btn {
  border: 0;
  border-radius: 8px;
  padding: 10px 14px;
  cursor: pointer;
  font-size: 14px;
}

.dialog__btn--ghost {
  background: rgba(141, 143, 145, 0.15);
  color: #2c3e50;
}

.dialog__btn--primary {
  background: rgba(141, 143, 145, 0.8);
  color: #fff;
}
</style>
