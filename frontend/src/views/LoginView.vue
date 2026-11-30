<script setup lang="ts">
import { ref } from "vue"
import { useAuthStore } from "@/stores/auth"
import { useRouter } from "vue-router"

const auth = useAuthStore()
const router = useRouter()
const email = ref("")
const password = ref("")
const error = ref("")
const submitting = ref(false)

async function handleLogin() {
  error.value = ""
  submitting.value = true
  try {
    await auth.login(email.value, password.value)
    await router.replace("/")
  } catch (cause) {
    error.value = cause instanceof Error ? cause.message : "Unable to sign in."
  } finally {
    submitting.value = false
  }
}
</script>

<template>
  <main class="min-h-screen bg-paper text-ink flex items-center justify-center px-5">
    <div class="max-w-md w-full rounded-3xl bg-white p-8 shadow-card">
      <h1 class="mb-6 text-2xl font-semibold text-center">Sign in</h1>
      <form class="space-y-4" @submit.prevent="handleLogin">
        <label class="block text-sm font-medium">
          Email
          <input v-model="email" type="email" autocomplete="email" required class="mt-1 w-full rounded-xl border border-black/10 px-3 py-3 outline-none focus:ring-2 focus:ring-moss" />
        </label>
        <label class="block text-sm font-medium">
          Password
          <input v-model="password" type="password" autocomplete="current-password" required class="mt-1 w-full rounded-xl border border-black/10 px-3 py-3 outline-none focus:ring-2 focus:ring-moss" />
        </label>
        <p v-if="error" role="alert" class="text-sm text-red-700">{{ error }}</p>
        <button type="submit" :disabled="submitting" class="w-full rounded-xl bg-moss px-4 py-3 text-sm font-medium text-white transition hover:bg-moss/90 disabled:opacity-60">
          {{ submitting ? "Signing in..." : "Sign in" }}
        </button>
      </form>
      <p class="mt-6 text-center text-sm text-muted">
        New to Personal Tutor?
        <router-link class="font-medium text-moss hover:underline" to="/register">Create an account</router-link>
      </p>
    </div>
  </main>
</template>