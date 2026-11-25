<script setup lang="ts">
import { ref } from "vue"
import { useAuthStore } from "@/stores/auth"
import { useRouter } from "vue-router"

const auth = useAuthStore()
const router = useRouter()
const email = ref("")
const username = ref("")
const password = ref("")
const error = ref("")
const submitting = ref(false)

async function handleRegister() {
  error.value = ""
  submitting.value = true
  try {
    await auth.register(email.value, username.value, password.value)
    await router.replace("/")
  } catch (cause) {
    error.value = cause instanceof Error ? cause.message : "Unable to create your account."
  } finally {
    submitting.value = false
  }
}
</script>

<template>
  <main class="min-h-screen bg-paper text-ink flex items-center justify-center px-5">
    <div class="max-w-md w-full rounded-3xl bg-white p-8 shadow-card">
      <h1 class="mb-6 text-2xl font-semibold text-center">Create your account</h1>
      <form class="space-y-4" @submit.prevent="handleRegister">
        <label class="block text-sm font-medium">
          Email
          <input v-model="email" type="email" autocomplete="email" required class="mt-1 w-full rounded-xl border border-black/10 px-3 py-3 outline-none focus:ring-2 focus:ring-moss" />
        </label>
        <label class="block text-sm font-medium">
          Username
          <input v-model="username" type="text" autocomplete="username" minlength="3" maxlength="100" required class="mt-1 w-full rounded-xl border border-black/10 px-3 py-3 outline-none focus:ring-2 focus:ring-moss" />
        </label>
        <label class="block text-sm font-medium">
          Password
          <input v-model="password" type="password" autocomplete="new-password" minlength="6" maxlength="128" required class="mt-1 w-full rounded-xl border border-black/10 px-3 py-3 outline-none focus:ring-2 focus:ring-moss" />
        </label>
        <p v-if="error" role="alert" class="text-sm text-red-700">{{ error }}</p>
        <button type="submit" :disabled="submitting" class="w-full rounded-xl bg-moss px-4 py-3 text-sm font-medium text-white transition hover:bg-moss/90 disabled:opacity-60">
          {{ submitting ? "Creating account..." : "Create account" }}
        </button>
      </form>
      <p class="mt-6 text-center text-sm text-muted">
        Already have an account?
        <router-link class="font-medium text-moss hover:underline" to="/login">Sign in</router-link>
      </p>
    </div>
  </main>
</template>
