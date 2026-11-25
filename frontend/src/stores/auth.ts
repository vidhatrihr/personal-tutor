import { defineStore } from "pinia"
import { ref, computed } from "vue"
import type { User } from "@/types"
import {
  getCurrentUser,
  getToken,
  login as loginRequest,
  register as registerRequest,
  setToken,
} from "@/lib/api"

export const useAuthStore = defineStore("auth", () => {
  const token = ref<string | null>(getToken())
  const user = ref<User | null>(null)

  const isAuthenticated = computed(() => !!token.value)

  async function fetchMe() {
    user.value = await getCurrentUser()
    return user.value
  }

  async function login(email: string, password: string) {
    const result = await loginRequest({ email, password })
    token.value = result.access_token
    setToken(result.access_token)
    try {
      await fetchMe()
    } catch (error) {
      logout()
      throw error
    }
  }

  async function register(email: string, username: string, password: string) {
    await registerRequest({ email, username, password })
    await login(email, password)
  }

  function logout() {
    token.value = null
    user.value = null
    setToken(null)
  }

  return { token, user, isAuthenticated, login, register, logout, fetchMe }
})
