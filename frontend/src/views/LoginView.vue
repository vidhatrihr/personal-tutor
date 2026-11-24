<script setup lang="ts">
import { useAuthStore } from "@/stores/auth"
import { useRouter } from "vue-router"

const auth = useAuthStore()
const router = useRouter()

async function handleLogin() {
  // Stub: Phase 1 placeholder. Real login wired separately.
  await auth.login()
  router.push("/")
}
</script>

<template>
  <main class="min-h-screen bg-paper text-ink flex items-center justify-center px-5">
    <div class="max-w-md w-full rounded-3xl bg-white p-8 shadow-card">
      <h1 class="mb-6 text-2xl font-semibold text-center">Sign in (placeholder)</h1>
      <p class="mb-6 text-sm text-muted">
        Real JWT login is being built separately. For now, clicking below uses the
        dev-user seam and takes you straight to the tutor workspace.
      </p>
      <button
        type="button"
        class="w-full rounded-xl bg-moss px-4 py-3 text-sm font-medium text-white transition hover:bg-moss/90"
        @click="handleLogin"
      >
        Continue as dev user
      </button>
      <p class="mt-6 text-center text-xs text-muted">
        Phase 1 stub — replace with real auth when JWT login is ready.
      </p>
    </div>
  </main>
</template>