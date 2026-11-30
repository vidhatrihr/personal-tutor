// @vitest-environment jsdom
import { mount, flushPromises } from "@vue/test-utils"
import { createPinia } from "pinia"
import { createMemoryHistory, createRouter } from "vue-router"
import { beforeEach, describe, expect, it, vi } from "vitest"
import App from "../App.vue"
import LoginView from "./LoginView.vue"
import RegisterView from "./RegisterView.vue"

const user = { id: 7, email: "learner@example.com", username: "learner" }
const accessToken = "signed.jwt.token"

function createTestRouter() {
  return createRouter({
    history: createMemoryHistory(),
    routes: [
      { path: "/", component: { template: "<div>Home</div>" } },
      { path: "/login", component: LoginView },
      { path: "/register", component: RegisterView },
      { path: "/profile", component: { template: "<div>Profile</div>" } },
    ],
  })
}

function successfulResponse(body: unknown) {
  return new Response(JSON.stringify(body), {
    status: 200,
    headers: { "Content-Type": "application/json" },
  })
}

describe("authentication views", () => {
  beforeEach(() => {
    localStorage.clear()
    vi.restoreAllMocks()
  })

  it("logs in and redirects to home", async () => {
    const fetchMock = vi.spyOn(globalThis, "fetch")
      .mockResolvedValueOnce(successfulResponse({ access_token: accessToken, token_type: "bearer" }))
      .mockResolvedValueOnce(successfulResponse(user))
    const router = createTestRouter()
    await router.push("/login")
    const wrapper = mount(LoginView, {
      global: { plugins: [createPinia(), router] },
    })
    const inputs = wrapper.findAll("input")
    await inputs[0].setValue(user.email)
    await inputs[1].setValue("correct-horse")
    await wrapper.find("form").trigger("submit")
    await flushPromises()

    expect(router.currentRoute.value.path).toBe("/")
    expect(localStorage.getItem("pt_token")).toBe(accessToken)
    expect(fetchMock).toHaveBeenNthCalledWith(
      1,
      "/api/auth/login",
      expect.objectContaining({ method: "POST" }),
    )
    expect(fetchMock).toHaveBeenNthCalledWith(
      2,
      "/api/auth/me",
      expect.objectContaining({
        headers: expect.objectContaining({ Authorization: `Bearer ${accessToken}` }),
      }),
    )
  })

  it("shows a readable error when login is rejected", async () => {
    vi.spyOn(globalThis, "fetch").mockResolvedValueOnce(
      new Response(JSON.stringify({ detail: "Incorrect email or password" }), {
        status: 401,
        headers: { "Content-Type": "application/json" },
      }),
    )
    const router = createTestRouter()
    await router.push("/login")
    const wrapper = mount(LoginView, {
      global: { plugins: [createPinia(), router] },
    })
    const inputs = wrapper.findAll("input")
    await inputs[0].setValue(user.email)
    await inputs[1].setValue("wrong-password")
    await wrapper.find("form").trigger("submit")
    await flushPromises()

    expect(wrapper.get('[role="alert"]').text()).toBe("Incorrect email or password")
    expect(localStorage.getItem("pt_token")).toBeNull()
    expect(router.currentRoute.value.path).toBe("/login")
  })

  it("registers, signs in, and redirects to home", async () => {
    const fetchMock = vi.spyOn(globalThis, "fetch")
      .mockResolvedValueOnce(successfulResponse(user))
      .mockResolvedValueOnce(successfulResponse({ access_token: accessToken, token_type: "bearer" }))
      .mockResolvedValueOnce(successfulResponse(user))
    const router = createTestRouter()
    await router.push("/register")
    const wrapper = mount(RegisterView, {
      global: { plugins: [createPinia(), router] },
    })
    const inputs = wrapper.findAll("input")
    await inputs[0].setValue(user.email)
    await inputs[1].setValue(user.username)
    await inputs[2].setValue("correct-horse")
    await wrapper.find("form").trigger("submit")
    await flushPromises()

    expect(router.currentRoute.value.path).toBe("/")
    expect(localStorage.getItem("pt_token")).toBe(accessToken)
    expect(fetchMock.mock.calls.map(([url]) => url)).toEqual([
      "/api/auth/register",
      "/api/auth/login",
      "/api/auth/me",
    ])
  })

  it("clears the token and redirects to sign in on logout", async () => {
    localStorage.setItem("pt_token", accessToken)
    const router = createTestRouter()
    await router.push("/")
    const wrapper = mount(App, {
      global: { plugins: [createPinia(), router] },
    })

    await wrapper.get("button").trigger("click")
    await flushPromises()

    expect(localStorage.getItem("pt_token")).toBeNull()
    expect(router.currentRoute.value.path).toBe("/login")
  })

  it("shows Personal Tutor navigation between Home and My Profile", async () => {
    localStorage.setItem("pt_token", accessToken)
    const router = createTestRouter()
    await router.push("/profile")
    const wrapper = mount(App, {
      global: { plugins: [createPinia(), router] },
    })

    expect(wrapper.text()).toContain("Personal Tutor")
    expect(wrapper.get('a[href="/profile"]').text()).toContain("My Profile")
    await wrapper.get('a[href="/"]').trigger("click")
    await flushPromises()
    expect(router.currentRoute.value.path).toBe("/")
  })
})
