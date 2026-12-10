<script setup>
import { onBeforeUnmount, onMounted, ref } from 'vue'
import { gsap } from 'gsap'

const hero = ref(null)
const artwork = ref(null)
const image = ref(null)
let motion

onMounted(() => {
  motion = gsap.matchMedia(hero.value)

  motion.add('(prefers-reduced-motion: no-preference)', () => {
    gsap.timeline({ defaults: { ease: 'power3.out' } })
      .from('.hero-title-line', { yPercent: 105, duration: 0.95, stagger: 0.09 }, 0.08)
      .from('.hero-reveal', { y: 14, opacity: 0, duration: 0.55, stagger: 0.12 }, 0.28)
      .from(artwork.value, { opacity: 0, duration: 1.2 }, 0)
  })

  motion.add('(prefers-reduced-motion: no-preference) and (hover: hover) and (pointer: fine)', () => {
    const frame = hero.value
    const moveX = gsap.quickTo(image.value, 'x', { duration: 0.7, ease: 'power3.out' })
    const moveY = gsap.quickTo(image.value, 'y', { duration: 0.7, ease: 'power3.out' })

    function move(event) {
      const bounds = frame.getBoundingClientRect()
      moveX(((event.clientX - bounds.left) / bounds.width - 0.5) * 16)
      moveY(((event.clientY - bounds.top) / bounds.height - 0.5) * 16)
    }

    function reset() {
      moveX(0)
      moveY(0)
    }

    frame.addEventListener('pointermove', move, { passive: true })
    frame.addEventListener('pointerleave', reset)
    return () => {
      frame.removeEventListener('pointermove', move)
      frame.removeEventListener('pointerleave', reset)
    }
  })
})

onBeforeUnmount(() => motion?.revert())
</script>

<template>
  <section ref="hero" class="hero" aria-labelledby="hero-title">
    <div ref="artwork" class="hero-backdrop" aria-hidden="true">
      <img
        ref="image"
        src="/images/hero-fiber.webp"
        srcset="/images/hero-fiber-small.webp 600w, /images/hero-fiber.webp 1080w"
        sizes="(max-width: 767px) 100vw, 82vw"
        width="1080"
        height="1350"
        fetchpriority="high"
        alt=""
      />
    </div>
    <div class="hero-copy">
      <p class="hero-kicker hero-reveal">计算机网络自学平台</p>
      <h1 id="hero-title" class="hero-title">
        <span class="sr-only">CS-BlackBook-Hub</span>
        <span class="hero-title-mask" aria-hidden="true"><span class="hero-title-line">CS-BlackBook-</span></span>
        <span class="hero-title-mask" aria-hidden="true"><span class="hero-title-line hero-title-accent">Hub<span class="hero-title-period">.</span></span></span>
      </h1>
      <div class="hero-reveal">
        <p class="hero-description">从浏览器发出第一个请求，到比特穿过光纤。沿《计算机网络：自顶向下方法》的章节，通过抓包、在线编程和练习，亲手验证网络是怎样运作的。</p>
        <div class="hero-actions">
          <RouterLink to="/chapters" class="hero-start">
            开始学习 <span aria-hidden="true">↗</span>
          </RouterLink>
          <RouterLink to="/#learning-roadmap" class="hero-roadmap">查看学习路线 <span aria-hidden="true">↓</span></RouterLink>
        </div>
      </div>
    </div>
  </section>
</template>

<style scoped>
.hero {
  position: relative;
  isolation: isolate;
  display: flex;
  min-height: calc(100svh - 8.5rem);
  align-items: center;
  overflow: clip;
  border-bottom: 1px solid rgb(var(--border));
}

.hero-copy {
  width: min(calc(100% - var(--site-gutter) * 2), 1440px);
  margin-inline: auto;
  padding-block: clamp(3rem, 8vw, 7.5rem);
}

.hero-kicker {
  display: flex;
  align-items: center;
  gap: 0.75rem;
  color: rgb(var(--text-tertiary));
  font-size: 0.8rem;
  letter-spacing: 0.13em;
}

.hero-kicker::before {
  width: 0.45rem;
  height: 0.45rem;
  background: rgb(var(--brand));
  content: '';
}

.hero-title {
  margin: 1.2rem 0 1.9rem;
  font-family: 'Geist Variable', var(--font-sans);
  font-size: clamp(2.8rem, 6.8vw, 7.15rem);
  font-weight: 660;
  letter-spacing: -0.06em;
  line-height: 0.96;
}

.hero-title-mask {
  display: block;
  overflow: clip;
  overflow-clip-margin: 2px;
  white-space: nowrap;
}

.hero-title-line {
  display: block;
  padding: 0 0.15em 0.13em 0;
}

.hero-title-accent {
  font-size: 1.37em;
  line-height: 0.84;
}

.hero-title-period {
  color: rgb(var(--brand));
}

.hero-description {
  max-width: 24em;
  color: rgb(var(--text-tertiary));
  font-size: clamp(0.9375rem, 1.2vw, 1.0625rem);
  line-height: 1.9;
  text-wrap: pretty;
}

.hero-actions {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 0.75rem clamp(1rem, 2.4vw, 2rem);
  margin-top: 1.875rem;
  font-size: 0.875rem;
  font-weight: 650;
}

.hero-start,
.hero-roadmap {
  display: inline-flex;
  min-height: 3rem;
  align-items: center;
  gap: 0.75rem;
  transition: background-color 180ms ease, color 180ms ease;
}

.hero-start {
  justify-content: space-between;
  min-width: 8.75rem;
  padding: 0.625rem 1rem;
  background: rgb(var(--brand));
  color: rgb(var(--text-inverse));
}

.hero-start:hover {
  background: rgb(var(--brand-light));
}

.hero-roadmap {
  color: rgb(var(--text-secondary));
  text-decoration: underline;
  text-decoration-color: rgb(var(--border-strong));
  text-underline-offset: 0.42em;
}

.hero-roadmap:hover {
  color: rgb(var(--brand-light));
}

.hero-actions span {
  font-family: var(--font-sans);
  font-size: 1.15rem;
  transition: transform 240ms ease;
}

.hero-start:hover span {
  transform: translate(2px, -2px);
}

.hero-roadmap:hover span {
  transform: translateY(3px);
}

.hero-backdrop {
  position: absolute;
  z-index: -1;
  inset: 0;
  overflow: hidden;
  pointer-events: none;
}

.hero-backdrop img {
  width: 82%;
  height: 100%;
  margin-left: auto;
  object-fit: cover;
  object-position: center 9%;
  scale: 1.055;
}

.hero-backdrop::after {
  position: absolute;
  inset: 0;
  background:
    linear-gradient(0deg, rgb(var(--bg-page)), rgb(var(--bg-page) / 0.34) 21%, transparent 48%),
    linear-gradient(90deg, rgb(var(--bg-page)) 17%, rgb(var(--bg-page) / 0.96) 31%, rgb(var(--bg-page) / 0.7) 47%, rgb(var(--bg-page) / 0.12) 77%, transparent);
  content: '';
}

@media (max-width: 767px) {
  .hero {
    min-height: calc(100svh - 5rem);
    align-items: flex-start;
  }

  .hero-copy {
    padding-block: 3.5rem clamp(12rem, 31svh, 17rem);
  }

  .hero-title {
    margin-top: 1.25rem;
    margin-bottom: 1.25rem;
    font-size: clamp(2rem, 10.7vw, 4.75rem);
  }

  .hero-backdrop img {
    width: 100%;
    object-position: 63% center;
  }

  .hero-backdrop::after {
    background:
      linear-gradient(0deg, rgb(var(--bg-page)), transparent 26%),
      linear-gradient(180deg, rgb(var(--bg-page) / 0.95) 3%, rgb(var(--bg-page) / 0.89) 29%, rgb(var(--bg-page) / 0.73) 51%, rgb(var(--bg-page) / 0.12) 78%, transparent),
      linear-gradient(90deg, rgb(var(--bg-page) / 0.22), transparent 80%);
  }

  .hero-actions {
    margin-top: 1.375rem;
  }
}

@media (prefers-reduced-motion: reduce) {
  .hero-actions a,
  .hero-actions span {
    transition: none;
  }

  .hero-actions a:hover span {
    transform: none;
  }
}
</style>
