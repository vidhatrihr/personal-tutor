<script setup lang="ts">
import { useAuthStore } from "@/stores/auth"
import { useRouter } from "vue-router"

const auth = useAuthStore()
const router = useRouter()

function handleLogout() {
  auth.logout()
  router.push("/login")
}
</script>

<template>
  <main class="min-h-screen bg-paper text-ink">
    <header class="border-b border-black/5 bg-white/80 backdrop-blur sticky top-0 z-10">
      <div class="mx-auto flex max-w-7xl items-center justify-between px-5 py-4 sm:px-8">
        <router-link class="flex items-center gap-3 font-semibold tracking-tight" to="/">
          <span class="grid h-9 w-9 place-items-center rounded-xl bg-moss text-white">✳</span>
          <span>kindred<span class="text-moss">learn</span></span>
        </router-link>
        <div class="flex items-center gap-4">
          <span v-if="auth.user" class="text-sm text-muted">Hi, {{ auth.user.username }}</span>
          <button
            class="rounded-xl bg-moss px-4 py-2 text-sm font-medium text-white transition hover:bg-moss/90"
            @click="handleLogout"
          >
            Logout
          </button>
        </div>
      </div>
    </header>

    <div class="mx-auto max-w-7xl px-5 py-12 sm:px-8">
      <h1 class="text-3xl font-semibold tracking-tight sm:text-4xl">Your learning space</h1>
      <p class="mt-4 text-lg text-muted">
        You're signed in as <strong>{{ auth.user?.email }}</strong>. Pick where you'd like to go next.
      </p>

      <div class="mt-12 grid gap-6 sm:grid-cols-2 lg:grid-cols-3">
        <a
          to="/tutor"
          class="rounded-3xl bg-white p-10 shadow-card hover:shadow-lg transition border border-black/5"
        >
          <h2 class="mb-3 text-xl font-semibold">Tutor workspace</h2>
          <p class="text-sm text-muted">Chat with your personal tutor and track your mastery.</p>
        </a>
      </div>
    </div>
  </main>
</template>