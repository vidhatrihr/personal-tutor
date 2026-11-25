<script setup lang="ts">
import { onMounted, ref } from "vue"
import { useAuthStore } from "@/stores/auth"
import { useChatStore } from "@/stores/chat"
import { useCourseStore } from "@/stores/course"
import { useRouter } from "vue-router"
import ChatMessage from "@/components/ChatMessage.vue"
import ChatInput from "@/components/ChatInput.vue"
import ConceptBadge from "@/components/ConceptBadge.vue"
import Sidebar from "@/components/Sidebar.vue"
import { createCourse, listConcepts } from "@/lib/api"
import type { Course } from "@/types"

const auth = useAuthStore()
const chat = useChatStore()
const courseStore = useCourseStore()
const router = useRouter()

const courseId = ref<number | null>(null)
const newCourseTitle = ref("")
const selectedCourse = ref<Course | null>(null)

function handleLogout() {
  auth.logout()
  router.replace("/login")
}

onMounted(async () => {
  if (!auth.user) await auth.fetchMe()
  await courseStore.loadCourses()
  if (courseStore.courses.length > 0) {
    selectCourse(courseStore.courses[0])
  }
})

async function selectCourse(c: Course) {
  selectedCourse.value = c
  courseId.value = c.id
  courseStore.concepts = await listConcepts(c.id)
  await chat.createSession(c.id)
}

async function handleCreateCourse() {
  const title = newCourseTitle.value.trim()
  if (!title) return
  const created: Course = await createCourse({ title }) as Course
  await courseStore.loadCourses()
  selectCourse(created)
  newCourseTitle.value = ""
}
</script>

<template>
  <main class="min-h-screen bg-paper text-ink">
    <header class="border-b border-black/5 bg-white/80 backdrop-blur sticky top-0 z-10">
      <div class="mx-auto flex max-w-7xl items-center justify-between px-5 py-4 sm:px-8">
        <div class="flex items-center gap-3 font-semibold tracking-tight">
          <span class="grid h-9 w-9 place-items-center rounded-xl bg-moss text-white">✳</span>
          <span>kindred<span class="text-moss">learn</span></span>
        </div>
        <div class="flex items-center gap-4">
          <template v-if="auth.isAuthenticated">
            <span class="hidden text-sm text-muted sm:inline">Hi, {{ auth.user?.username }}</span>
            <button class="rounded-xl bg-moss px-4 py-2 text-sm font-medium text-white transition hover:bg-moss/90" @click="handleLogout">Logout</button>
          </template>
          <template v-else>
            <a class="text-sm font-medium text-moss hover:underline" href="/login">Sign in</a>
            <a class="ml-3 rounded-xl bg-moss px-4 py-2 text-sm font-medium text-white transition hover:bg-moss/90" href="/register">Create account</a>
          </template>
        </div>
      </div>
    </header>

    <div class="mx-auto grid max-w-7xl gap-6 px-5 py-8 sm:px-8 lg:grid-cols-[250px_minmax(0,1fr)_300px]">
      <Sidebar />

      <section class="flex flex-col h-[calc(100vh-9rem)] rounded-3xl bg-white p-5 shadow-card sm:p-8">
        <div class="mb-6 flex items-center justify-between">
          <div>
            <p class="text-sm font-medium text-moss uppercase tracking-wider">Your personal tutor</p>
            <h1 class="text-xl font-semibold tracking-tight">{{ selectedCourse?.title || "Select a course" }}</h1>
          </div>
          <div class="flex items-center gap-2">
            <input v-model="newCourseTitle" type="text" placeholder="New course title" class="rounded-xl border border-black/10 px-3 py-2 text-sm focus:ring-2 focus:ring-moss outline-none" @keydown.enter="handleCreateCourse" />
            <button class="rounded-xl bg-moss px-4 py-2 text-sm font-medium text-white transition hover:bg-moss/90" @click="handleCreateCourse" :disabled="!newCourseTitle.trim()">Create</button>
          </div>
        </div>

        <div class="flex-1 overflow-y-auto space-y-5 pb-4" aria-live="polite">
          <div v-if="chat.messages.length === 0" class="text-center text-muted py-10">
            <p>Start a conversation with your tutor.</p>
          </div>
          <ChatMessage v-for="message in chat.messages" :key="message.id" :message="message" />
        </div>

        <ChatInput :disabled="!chat.currentSession" @send="chat.sendMessage" />
      </section>

      <aside class="space-y-5">
        <section class="rounded-3xl bg-white p-6 shadow-card">
          <p class="text-xs font-medium text-muted uppercase tracking-wider">Concepts</p>
          <div v-if="courseStore.loading" class="h-8 animate-pulse rounded-full bg-sage/30" />
          <div v-else-if="courseStore.concepts.length === 0" class="text-xs text-muted text-center py-4">
            No concepts yet.
          </div>
          <div v-else class="space-y-2">
            <div v-for="concept in courseStore.concepts" :key="concept.id" class="flex items-center justify-between p-3 rounded-xl border border-black/5 bg-sage/30">
              <div>
                <span class="text-sm font-medium">{{ concept.name }}</span>
                <p class="text-[11px] text-muted truncate max-w-[200px]">{{ concept.description }}</p>
              </div>
              <ConceptBadge :difficulty="concept.difficulty" />
            </div>
          </div>
        </section>
        <section class="rounded-3xl border border-dashed border-moss/30 bg-sage/40 p-6">
          <div class="grid h-10 w-10 place-items-center rounded-xl bg-white text-lg" aria-hidden="true">✦</div>
          <h2 class="mt-4 font-semibold">A little at a time</h2>
          <p class="mt-2 text-sm leading-6 text-muted">Learning is a conversation. Ask for another example, a simpler explanation, or a quick check-in.</p>
        </section>
      </aside>
    </div>
  </main>
</template>
