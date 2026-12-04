<script setup lang="ts">
import { useCourseStore } from "@/stores/course"
import { useChatStore } from "@/stores/chat"
import { useRouter } from "vue-router"
import type { Course } from "@/types"
import { computed, ref } from "vue"

const courseStore = useCourseStore()
const chatStore = useChatStore()
const router = useRouter()

const courses = computed(() => courseStore.courses)
const loading = computed(() => courseStore.loading)
const editingSessionId = ref<number | null>(null)
const sessionTitle = ref("")
const actionError = ref("")

function selectCourse(course: Course) {
  courseStore.loadConcepts(course.id)
  router.push("/chat")
}

async function newChat() {
  actionError.value = ""
  try {
    if (courseStore.courses.length === 0) await courseStore.loadCourses()
    const course = courseStore.courses[0]
    if (!course) {
      actionError.value = "No course is available to start a chat."
      return
    }
    await chatStore.createSession(course.id)
    await router.push("/chat")
  } catch (error) {
    actionError.value = error instanceof Error ? error.message : "Unable to create a new chat"
  }
}

async function openSession(sessionId: number) {
  await chatStore.loadMessages(sessionId)
  router.push("/chat")
}

function startRename(sessionId: number, title: string) {
  editingSessionId.value = sessionId
  sessionTitle.value = title
  actionError.value = ""
}

async function saveRename(sessionId: number) {
  const title = sessionTitle.value.trim()
  if (!title) return
  try {
    await chatStore.renameSession(sessionId, title)
    editingSessionId.value = null
  } catch (error) {
    actionError.value = error instanceof Error ? error.message : "Unable to rename conversation"
  }
}

async function removeSession(sessionId: number) {
  try {
    await chatStore.deleteSession(sessionId)
    actionError.value = ""
  } catch (error) {
    actionError.value = error instanceof Error ? error.message : "Unable to delete conversation"
  }
}
</script>

<template>
  <aside class="hidden min-w-0 space-y-5 lg:block">
    <section class="space-y-3">
      <p class="text-xs font-medium text-muted uppercase tracking-wider">Courses</p>
      <div v-if="loading" class="h-8 animate-pulse rounded-full bg-sage/30" />
      <div v-else>
        <button
          v-for="course in courses"
          :key="course.id"
          class="w-full flex items-center gap-3 px-3 py-2 rounded-xl text-left transition hover:bg-sage/50"
        >
          <span class="text-sm">{{ course.title }}</span>
        </button>
      </div>
    </section>

    <section class="space-y-3">
      <p class="text-xs font-medium text-muted uppercase tracking-wider">Sessions</p>
      <button
        class="w-full rounded-xl bg-moss px-3 py-2 text-sm font-medium text-white"
        @click="newChat"
      >
        + New chat
      </button>
      <div v-if="chatStore.sessions.length === 0" class="text-xs text-muted text-center py-4">
        No conversations yet. Start a conversation.
      </div>
      <div v-else>
        <div
          v-for="session in chatStore.sessions"
          :key="session.id"
          class="w-full flex items-center gap-1 rounded-xl px-2 py-2 text-left transition hover:bg-sage/50"
          :class="chatStore.currentSession?.id === session.id ? 'bg-sage/60' : ''"
        >
          <template v-if="editingSessionId === session.id">
            <input
              v-model="sessionTitle"
              class="min-w-0 flex-1 rounded border border-moss/30 bg-white px-2 py-1 text-sm"
              aria-label="Conversation name"
              @keydown.enter.prevent="saveRename(session.id)"
              @keydown.esc="editingSessionId = null"
            />
            <button class="text-xs font-medium text-moss" @click="saveRename(session.id)">Save</button>
          </template>
          <template v-else>
            <button class="min-w-0 flex-1 truncate text-sm" @click="openSession(session.id)">
              {{ session.title || `Conversation ${session.id}` }}
            </button>
            <span class="text-[10px] text-muted">{{ (session.last_message_at || session.updated_at).slice(5, 10) }}</span>
            <button
              class="rounded px-1 text-xs text-muted hover:bg-white hover:text-moss"
              :aria-label="`Rename ${session.title || 'conversation'}`"
              @click="startRename(session.id, session.title || '')"
            >Rename</button>
            <button
              class="rounded px-1 text-xs text-muted hover:bg-red-50 hover:text-red-700"
              :aria-label="`Delete ${session.title || 'conversation'}`"
              @click="removeSession(session.id)"
            >Delete</button>
          </template>
        </div>
      </div>
      <p v-if="actionError" class="text-xs text-red-700" role="alert">{{ actionError }}</p>
    </section>
  </aside>

  <!-- Mobile drawer toggle -->
  <div class="lg:hidden">
    <button class="p-2 rounded-lg hover:bg-sage/50">
      <svg class="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
        <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M4 6h16M4 12h16M4 18h16" />
      </svg>
    </button>
  </div>
</template>