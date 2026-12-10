<script setup>
import { nextTick, onBeforeUnmount, ref, watch } from 'vue'
import HomeHero from '../components/HomeHero.vue'
import HomeLearningCarousel from '../components/HomeLearningCarousel.vue'
import Roadmap from '../components/Roadmap.vue'
import { tools } from '../data/tools'

/* ==========================================================================
   支持本站：收款码弹窗（微信 + 支付宝两张并排）
   --------------------------------------------------------------------------
   图片约定：frontend/public/images/donate-wechat.png 与 donate-alipay.png。
   部署时图片可能尚未就位，此时该槽位的 <img> 的 @error 触发降级文案（不显示
   破图图标）；每次打开都会重置全部失败状态，所以之后把图片放进去，重新打开
   弹窗即可正常显示。两个槽位各自独立记录失败状态，因此可以出现
   “微信正常、支付宝降级”这种组合，不会因为一张缺失就把整个弹窗变成提示。
   ========================================================================== */
const donateOpen = ref(false)

// 收款码路径必须走 JS 常量 + :src 动态绑定：如果写成静态 src="/images/donate-wechat.png"，
// Vite 会在构建期尝试解析这两个尚不存在的文件并直接构建失败（Rollup failed to resolve
// import），@error 降级根本轮不到生效。
const donateWechatSrc = '/images/donate-wechat.png'
const donateAlipaySrc = '/images/donate-alipay.png'

// 两个槽位：标签放在图片下方，src 全部来自上面的常量。
const donateSlots = [
  { key: 'wechat', label: '微信', src: donateWechatSrc },
  { key: 'alipay', label: '支付宝', src: donateAlipaySrc },
]

// 按槽位 key 记录加载失败状态：{ wechat: false, alipay: false }。
const donateQrFailed = ref(Object.fromEntries(donateSlots.map((slot) => [slot.key, false])))
const donateTrigger = ref(null) // 触发按钮：关闭后把焦点还给它
const donateCloseBtn = ref(null) // 关闭按钮：打开后焦点移到这里
const scrollRoot = ref(null) // 首页真正的滚动容器（见模板根节点）

// 打开前的 overflow 快照，关闭 / 卸载时原样恢复，避免把页面锁死。
let bodyOverflowBefore = ''
let rootOverflowBefore = ''

// 打开时禁止背景滚动：任务要求锁 body；而首页的实际滚动发生在根节点
// （.h-full.overflow-y-auto）上，只锁 body 挡不住背景滚动，所以两者一起锁。
function lockScroll() {
  bodyOverflowBefore = document.body.style.overflow
  document.body.style.overflow = 'hidden'
  if (scrollRoot.value) {
    rootOverflowBefore = scrollRoot.value.style.overflow
    scrollRoot.value.style.overflow = 'hidden'
  }
}

function unlockScroll() {
  document.body.style.overflow = bodyOverflowBefore
  if (scrollRoot.value) scrollRoot.value.style.overflow = rootOverflowBefore
}

function onDonateKeydown(e) {
  if (e.key === 'Escape') closeDonate()
}

function openDonate() {
  // 每次打开都重置两个槽位的失败状态：之后把图片放进去，重开弹窗即可正常显示。
  for (const slot of donateSlots) donateQrFailed.value[slot.key] = false
  donateOpen.value = true
}

function closeDonate() {
  donateOpen.value = false
}

// 打开：锁滚动 + Esc 监听 + 焦点移到关闭按钮；关闭：解锁 + 交还焦点。
watch(donateOpen, async (open) => {
  if (open) {
    lockScroll()
    document.addEventListener('keydown', onDonateKeydown)
    await nextTick()
    donateCloseBtn.value?.focus()
  } else {
    document.removeEventListener('keydown', onDonateKeydown)
    unlockScroll()
    donateTrigger.value?.focus()
  }
})

// 组件卸载（例如切换路由）时兜底：解除监听并恢复 overflow，不留副作用。
onBeforeUnmount(() => {
  document.removeEventListener('keydown', onDonateKeydown)
  unlockScroll()
})

</script>

<template>
  <div id="home-top" ref="scrollRoot" class="home-scroll h-full overflow-y-auto">
    <HomeHero />

    <!-- ======================= 学习路线图 ======================= -->
    <section id="learning-roadmap" class="home-section" tabindex="-1" aria-labelledby="learning-roadmap-title">
      <h2 id="learning-roadmap-title" class="home-section-title">学习路线</h2>
      <p class="mt-3 text-base text-tertiary">自顶向下，从应用层一路探到底层的比特传输。</p>
      <Roadmap class="mt-8" />
      <RouterLink to="/chapters/ch1" class="mt-6 inline-flex items-center gap-3 border-b border-brand/50 pb-2 text-sm font-semibold text-brand transition hover:text-brand-light">
        从第一章开始 <span aria-hidden="true">↗</span>
      </RouterLink>
    </section>

    <!-- ======================= 常见工具 ======================= -->
    <section class="home-section">
      <h2 class="home-section-title">常见工具</h2>
      <p class="mt-3 text-base text-tertiary">四个好帮手，覆盖抓包、诊断、编程与仿真。</p>

      <div class="mt-8 grid grid-cols-1 gap-6 md:grid-cols-10">
        <RouterLink
          v-for="(tool, i) in tools"
          :key="tool.title"
          :to="tool.route"
          class="group relative flex min-h-[300px] flex-col overflow-hidden rounded-xl border border-cardline bg-card/40 transition-colors hover:border-brand/40"
          :class="i === 0 || i === 3 ? 'md:col-span-3' : 'md:col-span-7'"
        >
          <!-- 网络诊断工具（MTR）sprite 背景（悬停播放帧动画） -->
          <div v-if="i === 0" class="mtr-sprite pointer-events-none absolute inset-0 z-0"></div>

          <!-- Wireshark sprite 背景（悬停播放帧动画） -->
          <div v-if="i === 1" class="ws-sprite pointer-events-none absolute inset-0 z-0"></div>

          <!-- Socket sprite 背景（悬停播放帧动画） -->
          <div v-if="i === 2" class="socket-sprite pointer-events-none absolute inset-0 z-0"></div>

          <!-- Cisco Packet Tracer sprite 背景（悬停播放帧动画） -->
          <div v-if="i === 3" class="cisco-sprite pointer-events-none absolute inset-0 z-0"></div>

          <!-- 图标（顶部） -->
          <div class="relative z-10 p-6 pb-0">
            <div
              class="origin-left text-brand transition-transform duration-300 ease-in-out group-hover:scale-75"
              v-html="tool.icon"
            ></div>
          </div>

          <!-- 文字（底部，下半部分） -->
          <div class="relative z-10 mt-auto p-6">
            <h3 class="text-left text-xl font-semibold text-secondary transition-colors group-hover:text-brand-light">{{ tool.title }}</h3>
            <p class="mt-1 max-w-lg text-left text-sm leading-relaxed text-muted">{{ tool.desc }}</p>
            <span class="mt-3 inline-flex items-center gap-2 text-sm font-medium text-brand opacity-0 transition-opacity duration-300 group-hover:opacity-100">
              了解更多
              <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M5 12h14"></path><path d="m12 5 7 7-7 7"></path></svg>
            </span>
          </div>

          <!-- 悬停高亮层 -->
          <div class="pointer-events-none absolute inset-0 transform-gpu transition-all duration-300 group-hover:bg-brand/5"></div>
        </RouterLink>
      </div>
    </section>

    <HomeLearningCarousel />

    <!-- ======================= 开源与致谢 ======================= -->
    <section class="home-section">
      <h2 class="text-3xl font-bold text-primary">开源与致谢</h2>
      <p class="mt-3 max-w-4xl text-base text-tertiary">
        本站部分优质教学材料与实验设计借鉴了 GitHub 开源项目
        <a
          href="https://github.com/moranzcw/Computer-Networking-A-Top-Down-Approach-NOTES"
          target="_blank"
          rel="noopener"
          class="text-theme-light transition hover:underline"
        >Computer-Networking-A-Top-Down-Approach-NOTES</a>。
      </p>
      <ul class="mt-4 space-y-2 text-base text-tertiary">
        <li>
          <strong class="font-semibold text-primary">项目源码</strong>：
          <a href="https://github.com/Edmondx86/CS-BlackBook-Hub" target="_blank" rel="noopener noreferrer" class="text-theme-light transition hover:underline">GitHub 仓库</a>（欢迎 Star）
        </li>
        <li>
          <strong class="font-semibold text-primary">意见反馈</strong>：联系作者邮箱
          <code class="rounded bg-elevated px-1.5 py-0.5 text-sm">aide_0708@qq.com/aide0708@163.com</code>
        </li>
        <li>
          <strong class="font-semibold text-primary">支持本站</strong>：本站完全免费且由个人运维，如果对你有帮助，欢迎
          <button
            ref="donateTrigger"
            type="button"
            class="text-theme-light transition hover:underline"
            @click="openDonate"
          >请作者喝杯咖啡</button>！
        </li>
      </ul>
    </section>

    <!-- ======================= 页脚 ======================= -->
    <footer class="border-t border-line/60 px-6 py-10 text-center">
      <p class="text-xs text-muted">© 2026 CS-BlackBook-Hub · 基于《计算机网络：自顶向下方法》构建</p>
      <!--
        备案信息：两套系统各一个号，按要求在网站底部公示。
        · ICP 备案      → 工信部备案管理系统
        · 公安联网备案  → 全国互联网安全管理服务平台
        公安备案的官方片段还带一枚公安徽标图片（备案平台“已备案网站”详情里可下载），
        需要的话把图标放到 frontend/public/ 下，在下面那个链接里加 <img> 即可。
      -->
      <p class="mt-3 flex flex-wrap items-center justify-center gap-x-4 gap-y-1 text-xs text-faint">
        <a
          href="https://beian.miit.gov.cn/"
          target="_blank"
          rel="noopener noreferrer"
          class="transition hover:text-theme-light"
        >
          辽ICP备2026021355号
        </a>
        <a
          href="https://beian.mps.gov.cn/#/query/webSearch?code=21011202001420"
          target="_blank"
          rel="noopener noreferrer"
          class="transition hover:text-theme-light"
        >
          辽公网安备21011202001420号
        </a>
      </p>
    </footer>

    <!-- ======================= 收款码弹窗（Teleport 到 body，避免被父级裁切） ======================= -->
    <Teleport to="body">
      <!-- 遮罩：flex + overflow-y-auto + 卡片 m-auto，既能垂直居中，又不会在矮视口裁掉顶部 -->
      <div
        v-if="donateOpen"
        class="fixed inset-0 z-[100] flex overflow-y-auto bg-black/60 p-4 backdrop-blur-sm"
        @click.self="closeDonate"
      >
        <div
          role="dialog"
          aria-modal="true"
          aria-labelledby="donate-dialog-title"
          class="relative m-auto w-full max-w-md rounded-xl border border-line bg-card p-6 text-center text-primary shadow-2xl"
        >
          <button
            ref="donateCloseBtn"
            type="button"
            aria-label="关闭"
            class="absolute right-3 top-3 grid h-8 w-8 place-items-center rounded-lg text-muted transition hover:bg-elevated hover:text-primary"
            @click="closeDonate"
          >
            ✕
          </button>

          <h3 id="donate-dialog-title" class="text-xl font-semibold text-primary">请作者喝杯咖啡</h3>
          <p class="mt-2 text-sm text-muted">本站完全免费，由个人运维；如果对你有帮助，欢迎支持。</p>

          <!-- 收款码：微信 / 支付宝两个槽位，窄屏上下堆叠、宽屏并排；
               某个槽位的图片未就位时只有那一格降级为提示，不影响另一格。 -->
          <div class="mt-5 flex flex-col items-center justify-center gap-4 sm:flex-row sm:items-start">
            <div
              v-for="slot in donateSlots"
              :key="slot.key"
              class="flex w-full flex-col items-center sm:flex-1"
            >
              <img
                v-if="!donateQrFailed[slot.key]"
                :src="slot.src"
                :alt="`${slot.label}收款码`"
                class="w-full max-w-[200px] rounded border border-line/60 object-contain"
                @error="donateQrFailed[slot.key] = true"
              />
              <p
                v-else
                class="flex w-full max-w-[200px] min-h-[200px] items-center justify-center rounded border border-dashed border-line/60 bg-elevated/40 px-4 py-10 text-sm text-muted"
              >
                收款码准备中，稍后再来看看
              </p>
              <span class="mt-2 text-sm text-muted">{{ slot.label }}</span>
            </div>
          </div>
        </div>
      </div>
    </Teleport>

  </div>
</template>

<style scoped>
@media (prefers-reduced-motion: no-preference) {
  .home-scroll {
    scroll-behavior: smooth;
  }
}

.home-section {
  width: min(calc(100% - var(--site-gutter) * 2), 1440px);
  margin-inline: auto;
  padding-block: clamp(2.5rem, 5.5vw, 5.5rem);
}

.home-section + .home-section {
  border-top: 1px solid rgb(var(--border));
}

.home-section-title {
  font-size: clamp(1.75rem, 3.3vw, 3rem);
  font-weight: 650;
  line-height: 1.2;
}

/* Wireshark 卡片 sprite 背景：悬停播放帧动画，非悬停显示第一帧并调暗 */
.ws-sprite {
  background-image: url('/images/wireshark-sprite.png');
  background-size: auto 480px;
  background-position: -5667px center;
  background-repeat: no-repeat;
  filter: brightness(0.2);
  transition: filter 0.3s ease;
}
.group:hover .ws-sprite {
  animation: ws-play 1.4s steps(6) infinite;
  filter: brightness(0.5);
}
@keyframes ws-play {
  from {
    background-position: -42px center;
  }
  to {
    background-position: -5667px center;
  }
}

/* 网络诊断工具（MTR）卡片 sprite 背景：悬停播放帧动画，非悬停显示第一帧并调暗 */
.mtr-sprite {
  background-image: url('/images/mtr-sprite.png');
  background-size: auto 402px;
  background-position: -7497px center;
  background-repeat: no-repeat;
  filter: brightness(0.5);
  transition: filter 0.3s ease;
}
.group:hover .mtr-sprite {
  animation: mtr-play 3s steps(21) infinite;
  filter: brightness(0.7);
}
@keyframes mtr-play {
  from {
    background-position: 0 center;
  }
  to {
    background-position: -7497px center;
  }
}

/* Socket 卡片 sprite 背景：悬停播放帧动画，非悬停显示第一帧并调暗 */
.socket-sprite {
  background-image: url('/images/socket-sprite.png');
  background-size: auto 500px;
  background-position: -34470px 80%;
  background-repeat: no-repeat;
  filter: brightness(0.5);
  transition: filter 0.3s ease;
}
.group:hover .socket-sprite {
  animation: socket-play 2s steps(24) infinite;
  filter: brightness(0.7);
}
@keyframes socket-play {
  from {
    background-position: -270px 8%;
  }
  to {
    background-position: -34470px 40%;
  }
}

/* Cisco Packet Tracer 卡片 sprite 背景：悬停播放帧动画，非悬停显示最后一帧并调暗 */
.cisco-sprite {
  background-image: url('/images/cisco-sprite.png');
  background-size: auto 456px;
  background-position: -13878px center;
  background-repeat: no-repeat;
  filter: brightness(0.22);
  transition: filter 0.3s ease;
}
.group:hover .cisco-sprite {
  animation: cisco-play 2s steps(26) infinite;
  filter: brightness(0.6);
}
@keyframes cisco-play {
  from {
    background-position: 0 center;
  }
  to {
    background-position: -13878px center;
  }
}

@media (prefers-reduced-motion: reduce) {
  .group:hover :is(.ws-sprite, .mtr-sprite, .socket-sprite, .cisco-sprite) {
    animation: none;
  }
}
</style>
