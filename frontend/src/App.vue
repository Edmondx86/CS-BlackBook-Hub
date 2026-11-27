<script setup>
// 全局外壳：只负责布局骨架 —— 顶部导航 + 页面挂载点。
// 页头本身（logo / 菜单 / 章节下拉 / 主题切换 / 背景规则）已抽离到 components/Navbar.vue。
import { computed } from 'vue'
import { useRoute } from 'vue-router'
import Navbar from './components/Navbar.vue'

const route = useRoute()
const isHome = computed(() => route.path === '/')
const isAbout = computed(() => route.path === '/about')
</script>

<template>
  <div class="flex h-screen flex-col text-primary antialiased">
    <!-- 顶部导航：说明页（/about）不显示页头 -->
    <Navbar v-if="!isAbout" />

    <!-- 非首页占位：顶开固定页头的高度，避免内容被遮挡 -->
    <div v-if="!isHome && !isAbout" class="h-16 shrink-0" aria-hidden="true"></div>

    <!-- 页面挂载点 -->
    <main class="min-h-0 flex-1 overflow-hidden">
      <router-view />
    </main>
  </div>
</template>
