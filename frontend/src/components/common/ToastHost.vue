<template>
  <div class="toast-container" aria-live="polite" aria-relevant="additions">
    <div
      v-for="item in items"
      :key="item.id"
      class="toast"
      :class="`toast--${item.type}`"
      role="status"
    >
      <div class="toast__message">{{ item.message }}</div>
      <button class="toast__close" type="button" @click="remove(item.id)" aria-label="关闭">
        ×
      </button>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted, onBeforeUnmount } from 'vue'

const items = ref([])
let nextId = 1

const remove = (id) => {
  items.value = items.value.filter((t) => t.id !== id)
}

const onToast = (e) => {
  const detail = e?.detail || {}
  const message = String(detail.message || '').trim()
  if (!message) return

  const type = detail.type || 'info'
  const duration = typeof detail.duration === 'number' ? detail.duration : 2500

  const id = nextId++
  items.value.push({ id, message, type })

  if (duration > 0) {
    window.setTimeout(() => remove(id), duration)
  }
}

onMounted(() => {
  window.addEventListener('app-toast', onToast)
})

onBeforeUnmount(() => {
  window.removeEventListener('app-toast', onToast)
})
</script>

<style scoped>
.toast-container {
  position: fixed;
  top: 16px;
  right: 16px;
  z-index: 2000;
  display: flex;
  flex-direction: column;
  gap: 10px;
  width: min(360px, calc(100vw - 32px));
}

.toast {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 12px;
  background: #fff;
  border-radius: 8px;
  box-shadow: 0 4px 15px rgba(0, 0, 0, 0.1);
  padding: 12px 12px;
  border-left: 4px solid #3498db;
}

.toast--error {
  border-left-color: #e74c3c;
}

.toast--success {
  border-left-color: #3498db;
}

.toast__message {
  color: #2c3e50;
  font-size: 14px;
  line-height: 1.4;
  word-break: break-word;
}

.toast__close {
  border: 0;
  background: transparent;
  cursor: pointer;
  color: #8d8f91;
  font-size: 18px;
  line-height: 1;
  padding: 0;
}
</style>
