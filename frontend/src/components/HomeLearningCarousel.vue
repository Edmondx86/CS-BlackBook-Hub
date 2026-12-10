<script setup>
import { computed, onBeforeUnmount, onMounted, ref } from 'vue'
import { gsap } from 'gsap'
import { learningOutcomes } from '../data/learningOutcomes'

const section = ref(null)
const content = ref(null)
const pinned = ref(false)
const viewportHeight = ref(0)
const cursor = ref(0)
const count = learningOutcomes.length
const activeIndex = computed(() => ((Math.round(cursor.value) % count) + count) % count)
const active = computed(() => learningOutcomes[activeIndex.value])
const wheelStep = computed(() => Math.max(240, viewportHeight.value * 0.44))
// 回到第一张后再停留一小段，给用户看到轮播已完成的时间。
const scrollDistance = computed(() => Math.round(wheelStep.value * (count + 0.36)))

let scroller
let desktopMotion
let reducedMotion
let resizeObserver
let touchStart

function clamp(value, min, max) {
  return Math.min(max, Math.max(min, value))
}

function sectionTop() {
  return section.value.getBoundingClientRect().top - scroller.getBoundingClientRect().top
}

function followPage() {
  if (!pinned.value) return

  const position = clamp(-sectionTop() / wheelStep.value, 0, count)
  const current = Math.floor(position)
  const transition = clamp((position - current - 0.14) / 0.72, 0, 1)
  cursor.value = current + transition * transition * (3 - 2 * transition)
}

function measure() {
  viewportHeight.value = scroller?.clientHeight ?? 0
  const canPin = Boolean(scroller && desktopMotion.matches && content.value.offsetHeight + 40 <= viewportHeight.value)

  if (pinned.value !== canPin) {
    gsap.killTweensOf(cursor)
    cursor.value = activeIndex.value
    pinned.value = canPin
  }

  followPage()
}

function slideStyle(index) {
  const offset = (((index - cursor.value) % count + count * 1.5) % count) - count / 2
  const distance = Math.abs(offset)
  const focus = Math.max(0, 1 - distance)

  return {
    '--slide-offset': offset,
    '--slide-scale': 0.73 + 0.27 * focus,
    '--slide-opacity': distance <= 1 ? 0.38 + 0.62 * focus : 0.38 * clamp((1.65 - distance) / 0.65, 0, 1),
    zIndex: Math.round((count - distance) * 100),
  }
}

function step(direction) {
  if (pinned.value) {
    const next = clamp(Math.round(cursor.value) + direction, 0, count)
    scroller.scrollTo({ top: scroller.scrollTop + sectionTop() + next * wheelStep.value, behavior: 'smooth' })
    return
  }

  const next = Math.round(cursor.value) + direction
  if (reducedMotion.matches) cursor.value = next
  else gsap.to(cursor, { value: next, duration: 0.5, ease: 'power3.out', overwrite: true })
}

function startSwipe(event) {
  if (event.pointerType !== 'touch' || !event.isPrimary) return
  touchStart = { x: event.clientX, y: event.clientY }
}

function endSwipe(event) {
  if (!touchStart || !event.isPrimary) return
  const x = event.clientX - touchStart.x
  const y = event.clientY - touchStart.y
  touchStart = undefined

  if (Math.abs(x) > 36 && Math.abs(x) > Math.abs(y) * 1.35) step(x < 0 ? 1 : -1)
}

function cancelSwipe() {
  touchStart = undefined
}

onMounted(() => {
  scroller = section.value.closest('.home-scroll')
  desktopMotion = window.matchMedia('(min-width: 860px) and (min-height: 690px) and (pointer: fine) and (prefers-reduced-motion: no-preference)')
  reducedMotion = window.matchMedia('(prefers-reduced-motion: reduce)')
  resizeObserver = new ResizeObserver(measure)
  resizeObserver.observe(content.value)
  if (scroller) resizeObserver.observe(scroller)

  desktopMotion.addEventListener('change', measure)
  scroller?.addEventListener('scroll', followPage, { passive: true })
  measure()
})

onBeforeUnmount(() => {
  gsap.killTweensOf(cursor)
  resizeObserver?.disconnect()
  desktopMotion?.removeEventListener('change', measure)
  scroller?.removeEventListener('scroll', followPage)
})
</script>

<template>
  <section
    id="learning-outcomes"
    ref="section"
    class="carousel"
    :class="{ 'carousel--pinned': pinned }"
    :style="{ '--carousel-scroll': `${scrollDistance}px`, '--carousel-viewport': `${viewportHeight}px` }"
    tabindex="-1"
    aria-labelledby="learning-outcomes-title"
  >
    <div class="carousel-stage">
      <div ref="content" class="carousel-content">
        <header class="carousel-heading">
          <h2 id="learning-outcomes-title">你将收获什么</h2>
          <p>从一次网页访问出发，追踪数据如何发出、传输和抵达。</p>
        </header>

        <div
          class="carousel-frame"
          role="group"
          aria-label="课程图集，可用左右方向键浏览"
          tabindex="0"
          @keydown.left.prevent="step(-1)"
          @keydown.right.prevent="step(1)"
          @pointerdown.passive="startSwipe"
          @pointerup.passive="endSwipe"
          @pointercancel="cancelSwipe"
        >
          <div v-for="(card, index) in learningOutcomes" :key="card.image" class="carousel-slide" :style="slideStyle(index)" aria-hidden="true">
            <img :src="`/images/home-gallery/${card.image}.webp`" width="960" height="640" loading="lazy" decoding="async" alt="" draggable="false" />
          </div>
        </div>

        <div class="carousel-details">
          <button type="button" class="carousel-arrow" aria-label="上一层" :disabled="pinned && cursor <= 0" @click="step(-1)">←</button>
          <div class="carousel-copy" aria-live="polite" aria-atomic="true">
            <p class="carousel-topics">{{ active.topics }}</p>
            <h3>{{ active.title }}</h3>
            <p class="carousel-description">{{ active.description }}</p>
            <RouterLink :to="active.to" class="carousel-link">{{ active.action }} <span aria-hidden="true">↗</span></RouterLink>
          </div>
          <button type="button" class="carousel-arrow" aria-label="下一层" :disabled="pinned && cursor >= count" @click="step(1)">→</button>
        </div>
      </div>
    </div>
  </section>
</template>

<style scoped>
.carousel {
  background: rgb(26 28 23);
  border-block: 1px solid rgb(var(--border));
}

/* 区块只作为深链接的焦点目标，操作控件使用各自的焦点样式。 */
.carousel:focus-visible {
  outline: none;
}

.carousel--pinned::after {
  display: block;
  height: var(--carousel-scroll);
  content: '';
}

.carousel-stage {
  padding-block: clamp(3rem, 7.2vh, 5.75rem);
}

.carousel--pinned .carousel-stage {
  position: sticky;
  top: 0;
  display: grid;
  min-height: var(--carousel-viewport);
  align-items: center;
  padding-block: 1.25rem;
}

.carousel-content {
  min-width: 0;
}

.carousel-heading {
  margin-inline: var(--site-gutter);
  text-align: center;
}

.carousel-heading h2 {
  font-size: clamp(2rem, 4.3vw, 4.15rem);
  font-weight: 680;
  letter-spacing: -0.045em;
  line-height: 1.12;
}

.carousel-heading p {
  margin: 0.7rem auto 0;
  color: rgb(var(--text-tertiary));
  font-size: clamp(0.875rem, 1.15vw, 1rem);
  line-height: 1.7;
}

.carousel-frame {
  position: relative;
  display: grid;
  width: min(100%, 1460px);
  grid-template-columns: minmax(0, min(54%, 46rem));
  justify-content: center;
  margin: clamp(1.5rem, 3.8vh, 3rem) auto 0;
  overflow: clip;
  touch-action: pan-y pinch-zoom;
  mask-image: linear-gradient(90deg, transparent, #000 12%, #000 88%, transparent);
}

.carousel-frame:focus-visible {
  outline-offset: -3px;
  outline-style: dashed;
}

.carousel-slide {
  display: grid;
  height: clamp(12rem, 38vh, 24rem);
  grid-area: 1 / 1;
  overflow: hidden;
  border: 1px solid rgb(var(--border-strong));
  background: rgb(var(--bg-card));
  opacity: var(--slide-opacity);
  transform: translateX(calc(var(--slide-offset) * 92%)) scale(var(--slide-scale));
  pointer-events: none;
}

.carousel-slide img {
  width: 100%;
  height: 100%;
  object-fit: cover;
}

.carousel-details {
  display: grid;
  width: min(calc(100% - var(--site-gutter) * 2), 47rem);
  grid-template-columns: 2.75rem minmax(0, 1fr) 2.75rem;
  align-items: center;
  column-gap: clamp(0.8rem, 3vw, 2rem);
  margin: clamp(1.2rem, 3.2vh, 2rem) auto 0;
}

.carousel-copy {
  text-align: center;
}

.carousel-topics {
  color: rgb(var(--brand));
  font-family: var(--font-mono);
  font-size: 0.75rem;
  font-weight: 600;
  letter-spacing: 0.05em;
}

.carousel-copy h3 {
  margin-top: 0.4rem;
  font-size: clamp(1.4rem, 2.25vw, 2rem);
  font-weight: 670;
  line-height: 1.25;
  text-wrap: balance;
}

.carousel-description {
  min-height: 3.4em;
  margin: 0.5rem auto 0;
  color: rgb(var(--text-tertiary));
  font-size: 0.875rem;
  line-height: 1.7;
  text-wrap: pretty;
}

.carousel-link {
  display: inline-flex;
  min-height: 2.75rem;
  align-items: center;
  gap: 0.55rem;
  color: rgb(var(--brand));
  font-size: 0.875rem;
  font-weight: 620;
  text-decoration: underline;
  text-underline-offset: 0.32em;
}

.carousel-link:hover {
  color: rgb(var(--brand-light));
}

.carousel-arrow {
  display: grid;
  width: 2.75rem;
  height: 2.75rem;
  place-items: center;
  border: 1px solid rgb(var(--border-strong));
  color: rgb(var(--text-primary));
  font-size: 1.2rem;
}

.carousel-arrow:hover:enabled {
  background: rgb(var(--brand));
  color: rgb(var(--text-inverse));
}

.carousel-arrow:disabled {
  opacity: 0.35;
}

@media (max-width: 650px) {
  .carousel-frame {
    grid-template-columns: minmax(0, 69%);
  }

  .carousel-slide {
    height: auto;
    aspect-ratio: 4 / 3;
    transform: translateX(calc(var(--slide-offset) * 88%)) scale(var(--slide-scale));
  }

  .carousel-details {
    grid-template-columns: 1fr 1fr;
    row-gap: 0.5rem;
  }

  .carousel-copy {
    grid-area: 1 / 1 / 2 / -1;
  }

  .carousel-description {
    min-height: 5.1em;
  }

  .carousel-arrow:first-child {
    justify-self: end;
  }
}
</style>
