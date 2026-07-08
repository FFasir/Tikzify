<template>
  <!-- 桌面版本 -->
  <div class="right desktop-view">
    <div class="top">
      <div class="logo">logo</div>
      <h3>{{ title }}</h3>
      <div class="content">{{ content }}</div>
    </div>
    <div class="bottom">
      <ul>
        <li :class="[{active: route.path === '/'}, {'flip-from-home': isFlipFromHome}, 'home-item']">
          <router-link to="/" class="back">
            <span class="iconfont icon-shouye"></span>
            <i>首页</i>
            <span class="iconfont icon-fanhui ico"></span>
          </router-link>
          <router-link to="/" class="front">
            <span class="iconfont icon-shouye"></span>
            <i>Home</i>
            <span class="iconfont icon-fanhui ico"></span>
          </router-link>
        </li>

        <li :class="[{active: route.path.startsWith('/painting')}, {'flip-from-excalidraw': isFlipFromExcalidraw}, 'painting-item']">
          <router-link to="/painting" class="back">
            <span class="iconfont icon-icon"></span>
            <i>绘制草图</i>
            <span class="iconfont icon-fanhui ico"></span>
          </router-link>
          <router-link to="/painting" class="front">
            <span class="iconfont icon-icon"></span>
            <i>Painting Online</i>
            <span class="iconfont icon-fanhui ico"></span>
          </router-link>
        </li>

        <li :class="[{active: route.path.startsWith('/sketches')}, {'flip-from-sketches': isFlipFromSketches}]">
          <router-link to="/sketches" class="back">
            <span class="iconfont icon-shouye2"></span>
            <i>我的草图</i>
            <span class="iconfont icon-fanhui ico"></span>
          </router-link>
          <router-link to="/sketches" class="front">
            <span class="iconfont icon-shouye2"></span>
            <i>My Sketch</i>
            <span class="iconfont icon-fanhui ico"></span>
          </router-link>
        </li>

        <li :class="[{active: route.path.startsWith('/examples')}, {'flip-from-examples': isFlipFromExamples}]">
          <router-link to="/examples" class="back">
            <span class="iconfont icon-shouye1"></span>
            <i>示例库</i>
            <span class="iconfont icon-fanhui ico"></span>
          </router-link>
          <router-link to="/examples" class="front">
            <span class="iconfont icon-shouye1"></span>
            <i>Example of Tikz</i>
            <span class="iconfont icon-fanhui ico"></span>
          </router-link>
        </li>

        <li v-if="isLoggedIn" :class="[{active: route.path.startsWith('/settings')}]">
          <router-link to="/settings" class="back">
            <span class="iconfont icon-shouye6"></span>
            <i>设置</i>
            <span class="iconfont icon-fanhui ico"></span>
          </router-link>
          <router-link to="/settings" class="front">
            <span class="iconfont icon-shouye6"></span>
            <i>Settings</i>
            <span class="iconfont icon-fanhui ico"></span>
          </router-link>
        </li>

        <li v-if="canSeeAdmin" :class="[{active: route.path.startsWith('/admin')}]">
          <router-link to="/admin" class="back">
            <span class="iconfont icon-aifuzhushenpian"></span>
            <i>管理后台</i>
            <span class="iconfont icon-fanhui ico"></span>
          </router-link>
          <router-link to="/admin" class="front">
            <span class="iconfont icon-aifuzhushenpian"></span>
            <i>Admin</i>
            <span class="iconfont icon-fanhui ico"></span>
          </router-link>
        </li>
      </ul>
    </div>
  </div>

  <!-- 移动/平板版本 -->
  <div class="right mobile-view">
    <button 
      class="menu-toggle" 
      @click="isMobileMenuOpen = !isMobileMenuOpen"
      :aria-label="isMobileMenuOpen ? '关闭菜单' : '打开菜单'"
    >
      <span class="iconfont icon-shouye"></span>
      <span class="menu-icon">☰</span>
    </button>

    <!-- 移动菜单弹窗 -->
    <transition name="slide-menu">
      <div v-if="isMobileMenuOpen" class="mobile-menu">
        <div class="mobile-menu-header">
          <h3>菜单</h3>
          <button 
            class="close-btn" 
            @click="isMobileMenuOpen = false"
            aria-label="关闭菜单"
          >
            ✕
          </button>
        </div>
        <ul class="mobile-menu-list">
          <li :class="{active: route.path === '/'}">
            <router-link to="/" @click="isMobileMenuOpen = false">
              <span class="iconfont icon-shouye"></span>
              <span>首页 / Home</span>
            </router-link>
          </li>

          <li :class="{active: route.path.startsWith('/painting')}">
            <router-link to="/painting" @click="isMobileMenuOpen = false">
              <span class="iconfont icon-icon"></span>
              <span>绘制草图 / Painting Online</span>
            </router-link>
          </li>

          <li :class="{active: route.path.startsWith('/sketches')}">
            <router-link to="/sketches" @click="isMobileMenuOpen = false">
              <span class="iconfont icon-shouye2"></span>
              <span>我的草图 / My Sketch</span>
            </router-link>
          </li>

          <li :class="{active: route.path.startsWith('/examples')}">
            <router-link to="/examples" @click="isMobileMenuOpen = false">
              <span class="iconfont icon-shouye1"></span>
              <span>示例库 / Example of Tikz</span>
            </router-link>
          </li>

          <li v-if="isLoggedIn" :class="{active: route.path.startsWith('/settings')}">
            <router-link to="/settings" @click="isMobileMenuOpen = false">
              <span class="iconfont icon-shouye6"></span>
              <span>设置 / Settings</span>
            </router-link>
          </li>

          <li v-if="canSeeAdmin" :class="{active: route.path.startsWith('/admin')}">
            <router-link to="/admin" @click="isMobileMenuOpen = false">
              <span class="iconfont icon-aifuzhushenpian"></span>
              <span>管理后台 / Admin</span>
            </router-link>
          </li>
        </ul>
      </div>
    </transition>

    <!-- 菜单背景遮罩 -->
    <transition name="fade">
      <div 
        v-if="isMobileMenuOpen" 
        class="menu-overlay" 
        @click="isMobileMenuOpen = false"
      ></div>
    </transition>
  </div>
</template>

<script setup>
import { computed, ref, defineProps } from 'vue'
import { useRoute } from 'vue-router'
import { useAuthStore } from '@/store'

const props = defineProps({
  activeMenu: { type: String, default: '' },
  isFlipFromHome: { type: Boolean, default: false },
  isFlipFromSketches: { type: Boolean, default: false },
  isFlipFromExamples: { type: Boolean, default: false },
  isFlipFromExcalidraw: { type: Boolean, default: false },
  title: { type: String, default: '我的草稿箱' },
  content: { type: String, default: '草图管理' }
})

const route = useRoute()
const authStore = useAuthStore()
const isMobileMenuOpen = ref(false)

const isLoggedIn = computed(() => {
  return !!authStore.isLoggedIn
})

const canSeeAdmin = computed(() => {
  return !!authStore.isLoggedIn && authStore.currentUser?.role === 'admin'
})
</script>

<style scoped>
/* 从页面抽离出的侧边栏样式（保留动画与交互） */

li {
  list-style: none;
}

.right {
  width: 200px;
  background-color: #bddbf1;
  box-shadow: 0 2px 8px rgba(0,0,0,0.15);
  display: flex;
  flex-direction: column;
  overflow: hidden;
}

.top {
  height: 120px;
  display: flex;
  flex-direction: column;
  align-items: center;
  padding-top: 15px;
  background-color: #bddbf1;
}

.logo {
  height: 40px;
  width: 200px;
  font-size: 0;
  color: rgba(141, 143, 145, 1);
  background: url(./logo2.png) no-repeat center center;
  background-size: 50%;
  margin-top: 10px;
  margin-bottom: 5px;
}

.top h3 {
  color: rgba(141, 143, 145, 1);
  text-align: center;
  font-weight: 500;
  font-size: 18px;
}

.content {
  color: rgba(141, 143, 145, 1);
  text-align: center;
  font-size: 12px;
}

.bottom {
  flex: 1;
  padding: 10px 0;
}

.bottom ul {
  display: flex;
  flex-direction: column;
}

.bottom li {
  height: 60px;
  position: relative;
  transform-style: preserve-3d;
  transition: all 0.5s;
}

/* 当需要从页面主动触发旋转到 90deg（短时动画）时使用此类 */
.bottom li.rotate-to-90 {
  transform: rotateY(90deg);
  transition: transform 0.5s ease-out;
}

.bottom li .back,
.bottom li .front {
  display: flex;
  align-items: center;
  width: 200px;
  height: 60px;
  padding-left: 20px;
  position: absolute;
  text-decoration: none;
  color: inherit;
}

/* 鼠标样式提示可点击 */
.bottom li { cursor: pointer; }

.bottom li .front {
  background-color: #d8d8d8;
  transform: rotateY(-90deg) translateZ(100px);
}

.bottom li .back {
  background-color: #bddbf1;
  transform: translateZ(100px);
}

.bottom li i {
  flex: 1;
}

.bottom li .ico {
  transform: rotate(180deg);
  font-size: 13px;
}

.bottom li span {
  font-size: 18px;
  color: rgba(141, 143, 145, 1);
  display: inline-block;
  margin-right: 15px;
}

.bottom li i {
  font-style: normal;
  color: rgba(141, 143, 145, 1);
  font-size: 16px;
}

.bottom li:hover {
  transform: rotateY(90deg);
}

/* active 用稳定高亮，不使用翻转，避免某些情况下文字/面不可见 */
.bottom li.active .back {
  background-color: #d8d8d8;
}

/* 翻转入场动画 */
.bottom li.flip-from-home {
  animation: flipFromHome 0.5s ease-out;
}
.bottom li.flip-from-sketches {
  animation: flipFromSketches 0.5s ease-out;
}
.bottom li.flip-from-examples {
  animation: flipFromExamples 0.5s ease-out;
}
.bottom li.flip-from-excalidraw {
  animation: flipFromExcalidraw 0.5s ease-out;
}

@keyframes flipFromHome {
  0% { transform: rotateY(90deg); }
  100% { transform: rotateY(0); }
}

@keyframes flipFromSketches {
  0% { transform: rotateY(90deg); }
  100% { transform: rotateY(0); }
}

@keyframes flipFromExamples {
  0% { transform: rotateY(90deg); }
  100% { transform: rotateY(0); }
}

@keyframes flipFromExcalidraw {
  0% { transform: rotateY(90deg); }
  100% { transform: rotateY(0); }
}

/* 桌面版本 */
.desktop-view {
  display: flex;
}

.mobile-view {
  display: none;
}

/* 过渡动画 */
.slide-menu-enter-active,
.slide-menu-leave-active {
  transition: transform 0.3s ease;
}

.slide-menu-enter-from {
  transform: translateX(100%);
}

.slide-menu-leave-to {
  transform: translateX(100%);
}

.fade-enter-active,
.fade-leave-active {
  transition: opacity 0.3s ease;
}

.fade-enter-from,
.fade-leave-to {
  opacity: 0;
}

/* 响应式：宽度小于1200px时，显示移动版本 */
@media (max-width: 1200px) {
  .desktop-view {
    display: none;
  }

  .mobile-view {
    display: block;
    background: transparent;
    box-shadow: none;
    width: auto;
  }

  .menu-toggle {
    position: fixed;
    top: 95px;
    right: 15px;
    width: 50px;
    height: 50px;
    background-color: #bddbf1;
    border: 2px solid rgba(141, 143, 145, 0.3);
    border-radius: 8px;
    cursor: pointer;
    display: flex;
    align-items: center;
    justify-content: center;
    font-size: 24px;
    color: rgba(141, 143, 145, 1);
    box-shadow: 0 2px 8px rgba(0, 0, 0, 0.15);
    z-index: 98;
    transition: all 0.3s ease;
  }

  .menu-toggle .iconfont {
    display: none;
  }

  .menu-toggle:hover {
    background-color: #d8d8d8;
    border-color: rgba(141, 143, 145, 0.5);
  }

  .menu-icon {
    font-size: 20px;
    line-height: 1;
  }

  .menu-overlay {
    position: fixed;
    top: 0;
    left: 0;
    right: 0;
    bottom: 0;
    background-color: rgba(0, 0, 0, 0.5);
    z-index: 99;
  }

  .mobile-menu {
    position: fixed;
    top: 0;
    right: 0;
    width: 280px;
    height: 100vh;
    background-color: #bddbf1;
    box-shadow: -2px 0 8px rgba(0, 0, 0, 0.15);
    display: flex;
    flex-direction: column;
    z-index: 100;
    overflow-y: auto;
  }

  .mobile-menu-header {
    display: flex;
    justify-content: space-between;
    align-items: center;
    padding: 15px 20px;
    border-bottom: 1px solid rgba(141, 143, 145, 0.2);
  }

  .mobile-menu-header h3 {
    margin: 0;
    color: rgba(141, 143, 145, 1);
    font-size: 18px;
    font-weight: 500;
  }

  .close-btn {
    background: none;
    border: none;
    font-size: 24px;
    color: rgba(141, 143, 145, 1);
    cursor: pointer;
    padding: 0;
    width: 30px;
    height: 30px;
    display: flex;
    align-items: center;
    justify-content: center;
    transition: color 0.3s ease;
  }

  .close-btn:hover {
    color: rgba(141, 143, 145, 0.7);
  }

  .mobile-menu-list {
    flex: 1;
    display: flex;
    flex-direction: column;
    padding: 10px 0;
  }

  .mobile-menu-list li {
    height: auto;
    padding: 0;
    border-bottom: 1px solid rgba(141, 143, 145, 0.1);
  }

  .mobile-menu-list li:last-child {
    border-bottom: none;
  }

  .mobile-menu-list li.active a {
    background-color: #d8d8d8;
  }

  .mobile-menu-list li a {
    display: flex;
    align-items: center;
    padding: 15px 20px;
    text-decoration: none;
    color: rgba(141, 143, 145, 1);
    transition: background-color 0.3s ease;
  }

  .mobile-menu-list li a:hover {
    background-color: #d0d0d0;
  }

  .mobile-menu-list li a span:first-child {
    font-size: 18px;
    margin-right: 12px;
  }

  .mobile-menu-list li a span:last-child {
    font-size: 14px;
    flex: 1;
  }
}

</style>
