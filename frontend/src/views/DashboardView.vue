<script setup lang="ts">
import { onMounted, ref } from "vue"
import { useAuthStore } from "@/stores/auth"
import { getMastery } from "@/lib/api"
import type { MasteryOut } from "@/types"
import { useRouter } from "vue-router"

const auth = useAuthStore()
const router = useRouter()
const mastery = ref<MasteryOut[]>([])
const loading = ref(false)

function handleLogout() {
  auth.logout()
  router.replace("/login")
}

onMounted(async () => {
  loading.value = true
  try {
    mastery.value = await getMastery()
  } finally {
    loading.value = false
  }
})
</script>

<template>
  <main class="min-h-screen bg-paper text-ink">
    <header class="border-b border-black/5 bg-white/80 backdrop-blur sticky top-0 z-10">
      <div class="mx-auto flex max-w-7xl items-center justify-between px-5 py-4 sm:px-8">
        <a class="flex items-center gap-3 font-semibold tracking-tight" href="/">
          <span class="grid h-9 w-9 place-items-center rounded-xl bg-moss text-white">✳</span>
          <span>kindred<span class="text-moss">learn</span></span>
        </a>
        <div class="flex items-center gap-3">
          <template v-if="auth.isAuthenticated">
            <span class="hidden text-sm text-muted sm:inline">Hi, {{ auth.user?.username }}</span>
            <button class="rounded-xl bg-moss px-4 py-2 text-sm font-medium text-white transition hover:bg-moss/90" @click="handleLogout">Logout</button>
          </template>
          <template v-else>
            <a class="text-sm font-medium text-moss hover:underline" href="/login">Sign in</a>
          </template>
        </div>
      </div>
    </header>

    <div class="mx-auto max-w-4xl px-5 py-12 sm:px-8">
      <h1 class="text-3xl font-semibold tracking-tight sm:text-4xl">Progress Dashboard</h1>
      <p class="mt-4 text-lg text-muted">
        Mastery per concept. Weak concepts are revisited through spaced repetition.
      </p>

      <div v-if="loading" class="mt-12 text-center text-muted">
        Loading mastery data...
      </div>

      <div v-else-if="mastery.length === 0" class="mt-12 rounded-3xl bg-sage/40 p-8 text-center">
        <p class="text-sm text-muted">No mastery data yet. Start chatting to build your learner model.</p>
      </div>

      <div v-else class="mt-12 space-y-4">
        <div
          v-for="m in mastery"
          :key="m.concept_id"
          class="p-4 rounded-xl border border-black/5 bg-white"
        >
          <div class="flex items-center justify-between mb-2">
            <span class="text-sm font-medium">{{ m.concept_name }}</span>
            <span class="text-xs font-mono">{{ (m.score * 100).toFixed(0) }}%</span>
          </div>
          <div class="w-full bg-sage/30 rounded-full h-2">
            <div
              class="h-2 rounded-full bg-moss"
              :style="{ width: Math.round(m.score * 100) + '%' }"
            />
          </div>
          <p class="text-[11px] text-muted mt-1">{{ m.classification }}</p>
        </div>
      </div>
    </div>
  </main>
</template>