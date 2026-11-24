<script setup lang="ts">
import { ref } from "vue"
import { useAuthStore } from "@/stores/auth"
import { useRouter } from "vue-router"
import type { RegisterInput } from "@/types"

const auth = useAuthStore()
const router = useRouter()

const email = ref("")
const username = ref("")
const password = ref("")
const error = ref("")
const loading = ref(false)

async function handleRegister() {
  error.value = ""
  loading.value = true
  try {
    await auth.register({
      email: email.value,
      username: username.value,
      password: password.value,
    })
    router.push("/")
  } catch (e) {
    error.value = e instanceof Error ? e.message : "Registration failed"
  } finally {
    loading.value = false
  }
}
</script>

<template>
  <main class="min-h-screen bg-paper text-ink flex items-center justify-center px-5">
    <div class="max-w-md w-full rounded-3xl bg-white p-8 shadow-card">
      <h1 class="mb-6 text-2xl font-semibold text-center">Create your account</h1>
      <form @submit.prevent="handleRegister" class="space-y-4">
        <div>
          <label class="block text-sm font-medium text-muted mb-1">Email address</label>
          <input
            v-model="email"
            type="email"
            required
            class="w-full rounded-xl border border-black/10 px-3 py-2 text-sm focus:ring-2 focus:ring-moss outline-none"
          />
        </div>
        <div>
          <label class="block text-sm font-medium text-muted mb-1">Username</label>
          <input
            v-model="username"
            required
            class="w-full rounded-xl border border-black/10 px-3 py-2 text-sm focus:ring-2 focus:ring-moss outline-none"
          />
        </div>
        <div>
          <label class="block text-sm font-medium text-muted mb-1">Password</label>
          <input
            v-model="password"
            type="password"
            required
            minlength="6"
            class="w-full rounded-xl border border-black/10 px-3 py-2 text-sm focus:ring-2 focus:ring-moss outline-none"
          />
        </div>
        <p v-if="error" class="text-sm text-red-600">{{ error }}</p>
        <button
          type="submit"
          :disabled="loading"
          class="w-full rounded-xl bg-moss px-4 py-3 text-sm font-medium text-white transition hover:bg-moss/90 disabled:opacity-40"
        >
          Create account
        </button>
      </form>
      <p class="mt-6 text-center text-sm text-muted">
        Already have an account?{" "}
        <a class="text-moss font-medium hover:underline" to="/login" @click.prevent="router.push('/login')">
          Sign in
        </a>
      </p>
    </div>
  </main>
</template>