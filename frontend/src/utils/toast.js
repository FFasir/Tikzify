/**
 * 全局 Toast 工具：替换 window.alert
 * 通过 window CustomEvent 通知 ToastHost 渲染提示。
 */

function emitToast(detail) {
  if (typeof window === 'undefined') return
  window.dispatchEvent(new CustomEvent('app-toast', { detail }))
}

export function toast(message, options = {}) {
  const {
    type = 'info', // info | success | error
    duration = 2500
  } = options

  emitToast({ message, type, duration })
}

toast.info = (message, options = {}) => toast(message, { ...options, type: 'info' })
toast.success = (message, options = {}) => toast(message, { ...options, type: 'success' })
toast.error = (message, options = {}) => toast(message, { ...options, type: 'error' })
