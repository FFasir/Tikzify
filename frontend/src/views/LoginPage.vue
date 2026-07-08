<template>
  <div class="login-page">
    <!-- Header -->
    <div class="login-header">
      <h1 class="logo"></h1>
      <router-link to="/" class="nav-link">进入首页</router-link>
    </div>

    <!-- Main -->
    <div class="login-main">
      <div class="wrapper">

        <!-- 左侧展示 -->
        <div class="display-box">
          <h2 class="split-text" :key="titleText">
            <span
              v-for="(char, i) in titleChars"
              :key="i"
              :style="{ animationDelay: `${i * 0.08}s` }"
            >
              {{ char === ' ' ? '\u00A0' : char }}
            </span>
          </h2>

          <p class="subtitle show">
            <span>Sketch.</span>
            <span>Describe.</span>
            <span>Generate.</span>
          </p>

          <div class="feature-tags show">
            <span><i class="iconfont icon-aifuzhushenpian"></i>AI Powered</span>
            <span><i class="iconfont icon-code_daima"></i>TikZ</span>
            <span><i class="iconfont icon-bianji"></i>Sketch to Code</span>
            <span><i class="iconfont icon-sousuo1"></i>Research Ready</span>
          </div>
        </div>

        <!-- 登录 / 注册 -->
        <div class="login-box" :class="activeTab">
          <div class="bg"></div>
          <div class="bgb"></div>

          <div class="tab-nav">
            <a
              :class="{ active: activeTab === 'login' }"
              @click="switchTab('login')"
            >账户登录</a>
            <a
              :class="{ active: activeTab === 'register' }"
              @click="switchTab('register')"
            >注册账号</a>
          </div>

          <!-- 登录 -->
          <div class="tab-pane" v-show="activeTab === 'login'">
              <div class="form-animate" :class="{ show: activeTab === 'login' }">
                <div class="form-item">
                  <span class="iconfont icon-shouye3"></span>
                  <input v-model="loginForm.username" placeholder="用户名或邮箱" autocomplete="username" />
                  <i class="error" :style="{ opacity: loginError.username ? 1 : 0 }">{{ loginError.username }}</i>
                </div>
                <div class="form-item">
                  <span class="iconfont icon-mima"></span>
                  <input
                    v-model="loginForm.password"
                    :type="loginPasswordVisible ? 'text' : 'password'"
                    class="password-input"
                    placeholder="密码"
                    autocomplete="current-password"
                    @keyup.enter="handleLogin"
                  />
                  <button class="password-toggle" type="button" @click="loginPasswordVisible = !loginPasswordVisible" :title="loginPasswordVisible ? '隐藏密码' : '显示密码'">
                    <i :class="loginPasswordVisible ? 'iconfont icon-browse' : 'iconfont icon-hide'"></i>
                  </button>
                  <i class="error" :style="{ opacity: loginError.password ? 1 : 0 }">{{ loginError.password }}</i>
                </div>
                <div class="form-meta">
                  <a href="#" @click.prevent="showUserAgreement" class="agreement-link">请阅读用户协议</a>
                  <router-link to="/forgot-password" class="forgot-link">忘记密码？</router-link>
                </div>
                <div class="form-item btn">
                  <button class="dl" type="button" @click="handleLogin" :disabled="loginLoading || !hasReadAgreement">
                    {{ loginLoading ? '登录中...' : (hasReadAgreement ? '登 录' : '请先阅读用户协议') }}
                  </button>
                </div>
            </div>
          </div>

          <!-- 注册 -->
          <div class="tab-pane" v-show="activeTab === 'register'">
            <div class="form-animate" :class="{ show: activeTab === 'register' }">
              <div class="form-item">
                <span class="iconfont icon-shouye3"></span>
                <input v-model="registerForm.username" placeholder="设置用户名称" autocomplete="username" />
              </div>
              <div class="form-item">
                <span class="iconfont icon-shouye5"></span>
                <input v-model="registerForm.email" placeholder="输入邮箱" autocomplete="email" />
              </div>
              <div class="form-item">
                <span class="iconfont icon-shouye4"></span>
                <div class="captcha-row">
                  <input v-model="registerForm.captcha" placeholder="邮箱验证码" inputmode="numeric" autocomplete="one-time-code" />
                  <button
                    class="submit captcha-btn"
                    type="button"
                    @click="sendRegisterCaptcha"
                    :disabled="captchaCountdown > 0"
                  >
                    {{ captchaCountdown > 0 ? `${captchaCountdown}s` : '发送验证码' }}
                  </button>
                </div>
              </div>
              <div class="form-item">
                <span class="iconfont iconfont icon-mima"></span>
                <input v-model="registerForm.password" :type="registerPasswordVisible ? 'text' : 'password'" class="password-input" placeholder="至少6位，且包含至少1个字母" autocomplete="new-password" />
                <button class="password-toggle" type="button" @click="registerPasswordVisible = !registerPasswordVisible" :title="registerPasswordVisible ? '隐藏密码' : '显示密码'">
                  <i :class="registerPasswordVisible ? 'iconfont icon-browse mimi' : 'iconfont icon-hide mimi'"></i>
                </button>
              </div>
              <div class="form-item">
                <span class="iconfont icon-mima"></span>
                <input v-model="registerForm.confirmPassword" :type="registerConfirmPasswordVisible ? 'text' : 'password'" class="password-input" placeholder="请再次输入上面密码" autocomplete="new-password" />
                <button class="password-toggle" type="button" @click="registerConfirmPasswordVisible = !registerConfirmPasswordVisible" :title="registerConfirmPasswordVisible ? '隐藏密码' : '显示密码'">
                  <i :class="registerConfirmPasswordVisible ? 'iconfont icon-browse' : 'iconfont icon-hide'"></i>
                </button>
                <i class="error" :style="{ opacity: registerErrorMessage ? 1 : 0 }">{{ registerErrorMessage }}</i>
              </div>
              <div class="form-item btn">
                <button class="submit" type="button" @click="handleRegister" :disabled="registerLoading">
                  {{ registerLoading ? '注册中...' : '注 册' }}
                </button>
              </div>
            </div>
          </div>

        </div>

      </div>
    </div>

    <!-- Footer -->
    <div class="login-footer">
      <span class="contact-admin" :title="`管理员QQ: 123456789`">
        联系管理员
      </span>
    </div>

    <!-- 用户协议弹窗 -->
    <div v-if="showAgreementDialog" class="agreement-dialog-overlay" @click.self="closeAgreement">
      <div class="agreement-dialog">
        <div class="agreement-header">
          <h3>TikZify 用户服务协议</h3>
          <button class="close-btn" @click="closeAgreement">×</button>
        </div>
        <div class="agreement-content" ref="agreementContent" @scroll="checkScrollEnd">
          <h4>欢迎使用TikZify</h4>
          <p>感谢您选择TikZify（以下简称"本服务"）。在使用本服务之前，请您仔细阅读并充分理解本协议的全部内容。</p>
          
          <h4>1. 服务说明</h4>
          <p>1.1 TikZify是一个基于人工智能技术的TikZ代码生成平台，帮助用户通过草图或文字描述快速生成LaTeX TikZ代码。</p>
          <p>1.2 本服务提供的功能包括但不限于：草图上传、文字描述输入、AI代码生成、代码编辑与预览等。</p>
          <p>1.3 本服务可能会不定期更新功能，我们会尽力保持服务的稳定性和可用性。</p>
          
          <h4>2. 用户账号</h4>
          <p>2.1 您需要注册账号才能使用本服务的全部功能。注册时请提供真实、准确的信息。</p>
          <p>2.2 您应妥善保管账号和密码，对您账号下的所有活动负责。</p>
          <p>2.3 如发现账号被盗用或存在安全隐患，请立即联系管理员处理。</p>
          
          <h4>3. 使用规范</h4>
          <p>3.1 您承诺不会利用本服务从事任何违法违规活动。</p>
          <p>3.2 您不得利用本服务生成、传播违反法律法规或社会公德的内容。</p>
          <p>3.3 您不得通过任何方式干扰本服务的正常运行，包括但不限于：恶意攻击、频繁请求、破解系统等。</p>
          <p>3.4 您不得未经授权访问、修改或传播其他用户的数据。</p>
          
          <h4>4. 知识产权</h4>
          <p>4.1 本服务的软件、界面设计、文档等知识产权归TikZify及相关权利人所有。</p>
          <p>4.2 您通过本服务生成的TikZ代码，其知识产权归您所有。</p>
          <p>4.3 您上传的草图和描述内容的知识产权归您所有，但您授权本服务在必要范围内使用这些内容以提供服务。</p>
          
          <h4>5. 隐私保护</h4>
          <p>5.1 我们重视您的隐私保护，会采取合理措施保护您的个人信息安全。</p>
          <p>5.2 未经您同意，我们不会向第三方提供、出售或共享您的个人信息，法律法规另有规定的除外。</p>
          <p>5.3 我们可能会收集您的使用数据以改进服务质量，但这些数据将被匿名化处理。</p>
          
          <h4>6. 免责声明</h4>
          <p>6.1 本服务按"现状"提供，不对服务的准确性、可靠性、完整性或及时性作出任何明示或暗示的保证。</p>
          <p>6.2 由AI生成的代码可能存在错误或不符合预期，您应自行检查和测试代码的正确性。</p>
          <p>6.3 因使用本服务产生的任何直接或间接损失，本服务不承担责任，除非法律另有规定。</p>
          <p>6.4 因不可抗力、网络故障、系统维护等原因导致的服务中断，本服务不承担责任。</p>
          
          <h4>7. 服务变更与终止</h4>
          <p>7.1 我们保留随时修改、暂停或终止本服务的权利，恕不另行通知。</p>
          <p>7.2 如您违反本协议，我们有权暂停或终止向您提供服务。</p>
          <p>7.3 您可以随时停止使用本服务并注销账号。</p>
          
          <h4>8. 协议修改</h4>
          <p>8.1 我们有权根据需要修改本协议，修改后的协议将在本服务上公布。</p>
          <p>8.2 如您继续使用本服务，即视为同意修改后的协议。</p>
          <p>8.3 如您不同意修改后的协议，您应立即停止使用本服务。</p>
          
          <h4>9. 法律适用与争议解决</h4>
          <p>9.1 本协议的订立、执行和解释及争议的解决均应适用中华人民共和国法律。</p>
          <p>9.2 如双方就本协议内容或其执行发生争议，应友好协商解决；协商不成时，任何一方均可向本服务提供者所在地人民法院提起诉讼。</p>
          
          <h4>10. 其他</h4>
          <p>10.1 本协议的标题仅为方便阅读而设，不影响协议条款的解释。</p>
          <p>10.2 本协议的任何条款无论因何种原因无效或不具可执行性，其余条款仍然有效并具有约束力。</p>
          <p>10.3 如您对本协议有任何疑问，请联系管理员。</p>
          
          <div class="agreement-footer">
            <p><strong>请滚动到底部以继续</strong></p>
            <p>最后更新日期：2026年1月6日</p>
          </div>
        </div>
        <div class="agreement-actions">
          <button 
            class="btn-agree" 
            @click="agreeToTerms" 
            :disabled="!hasScrolledToEnd"
            :class="{ disabled: !hasScrolledToEnd }">
            {{ hasScrolledToEnd ? '我已阅读并同意' : '请先阅读完整协议' }}
          </button>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, onBeforeUnmount } from 'vue'
import { useRouter } from 'vue-router'
import { useAuthStore } from '@/store'
import { userAPI } from '@/utils/api'
import { toast } from '@/utils/toast'

/* 当前激活 tab */
const activeTab = ref('login')
const LOGIN_TITLE = "Let's TikZ!"
const REGISTER_TITLE = "Welcome to Tikzify"
const titleText = computed(() =>
  activeTab.value === 'login'
    ? "Let's TikZ!"
    : 'Welcome to Tikzify!'
)
const titleRef = ref(null)
function switchTab(tab) {
  activeTab.value = tab
}
const titleChars = computed(() => [...titleText.value])

const router = useRouter()
const authStore = useAuthStore()

const loginForm = ref({ username: '', password: '' })
const loginLoading = ref(false)
const loginError = ref({ username: '', password: '' })
const loginPasswordVisible = ref(false)

// 用户协议相关
const showAgreementDialog = ref(false)
const hasReadAgreement = ref(false)
const hasScrolledToEnd = ref(false)
const agreementContent = ref(null)

const showUserAgreement = () => {
  showAgreementDialog.value = true
  hasScrolledToEnd.value = false
}

const closeAgreement = () => {
  showAgreementDialog.value = false
}

const checkScrollEnd = () => {
  if (!agreementContent.value) return
  const element = agreementContent.value
  const isAtBottom = element.scrollHeight - element.scrollTop <= element.clientHeight + 10
  if (isAtBottom) {
    hasScrolledToEnd.value = true
  }
}

const agreeToTerms = () => {
  hasReadAgreement.value = true
  showAgreementDialog.value = false
  toast.success('感谢您阅读用户协议，现在可以登录了')
}

const registerForm = ref({
  username: '',
  email: '',
  captcha: '',
  password: '',
  confirmPassword: ''
})
const registerLoading = ref(false)
const registerError = ref({
  username: '',
  email: '',
  captcha: '',
  password: '',
  confirmPassword: ''
})

const registerPasswordVisible = ref(false)
const registerConfirmPasswordVisible = ref(false)

const registerErrorMessage = computed(() => {
  const orderedKeys = ['username', 'email', 'captcha', 'password', 'confirmPassword']
  for (const key of orderedKeys) {
    const msg = String(registerError.value?.[key] || '').trim()
    if (msg) return msg
  }
  return ''
})

const captchaCountdown = ref(0)
let captchaTimer = null

const startCaptchaCountdown = (seconds = 60) => {
  captchaCountdown.value = seconds
  if (captchaTimer) clearInterval(captchaTimer)
  captchaTimer = setInterval(() => {
    captchaCountdown.value--
    if (captchaCountdown.value <= 0) {
      clearInterval(captchaTimer)
      captchaTimer = null
      captchaCountdown.value = 0
    }
  }, 1000)
}

const stopCaptchaCountdown = () => {
  if (captchaTimer) {
    clearInterval(captchaTimer)
    captchaTimer = null
  }
  captchaCountdown.value = 0
}

const toZhAuthErrorMessage = (err, fallback) => {
  const fallbackText = fallback || '操作失败，请稍后重试'
  if (!err) return fallbackText

  const status = err.status
  // fetch wrapper 会把后端 detail/message 放到 error.message；这里再兜底读 error.data
  const rawMessage = String(err.message || '').trim()
  const backendDetail = typeof err?.data?.detail === 'string' ? err.data.detail : ''
  const backendMessage = typeof err?.data?.message === 'string' ? err.data.message : ''
  const backendText = String(backendDetail || backendMessage || '').trim()
  const preferredText = backendText || rawMessage
  const message = preferredText.toLowerCase()

  // 若后端在响应体/错误对象里给出中文错误信息，优先使用
  if (preferredText && /[\u4e00-\u9fa5]/.test(preferredText)) return preferredText

  // 常见“已存在/重复”英文错误，映射为明确中文（避免被兜底成“服务器繁忙”）
  if (status === 409 || message.includes('duplicate') || message.includes('already exists') || message.includes('already exist')) {
    if (message.includes('email')) return '邮箱已被注册'
    if (message.includes('username') || message.includes('user name')) return '用户名已存在'
    return '用户名或邮箱已存在'
  }

  if (status === 401) return '用户名或密码错误'
  if (status === 400) return preferredText || '请求参数有误，请检查后重试'
  if (status === 409) return preferredText || '用户名或邮箱已存在'
  if (status === 403) return '无权限操作，请联系管理员'
  if (status === 404) return '服务未找到，请稍后重试'
  if (status === 408) return '请求超时，请稍后重试'
  if (status === 422) return '输入信息有误，请检查后重试'
  if (status === 429) return '操作过于频繁，请稍后再试'
  // 500+：如果后端有给出明确错误信息，优先展示；否则再用通用文案
  if (status >= 500) return preferredText || '服务器繁忙，请稍后重试'

  if (
    message.includes('network error') ||
    message.includes('failed to fetch') ||
    message.includes('fetch failed') ||
    message.includes('net::')
  ) {
    return '网络异常，请检查网络连接'
  }

  if (message.includes('timeout') || message.includes('timed out')) {
    return '请求超时，请稍后重试'
  }

  if (!preferredText) return fallbackText

  // 若后端确实只返回英文/非中文，优先展示“具体错误”而不是兜底文案
  return preferredText
}

const sendRegisterCaptcha = async () => {
  registerError.value.email = ''
  registerError.value.captcha = ''
  const email = String(registerForm.value.email || '').trim()
  const emailRegex = /^[^\s@]+@[^\s@]+\.[^\s@]+$/
  if (!emailRegex.test(email)) {
    registerError.value.email = '请输入有效的邮箱地址'
    return
  }
  try {
    // 邮件发送可能较慢：点击后立即开始倒计时，提升反馈速度
    startCaptchaCountdown(60)
    const resp = await userAPI.sendCaptcha(email)
    if (resp && resp.debug_code) {
      toast.success(`验证码已发送（DEBUG：${resp.debug_code}）`)
    } else {
      toast.success('验证码已发送到您的邮箱')
    }
  } catch (err) {
    console.error('发送验证码失败:', err)
    // 发送失败时停止倒计时，允许用户立刻重试
    stopCaptchaCountdown()
    registerError.value.email = toZhAuthErrorMessage(err, '发送验证码失败，请稍后重试')
  }
}

const handleRegister = async () => {
  // 清空所有错误信息
  registerError.value = {
    username: '',
    email: '',
    captcha: '',
    password: '',
    confirmPassword: ''
  }

  const username = String(registerForm.value.username || '').trim()
  const email = String(registerForm.value.email || '').trim()
  const captcha = String(registerForm.value.captcha || '').trim()
  const password = String(registerForm.value.password || '')
  const confirmPassword = String(registerForm.value.confirmPassword || '')

  // 验证用户名
  if (!username) {
    registerError.value.username = '请输入用户名'
  } else if (!/^[a-zA-Z0-9_]{3,50}$/.test(username)) {
    registerError.value.username = '用户名需为3-50位字母/数字/下划线'
  }

  // 验证邮箱
  if (!email) {
    registerError.value.email = '请输入邮箱'
  } else {
    const emailRegex = /^[^\s@]+@[^\s@]+\.[^\s@]+$/
    if (!emailRegex.test(email)) {
      registerError.value.email = '请输入有效的邮箱地址'
    }
  }

  // 验证验证码
  if (!captcha) {
    registerError.value.captcha = '请输入验证码'
  } else if (!/^\d{4,12}$/.test(captcha)) {
    registerError.value.captcha = '请输入有效的验证码（4-12位数字）'
  }

  // 验证密码
  if (!password) {
    registerError.value.password = '请输入密码'
  } else if (password.length < 6) {
    registerError.value.password = '密码至少6位'
  } else if (!/[a-zA-Z]/.test(password)) {
    registerError.value.password = '密码至少包含1个字母'
  }

  // 验证确认密码
  if (password !== confirmPassword) {
    registerError.value.confirmPassword = '两次密码不一致'
  }

  // 如果有任何错误，则终止提交
  if (Object.values(registerError.value).some(error => error !== '')) {
    return
  }

  registerLoading.value = true
  try {
    const resp = await userAPI.register({ username, email, password, captcha })
    const userData = resp.user || { username, email }
    authStore.login(userData.username, userData)
    await router.push('/')
  } catch (err) {
    console.error('注册失败:', err)
    const errorMsg = toZhAuthErrorMessage(err, '注册失败，请稍后重试')
    // 根据错误内容将错误信息显示在对应字段下
    if (errorMsg.includes('用户名')) {
      registerError.value.username = errorMsg
    } else if (errorMsg.includes('邮箱')) {
      registerError.value.email = errorMsg
    } else if (errorMsg.includes('验证码')) {
      registerError.value.captcha = errorMsg
    } else if (errorMsg.includes('密码')) {
      registerError.value.password = errorMsg
    } else {
      // 默认显示在用户名字段下（作为通用错误位置）
      registerError.value.confirmPassword = errorMsg
    }
  } finally {
    registerLoading.value = false
  }
}


onBeforeUnmount(() => {
  if (captchaTimer) {
    clearInterval(captchaTimer)
    captchaTimer = null
  }
})

const handleLogin = async () => {
  loginError.value = { username: '', password: '' }
  if (!loginForm.value.username || !loginForm.value.password) {
    // 登录页仅在密码输入框下方显示错误信息
    if (!loginForm.value.username && !loginForm.value.password) {
      loginError.value.password = '请输入用户名或邮箱和密码'
    } else if (!loginForm.value.username) {
      loginError.value.password = '请输入用户名或邮箱'
    } else if (!loginForm.value.password) {
      loginError.value.password = '请输入密码'
    }
    return
  }

  loginLoading.value = true
  try {
    const resp = await userAPI.login(loginForm.value.username, loginForm.value.password)
    const userData = resp.user || { username: loginForm.value.username }
    authStore.login(userData.username, userData)
    await router.push('/')
  } catch (err) {
    console.error('登录失败:', err)
    const msg = toZhAuthErrorMessage(err, '登录失败，请稍后重试')
    // 登录页仅在密码输入框下方显示错误信息
    if (err?.status === 401 && (msg.includes('用户不存在') || msg.includes('账号不存在'))) {
      loginError.value.password = '账号不存在'
    } else if (err?.status === 401 && msg.includes('密码错误')) {
      loginError.value.password = '密码错误'
    } else {
      loginError.value.password = msg
    }
  } finally {
    loginLoading.value = false
  }
}
</script>

<style scoped>
/* ================= 字体 ================= */
@font-face {
  font-family: "BBH Bogle";
  src: url("@/assets/fonts/BBHBogle-Regular.woff2") format("woff2");
  font-display: swap;
}
@font-face {
      font-family: "Ubuntu";
      src: url("@/assets/fonts/Ubuntu-Light.ttf") format("truetype");
      font-weight: 300;
      font-style: normal;
      font-display: swap;
    }

/* ================= 基础 ================= */
* {
      box-sizing: border-box;
    }

    body {
      margin: 0;
      background: #f5f5f5;
      font-family: Arial, Helvetica, sans-serif;
    }
.login-page {
  margin-top: 60px;
}
    /* ================= Header ================= */
    .login-header {
      display: flex;
      width: 90%;
      max-width: 1170px;
      height: auto;
      min-height: 80px;
      padding: 20px;
      margin: 0 auto;
      justify-content: space-between;
      align-items: center;
    }
    .nav-link {
      min-width: 120px;
      padding: 10px 20px;
      height: auto;
      color: rgba(141, 143, 145, 1);
      text-decoration: none;
      line-height: 1.5;
      font-size: clamp(16px, 2vw, 20px);
      text-align: center; 
      border-radius: 10px;
      background-color: #bddbf1;
      white-space: nowrap;
    }

    .nav-link:hover {
      background-color: rgb(142, 187, 233);
    }

    .login-header .logo {
      width: clamp(150px, 20vw, 200px);
      height: auto;
      min-height: 80px;
      background: url(logo2.png) left / contain no-repeat;
      float: left;
    }

    /* ================= Main ================= */
    .login-main {
      min-height: 488px;
      padding: 40px 20px;
      background-image: linear-gradient(to right,
          #dfdfdf 33%,
          #d8d8d8 66%,
          #c9c8c8 100%);
      box-shadow: 0 0 25px rgba(0, 0, 0, .14);
    }

    .login-main .wrapper {
      align-self: center;
      width: 100%;
      max-width: 1170px;
      height: 100%;
      margin: 0 auto;
      position: relative;
      display: flex;
      flex-wrap: wrap;
      gap: 20px;
      justify-content: center;
    }


    .display-box {
      position: relative;
      flex: 1;
      min-width: 300px;
      max-width: 500px;
      height: auto;
      padding: 20px;
    }

    .split-text span {
      letter-spacing: 0.05em;
      word-spacing: 0.2em;
      display: inline-block;
      opacity: 0;
      font-family: "BBH Bogle", sans-serif;
      color: #f5f5f5;
      font-size: 90px;
      transform: translateY(16px);
      animation: splitFadeUp 0.25s ease forwards;
    }

    @keyframes splitFadeUp {
      to {
        opacity: 1;
        transform: translateY(0);
      }
    }

    .subtitle {
      margin-top: 16px;
      font-size: 18px;
      font-weight: 500;
      color: #555;
    }

    .subtitle span {
      display: inline-block;
      margin-right: 8px;
      opacity: 0;
      transform: translateY(10px);
      transition: all 0.6s ease;
    }

    .subtitle span:nth-child(1){
      animation: breathe 4s ease-in-out infinite;
    }

    .subtitle span:nth-child(2){
      animation: breathe 4s ease-in-out infinite 0.2s;
    }

    .subtitle span:nth-child(3){
      animation: breathe 4s ease-in-out infinite 0.4s;
    }

    .subtitle.show span:nth-child(1) {
      transition-delay: 0.1s;
    }

    .subtitle.show span:nth-child(2) {
      transition-delay: 0.3s;
    }

    .subtitle.show span:nth-child(3) {
      transition-delay: 0.5s;
    }

    .subtitle.show span {
      opacity: 1;
      transform: translateY(0);
    }

    .feature-tags {
      font-family: "Ubuntu", sans-serif;
      font-weight: 300;
      margin-top: 14px;
      display: flex;
      flex-wrap: wrap;
      gap: 10px;
    }

    .feature-tags span {
      margin-top: 10px;
      padding: 6px 12px;
      font-size: 16px;
      border-radius: 14px;

      color: #555;
      background: rgba(0, 0, 0, 0.04);
      border: 1px solid rgba(0, 0, 0, 0.06);
      opacity: 0;
      transform: translateY(6px);
      transition: all 0.3s ease;
    }

    .feature-tags span:hover {
      background: rgba(0, 0, 0, 0.08);
      opacity: 1;
      transform: translateY(0);
    }

    .feature-tags.show span:nth-child(1) {
      transition-delay: 0.1s;
    }

    .feature-tags.show span:nth-child(2) {
      transition-delay: 0.2s;
    }

    .feature-tags.show span:nth-child(3) {
      transition-delay: 0.3s;
    }

    .feature-tags.show span:nth-child(4) {
      transition-delay: 0.4s;
    }

    .feature-tags.show span {
      opacity: 1;
      transform: translateY(0);
    }


    @keyframes breathe {
      0% {
        opacity: 0.85;
        transform: translateY(0);
      }

      50% {
        opacity: 1;
        transform: translateY(-10px);
      }

      100% {
        opacity: 0.85;
        transform: translateY(0);
      }
    }



    /* ================= Box ================= */
    .login-box {
      width: 100%;
      max-width: 420px;
      min-width: 280px;
      position: relative;
      background: #fff;
      box-shadow: 0 0 25px rgba(0, 0, 0, .14);
      overflow: hidden;
      transition: height .45s ease;
      margin: 0 auto;
    }

    .login-box.login {
      height: auto;
      min-height: 330px;
    }

    .login-box .bg {
      width: 40%;
      min-width: 120px;
      height: 43px;
      position: absolute;
      z-index: 1;
      background-color: #fff;
      transition: transform .5s ease;
      left: 0;
    }
    .login-box .bgb {
      width: 100%;
      height: 43px;
      position: absolute;
      background-color: #bddbf1;
    }

    .login-box.register .bg {
      transform: translateX(150%);
    }

    .login-box.register {
      height: auto;
      min-height: 490px;
    }

    .login-box.register {
      height: 490px;
    }

    /* ================= Tabs ================= */
    .tab-nav {
      display: flex;
      justify-content: space-between;
      position: relative;
      z-index: 2;
    }

    .tab-nav a {
      font-size: 18px;
      cursor: pointer;
      color: rgba(141, 143, 145, 1);
      margin: 10px 40px 10px;
    }

    /* ================= Pane ================= */

    /* ================= 表单动画系统（统一） ================= */
    .form-animate {
      opacity: 0;
      transform: translateY(20px);
    }

    .form-animate.show {
      animation: fadeUp .4s ease forwards;
    }

    @keyframes fadeUp {
      to {
        opacity: 1;
        transform: translateY(0);
      }
    }

    .form-item {
      position: relative;
      margin: 12px 40px 0;
      padding-bottom: 16px;
      opacity: 0;
      transform: translateY(10px);
    }

    .form-item .iconfont {
      display: block;
      width: 44px;
      height: 44px;
      position: absolute;
      font-size: 20px;
      top: 0;
      left: 0;
      text-align: center;
      line-height: 44px;
    }

    .form-item.btn {
      margin: 26px 0 0 0;
      width: 100%;
      padding: 0 40px;
      padding-bottom: 0;
    }

    .form-meta {
      margin: 6px 40px 0;
      display: flex;
      justify-content: space-between;
      align-items: center;
      font-size: 14px;
    }

    .agreement-link,
    .forgot-link {
      color: rgba(141, 143, 145, 1);
      text-decoration: none;
    }

    .agreement-link:hover,
    .forgot-link:hover {
      text-decoration: underline;
    }

    .icon-yanjing_yincang_o {
      z-index: 999;
    }

    .icon-yanjing_xianshi_o{
      z-index: 999;
    }


    .form-animate.show .form-item {
      animation: itemFade .35s ease forwards;
    }

    .form-animate.show .form-item:nth-child(1) {
      animation-delay: .05s
    }

    .form-animate.show .form-item:nth-child(2) {
      animation-delay: .12s
    }

    .form-animate.show .form-item:nth-child(3) {
      animation-delay: .19s
    }

    .form-animate.show .form-item:nth-child(4) {
      animation-delay: .26s
    }

    .form-animate.show .form-item:nth-child(5) {
      animation-delay: .33s
    }

    @keyframes itemFade {
      to {
        opacity: 1;
        transform: translateY(0);
      }
    }

    /* ================= 表单样式 ================= */
    .form-item span {
      position: absolute;
      left: 10px;
      top: 12px;
      color: #666;
    }

    .form-item input {
      width: 100%;
      height: 44px;
      padding-left: 44px;
      border: 1px solid #e4e4e4;
      outline: #bddbf1;
      box-sizing: border-box;
    }

    .form-item input.password-input {
      padding-right: 64px;
    }

    .password-toggle {
      position: absolute;
      right: 10px;
      top: 50%;
      transform: translateY(-50%);
      width: 44px;
      height: 44px;
      padding: 0;
      border: none;
      background: transparent;
      cursor: pointer;
      color: rgba(141, 143, 145, 1);
      font-size: 18px;
      display: flex;
      align-items: center;
      justify-content: center;
    }
    
    .password-toggle i {
      display: block;
      font-size: 18px;
    }
    .form-item .error {
      position: absolute;
      font-style: normal;
      font-size: 13px;
      left: 40px;
      bottom: 0;
      color: #d82d2d;
      transition: opacity 0.3s ease;
      opacity: 0;
    }

    .submit,
    .dl {
      width: 100%;
      height: 44px;
      margin: 0 ;
      background: #bddbf1;
      color: rgba(141, 143, 145, 1);
      font-size: clamp(16px, 2vw, 18px);
      border: none;
      cursor: pointer;
      box-sizing: border-box;
    }

    .captcha-row {
      display: flex;
      align-items: center;
      gap: 8px;
    }

    .password-toggle{
      top: 40%;
    }

    .captcha-row input {
      flex: 1;
      width: auto;
    }

    .captcha-btn {
      min-width: 100px;
      width: auto;
      font-size: clamp(12px, 1.5vw, 14px);
      padding: 0;
      white-space: nowrap;
    }

    /* ================= Footer ================= */
    .login-footer {
      width: 100%;
      padding: 30px 0;
      text-align: center;
      background: transparent;
      margin-top: 40px;
    }

    .contact-admin {
      cursor: pointer;
      color: #8d8f91;
      font-size: 14px;
      transition: all 0.3s ease;
      position: relative;
      display: inline-block;
      padding: 8px 16px;
      border-radius: 6px;
    }

    .contact-admin:hover {
      background-color: #d8d8d8;
      color: #555;
      transform: translateY(-2px);
      box-shadow: 0 2px 8px rgba(0, 0, 0, 0.1);
    }

    /* ================= 用户协议弹窗 ================= */
    .agreement-dialog-overlay {
      position: fixed;
      top: 0;
      left: 0;
      right: 0;
      bottom: 0;
      background-color: rgba(0, 0, 0, 0.5);
      display: flex;
      justify-content: center;
      align-items: center;
      z-index: 9999;
      animation: fadeIn 0.3s ease;
    }

    @keyframes fadeIn {
      from { opacity: 0; }
      to { opacity: 1; }
    }

    .agreement-dialog {
      background: white;
      width: 90%;
      max-width: 600px;
      max-height: 80vh;
      border-radius: 12px;
      box-shadow: 0 10px 40px rgba(0, 0, 0, 0.3);
      display: flex;
      flex-direction: column;
      animation: slideUp 0.3s ease;
    }

    @keyframes slideUp {
      from {
        opacity: 0;
        transform: translateY(30px);
      }
      to {
        opacity: 1;
        transform: translateY(0);
      }
    }

    .agreement-header {
      padding: 20px 24px;
      border-bottom: 1px solid #e1e5e9;
      display: flex;
      justify-content: space-between;
      align-items: center;
    }

    .agreement-header h3 {
      margin: 0;
      font-size: 20px;
      color: #2c3e50;
    }

    .close-btn {
      background: none;
      border: none;
      font-size: 32px;
      color: #8d8f91;
      cursor: pointer;
      line-height: 1;
      padding: 0;
      width: 32px;
      height: 32px;
      display: flex;
      align-items: center;
      justify-content: center;
      transition: color 0.2s;
    }

    .close-btn:hover {
      color: #2c3e50;
    }

    .agreement-content {
      padding: 24px;
      overflow-y: auto;
      flex: 1;
      line-height: 1.8;
      color: #555;
    }
    .agreement-content h4 {
      color: #2c3e50;
      margin-top: 20px;
      margin-bottom: 12px;
      font-size: 16px;
    }

    .agreement-content h4:first-child {
      margin-top: 0;
    }

    .agreement-content p {
      margin: 8px 0;
      text-align: justify;
    }

    .agreement-footer {
      margin-top: 30px;
      padding-top: 20px;
      border-top: 2px solid #bddbf1;
      text-align: center;
    }

    .agreement-footer p {
      margin: 8px 0;
      font-size: 14px;
    }

    .agreement-footer strong {
      color: #2c3e50;
    }

    .agreement-actions {
      padding: 16px 24px;
      border-top: 1px solid #e1e5e9;
      display: flex;
      justify-content: center;
    }

    .btn-agree {
      padding: 12px 40px;
      background: #bddbf1;
      color: #555;
      border: none;
      border-radius: 8px;
      font-size: 16px;
      font-weight: 600;
      cursor: pointer;
      transition: all 0.3s ease;
    }

    .btn-agree:hover:not(.disabled) {
      background: rgb(142, 187, 233);
      transform: translateY(-2px);
      box-shadow: 0 4px 12px rgba(0, 0, 0, 0.15);
    }

    .btn-agree.disabled {
      background: #e1e5e9;
      color: #8d8f91;
      cursor: not-allowed;
    }

    /* ================= 响应式设计 ================= */
    @media (max-width: 1200px) {
      .login-header {
        width: 95%;
      }
      
      .login-main .wrapper {
        flex-direction: column;
        align-items: center;
      }
      
      .display-box {
        position: relative;
        max-width: 100%;
        text-align: center;
      }
      
      .login-box {
        position: relative;
        margin-top: 20px;
      }
    }

    @media (max-width: 768px) {
      .login-page {
        margin-top: 20px;
      }
      
      .login-header {
        flex-direction: column;
        gap: 20px;
        padding: 10px;
      }
      
      .nav-link {
        width: 100%;
        max-width: 200px;
      }
      
      .split-text span {
        font-size: clamp(40px, 10vw, 90px);
      }
      
      .form-item {
        margin: 12px 20px 0;
      }
      
      .form-meta {
        flex-direction: column;
        gap: 8px;
        align-items: flex-start;
      }
      
      .tab-nav a {
        margin: 10px 20px;
      }
    }

    @media (max-width: 480px) {
      .login-box {
        min-width: 100%;
      }
      
      .form-item input {
        font-size: 16px;
      }
      
      .agreement-dialog {
        width: 95%;
        max-height: 90vh;
      }
      
      .agreement-content {
        padding: 16px;
      }
      
      .btn-agree {
        padding: 10px 20px;
        font-size: 14px;
      }
    }
</style>
