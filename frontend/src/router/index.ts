import {
  createRouter,
  createWebHistory,
  type RouteLocationNormalized,
  type RouteLocationNormalizedLoaded,
  type RouteLocationRaw,
} from "vue-router"
import { useAuthStore } from "@/stores/auth"

const routes = [
  {
    path: "/login",
    name: "login",
    component: () => import("@/views/LoginView.vue"),
    meta: { guest: true },
  },
  {
    path: "/register",
    name: "register",
    component: () => import("@/views/RegisterView.vue"),
    meta: { guest: true },
  },
  {
    path: "/chat",
    name: "chat",
    component: () => import("@/views/ChatView.vue"),
    meta: { requiresAuth: true },
  },
  {
    path: "/",
    redirect: "/chat",
  },
  {
    path: "/diagnostic",
    name: "diagnostic",
    component: () => import("@/views/DiagnosticView.vue"),
    meta: { requiresAuth: true },
  },
  {
    path: "/dashboard",
    name: "dashboard",
    component: () => import("@/views/DashboardView.vue"),
    meta: { requiresAuth: true },
  },
  {
    path: "/profile",
    name: "profile",
    component: () => import("@/views/ProfileView.vue"),
    meta: { requiresAuth: true },
  },
]

const router = createRouter({
  history: createWebHistory(),
  routes,
})

type Next = (to?: string | RouteLocationRaw | false | void) => void

router.beforeEach(
  (
    to: RouteLocationNormalized,
    _from: RouteLocationNormalizedLoaded,
    next: Next,
  ) => {
    const auth = useAuthStore()
    const requiresAuth = to.matched.some((record) => record.meta.requiresAuth)
    const isGuest = to.matched.some((record) => record.meta.guest)

    if (requiresAuth && !auth.isAuthenticated) {
      return next({ path: "/login", query: { next: to.fullPath } })
    }
    if (isGuest && auth.isAuthenticated) {
      return next("/")
    }
    next()
  }
)

export default router
