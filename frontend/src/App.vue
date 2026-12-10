<script setup>
import { computed } from 'vue'
import { useRoute } from 'vue-router'
import Navbar from './components/Navbar.vue'

const route = useRoute()
const isAbout = computed(() => route.path === '/about')
</script>

<template>
  <div class="flex h-dvh flex-col text-primary antialiased">
    <Navbar v-if="!isAbout" />
    <main class="min-h-0 flex-1 overflow-hidden">
      <router-view />
    </main>
  </div>
</template>
