<script setup lang="ts">
import { useAuthStore } from "@/stores/auth"
import { useRouter } from "vue-router"

const auth = useAuthStore()
const router = useRouter()

function handleLogout() {
  auth.logout()
  router.replace("/login")
}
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

    <div class="mx-auto max-w-2xl px-5 py-12 sm:px-8">
      <h1 class="text-3xl font-semibold tracking-tight sm:text-4xl">Diagnostic</h1>
      <p class="mt-4 text-lg text-muted">
        Adaptive diagnostic coming in Phase 2. This will replace self-reported
        level with 5-8 quick questions that actually test your knowledge.
      </p>
      <div class="mt-12 rounded-3xl bg-sage/40 p-8 text-center">
        <p class="text-sm text-muted">Placeholder — diagnostic view stub.</p>
      </div>
    </div>
  </main>
</template>