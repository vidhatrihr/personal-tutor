import { defineStore } from "pinia"
import { ref, computed } from "vue"
import type { User } from "@/types"

/**
 * Auth store — Phase 1 stub.
 *
 * Real JWT authentication is being built separately. For now this store
 * hardcodes an authenticated dev user so the rest of the app can be
 * developed without a login flow. Wire it to real login when auth is ready.
 */
export const useAuthStore = defineStore("auth", () => {
  const token = ref<string | null>("dev-stub-token")
  const user = ref<User | null>(null)

  const isAuthenticated = computed(() => !!token.value)

  async function fetchMe() {
    user.value = {
      id: 1,
      email: "dev@local",
      username: "dev",
    }
  }

  async function login() {
    // Stub: no-op. Real login will be wired separately.
    await fetchMe()
  }

  async function register() {
    // Stub: no-op. Real registration will be wired separately.
    await fetchMe()
  }

  function logout() {
    token.value = null
    user.value = null
  }

  return { token, user, isAuthenticated, login, register, logout, fetchMe }
})
