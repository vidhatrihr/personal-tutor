<script setup lang="ts">
import { onMounted } from "vue"
import { useAuthStore } from "@/stores/auth"
import { useRouter } from "vue-router"

const auth = useAuthStore()
const router = useRouter()

onMounted(() => {
  if (auth.token) {
    auth.fetchMe()
  }
})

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

        <div class="flex items-center gap-3">
          <template v-if="auth.token && auth.user">
            <span class="hidden text-sm text-muted sm:inline">Hi, {{ auth.user.username }}</span>
            <button
              class="rounded-xl bg-moss px-4 py-2 text-sm font-medium text-white transition hover:bg-moss/90"
              @click="handleLogout"
            >
              Logout
            </button>
          </template>
          <template v-else>
            <router-link class="text-sm font-medium text-moss hover:underline" to="/login">Sign in</router-link>
            <router-link class="ml-3 rounded-xl bg-moss px-4 py-2 text-sm font-medium text-white transition hover:bg-moss/90" to="/register">
              Create account
            </router-link>
          </template>
        </div>
      </div>
    </header>

    <router-view v-slot="{ Component }">
      <transition name="fade" mode="out-in">
        <component :is="Component" />
      </transition>
    </router-view>
  </main>
</template>

<style scoped>
.fade-enter-active,
.fade-leave-active {
  transition: opacity 0.2s ease;
}
.fade-enter-from,
.fade-leave-to {
  opacity: 0;
}
</style>
