import { defineStore } from "pinia"
import { ref } from "vue"
import { json, setToken, getToken } from "@/lib/api"
import type { RegisterInput, LoginInput, User, Token } from "@/types"

export const useAuthStore = defineStore("auth", () => {
  const token = ref<string | null>(getToken())
  const user = ref<User | null>(null)

  async function login(data: LoginInput) {
    const res: Token = await json("/auth/login", {
      method: "POST",
      body: JSON.stringify(data),
      headers: { "Content-Type": "application/json" },
    })
    token.value = res.access_token
    setToken(res.access_token)
    await fetchMe()
  }

  async function register(data: RegisterInput) {
    await json<User>("/auth/register", {
      method: "POST",
      body: JSON.stringify(data),
      headers: { "Content-Type": "application/json" },
    })
    // Log the new user in directly and land on the home page.
    await login({ email: data.email, password: data.password })
  }

  async function fetchMe() {
    if (!token.value) return
    try {
      user.value = await json<User>("/auth/me", {
        headers: { Authorization: `Bearer ${token.value}` },
      })
    } catch {
      logout()
    }
  }

  function logout() {
    token.value = null
    user.value = null
    setToken(null)
  }

  return { token, user, login, register, logout, fetchMe }
})
