/**
 * 全局 Dialog 工具：替换 window.confirm / window.prompt
 * 通过 window CustomEvent 通知 DialogHost 渲染确认框/输入框。
 */

function emitDialog(detail) {
  if (typeof window === 'undefined') return
  window.dispatchEvent(new CustomEvent('app-dialog', { detail }))
}

export function confirmDialog(message, options = {}) {
  const {
    title = '提示',
    confirmText = '确定',
    cancelText = '取消'
  } = options

  return new Promise((resolve) => {
    // 若宿主未挂载（极端情况），回退系统 confirm
    if (typeof window === 'undefined') {
      resolve(false)
      return
    }

    emitDialog({
      mode: 'confirm',
      title,
      message,
      confirmText,
      cancelText,
      onResult: (ok) => resolve(!!ok)
    })
  })
}

export function promptDialog(message, options = {}) {
  const {
    title = '请输入',
    confirmText = '确定',
    cancelText = '取消',
    placeholder = '',
    defaultValue = ''
  } = options

  return new Promise((resolve) => {
    if (typeof window === 'undefined') {
      resolve(null)
      return
    }

    emitDialog({
      mode: 'prompt',
      title,
      message,
      confirmText,
      cancelText,
      placeholder,
      defaultValue,
      onResult: (value) => resolve(value)
    })
  })
}
