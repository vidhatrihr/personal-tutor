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
      <div class="mx-auto flex max-w-7xl flex-wrap items-center justify-between px-5 py-4 sm:px-8">
        <router-link class="flex items-center gap-3 font-semibold tracking-tight" to="/">
          <span class="grid h-9 w-9 place-items-center rounded-xl bg-moss text-white">✳</span>
          <span>Personal Tutor</span>
        </router-link>

        <nav class="flex items-center gap-3" aria-label="Primary navigation">
          <template v-if="auth.isAuthenticated">
            <span v-if="auth.user" class="hidden text-sm text-muted xl:inline">Hi, {{ auth.user.username }}</span>
            <div class="hidden items-center gap-1 lg:flex">
              <router-link class="nav-link" to="/">Home</router-link>
              <router-link class="nav-link" to="/chat">My Tutor</router-link>
              <router-link class="nav-link" to="/human-values">Human Values</router-link>
              <router-link class="nav-link" to="/language-development">Language Development</router-link>
              <router-link class="nav-link" to="/mapping">Mapping</router-link>
              <router-link class="nav-link" to="/profile">My Profile</router-link>
              <router-link class="nav-link" to="/progress">Progress</router-link>
            </div>
            <router-link class="lg:hidden rounded-xl border border-moss/20 px-3 py-2 text-sm font-medium text-moss" to="/human-values">Explore</router-link>
            <nav class="mt-3 grid w-full grid-cols-3 gap-1 lg:hidden" aria-label="Mobile navigation">
              <router-link class="nav-link text-center" to="/">Home</router-link>
              <router-link class="nav-link text-center" to="/chat">My Tutor</router-link>
              <router-link class="nav-link text-center" to="/human-values">Human Values</router-link>
              <router-link class="nav-link text-center" to="/language-development">Language</router-link>
              <router-link class="nav-link text-center" to="/mapping">Mapping</router-link>
              <router-link class="nav-link text-center" to="/profile">My Profile</router-link>
              <router-link class="nav-link text-center" to="/progress">Progress</router-link>
            </nav>
            <button
              class="rounded-xl bg-moss px-4 py-2 text-sm font-medium text-white transition hover:bg-moss/90"
              @click="handleLogout"
            >
              Logout
            </button>
          </template>
          <template v-else>
            <router-link class="text-sm font-medium text-moss hover:underline" to="/login">Sign in</router-link>
            <router-link class="text-sm font-medium text-moss hover:underline" to="/register">Create account</router-link>
          </template>
        </nav>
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
