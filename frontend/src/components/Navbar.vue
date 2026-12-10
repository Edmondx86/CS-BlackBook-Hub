<script setup>
import { onMounted, ref } from 'vue'

const chapters = ref([])
const chapterMenu = ref(null)

onMounted(async () => {
  try {
    const response = await fetch(`${import.meta.env.VITE_API_BASE ?? ''}/api/v1/chapters`)
    if (response.ok) chapters.value = await response.json()
  } catch {
    // 章节列表加载失败时，仍可直接进入课程目录。
  }
})

function closeChapterMenu() {
  chapterMenu.value.open = false
}

function closeAfterFocusLeaves(event) {
  if (!chapterMenu.value.contains(event.relatedTarget)) closeChapterMenu()
}

function closeWithEscape() {
  closeChapterMenu()
  chapterMenu.value.querySelector('summary').focus()
}
</script>

<template>
  <header class="site-header">
    <div class="site-header-inner">
      <RouterLink to="/" class="site-identity">
        <span class="site-mark" aria-hidden="true">C<span></span></span>
        <span>CS-BlackBook-Hub</span>
      </RouterLink>

      <nav class="site-nav" aria-label="主导航">
        <details ref="chapterMenu" class="relative" @focusout="closeAfterFocusLeaves" @keydown.esc.stop="closeWithEscape">
          <summary class="site-nav-item">课程 <span class="site-caret" aria-hidden="true"></span></summary>
          <div class="chapter-menu">
            <RouterLink to="/chapters" class="chapter-menu-title" @click="closeChapterMenu">
              《计算机网络：自顶向下方法》
            </RouterLink>
            <div v-if="chapters.length" class="chapter-menu-list">
              <RouterLink v-for="chapter in chapters" :key="chapter.id" :to="`/chapters/${chapter.id}`" @click="closeChapterMenu">
                <span class="chapter-number">{{ chapter.number }}</span>
                <span>{{ chapter.title }}</span>
              </RouterLink>
            </div>
            <RouterLink to="/csapp" class="chapter-menu-upcoming" @click="closeChapterMenu">
              《深入理解计算机系统》<span>开发中</span>
            </RouterLink>
          </div>
        </details>
        <RouterLink to="/about" class="site-nav-item">关于 <span class="site-nav-arrow" aria-hidden="true">↗</span></RouterLink>
      </nav>
    </div>
  </header>
</template>

<style scoped>
.site-header {
  z-index: 50;
  flex: none;
  border-bottom: 1px solid rgb(var(--border));
  background: rgb(var(--bg-header));
}

.site-header-inner {
  display: flex;
  width: min(calc(100% - var(--site-gutter) * 2), 1440px);
  height: 4.25rem;
  align-items: center;
  justify-content: space-between;
  gap: 0.5rem;
  margin-inline: auto;
}

.site-identity,
.site-nav,
.site-nav-item {
  display: flex;
  align-items: center;
}

.site-identity {
  gap: 0.625rem;
  font-family: 'Geist Variable', var(--font-sans);
  font-size: 0.9375rem;
  font-weight: 650;
  letter-spacing: -0.025em;
  white-space: nowrap;
}

.site-mark {
  display: inline-flex;
  width: 1.65rem;
  height: 1.65rem;
  align-items: center;
  justify-content: center;
  background: rgb(var(--brand));
  color: rgb(var(--text-inverse));
  font-family: var(--font-mono);
  font-size: 0.95rem;
  font-weight: 800;
}

.site-mark span {
  width: 0.2rem;
  height: 0.2rem;
  align-self: flex-end;
  margin-bottom: 0.46rem;
  background: currentColor;
}

.site-nav {
  gap: clamp(0.625rem, 2.7vw, 2.75rem);
}

.site-nav-item {
  min-height: 2.75rem;
  gap: 0.45rem;
  color: rgb(var(--text-secondary));
  font-size: 0.875rem;
  cursor: pointer;
  list-style: none;
}

.site-nav-item::-webkit-details-marker {
  display: none;
}

.site-nav-item:hover,
details[open] > .site-nav-item {
  color: rgb(var(--brand-light));
}

.site-caret {
  width: 0.34rem;
  height: 0.34rem;
  margin-top: -0.2rem;
  border-right: 1px solid currentColor;
  border-bottom: 1px solid currentColor;
  transform: rotate(45deg);
}

details[open] .site-caret {
  margin-top: 0.2rem;
  transform: rotate(225deg);
}

.site-nav-arrow,
.chapter-number {
  color: rgb(var(--brand));
}

.chapter-menu {
  position: absolute;
  top: calc(100% + 0.375rem);
  right: 0;
  width: min(19rem, calc(100vw - var(--site-gutter) * 2));
  padding: 0.4rem;
  border: 1px solid rgb(var(--border-strong));
  background: rgb(var(--bg-card));
  box-shadow: 0 1.25rem 2.5rem rgb(0 0 0 / 0.25);
  font-size: 0.8125rem;
}

.chapter-menu a {
  display: flex;
  align-items: baseline;
  gap: 0.55rem;
  padding: 0.625rem 0.65rem;
}

.chapter-menu a:hover {
  background: rgb(var(--bg-elevated));
  color: rgb(var(--text-primary));
}

.chapter-menu-title {
  color: rgb(var(--brand));
  font-weight: 600;
}

.chapter-menu-list {
  max-height: min(19rem, 50dvh);
  overflow: auto;
  border-top: 1px solid rgb(var(--border));
  color: rgb(var(--text-secondary));
}

.chapter-menu-upcoming {
  border-top: 1px solid rgb(var(--border));
  color: rgb(var(--text-muted));
}

.chapter-menu-upcoming span {
  white-space: nowrap;
}

@media (max-width: 560px) {
  .site-header-inner {
    position: relative;
    height: 3.75rem;
  }

  .site-identity {
    gap: 0.5rem;
    font-size: 0.8125rem;
  }

  .site-nav details {
    position: static;
  }

  .site-nav-item {
    gap: 0.3rem;
    font-size: 0.8125rem;
  }

  .chapter-menu {
    top: 100%;
  }
}
</style>
