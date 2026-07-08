// 前端 JWT 工具：解析并基于 exp 计划自动退出

import { toast } from './toast'

function base64UrlDecode(str) {
	try {
		const pad = '='.repeat((4 - (str.length % 4)) % 4)
		const base64 = (str + pad).replace(/-/g, '+').replace(/_/g, '/')
		return atob(base64)
	} catch (_) {
		return null
	}
}

export function parseJWT(token) {
	if (!token) return null
	const parts = token.split('.')
	if (parts.length !== 3) return null
	const payloadJson = base64UrlDecode(parts[1])
	if (!payloadJson) return null
	try {
		return JSON.parse(payloadJson)
	} catch (_) {
		return null
	}
}

export function scheduleTokenExpiryLogout(bufferMs = 5000) {
	try {
		// 清除已存在的计时器，避免重复
		if (window.__tokenExpiryTimer) {
			clearTimeout(window.__tokenExpiryTimer)
			window.__tokenExpiryTimer = null
		}

		const token = localStorage.getItem('access_token')
		if (!token) return

		const payload = parseJWT(token)
		const expSec = payload && payload.exp
		if (!expSec) return

		const expMs = expSec * 1000
		const now = Date.now()
		let remaining = expMs - now

		// 留出一点缓冲，避免并发请求刚好在过期瞬间失败
		remaining = Math.max(0, remaining - bufferMs)

		const logout = () => {
			// 去重保护：如果已在执行退出流程，直接返回
			if (window.__authLogoutInProgress) return
			window.__authLogoutInProgress = true
			
			try {
				toast.error('登录已过期，请重新登录')
			} catch (_) {}
			
			// 清除登录标记
			window.__userEverLoggedIn = false
			localStorage.removeItem('access_token')
			localStorage.removeItem('isLoggedIn')
			localStorage.removeItem('currentUser')
			try {
				window.dispatchEvent(new Event('auth:logout'))
			} catch (_) {}
			if (window.location.hash !== '#/login') {
				window.location.hash = '#/login'
			}
		}

		if (remaining === 0) {
			// 已过期或即将过期：立即退出
			logout()
			return
		}

		window.__tokenExpiryTimer = setTimeout(logout, remaining)
	} catch (_) {
		// 忽略解析错误
	}
}

// 当本模块被加载时，如果已有 token，则自动安排一次过期退出
if (typeof window !== 'undefined' && localStorage.getItem('access_token')) {
	scheduleTokenExpiryLogout()
}
scheduleTokenExpiryLogout()

