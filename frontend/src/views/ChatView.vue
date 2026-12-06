<script setup lang="ts">
import { onMounted, ref } from "vue"
import { useRoute } from "vue-router"
import { useChatStore } from "@/stores/chat"
import { useCourseStore } from "@/stores/course"
import ChatMessage from "@/components/ChatMessage.vue"
import ChatInput from "@/components/ChatInput.vue"
import ConceptBadge from "@/components/ConceptBadge.vue"
import Sidebar from "@/components/Sidebar.vue"
import { listConcepts, saveActivityAttempt } from "@/lib/api"
import type { Course } from "@/types"

const chat = useChatStore()
const courseStore = useCourseStore()
const route = useRoute()

const selectedCourse = ref<Course | null>(null)

onMounted(async () => {
  await courseStore.loadCourses()
  await chat.loadSessions()
  const course = courseStore.courses[0]
  if (!course) return

  selectedCourse.value = course
  courseStore.concepts = await listConcepts(course.id)

  const context = typeof route.query.context === "string" ? route.query.context : ""
  const activity = typeof route.query.activity === "string" ? route.query.activity : ""
  if (context && activity) {
    const activityType = route.query.activityType === "human_values" ? "human_values" : "curiosity"
    await chat.createSession(course.id, activityType === "human_values" ? "Human Values reflection" : "Curiosity exploration")
    const initialPrompt = activityType === "human_values"
      ? context
      : `Let us explore this curiosity question: ${context}. Please guide me with Socratic questions and do not reveal the answer immediately.`
    await chat.sendMessage(initialPrompt)
    if (!chat.error) {
      try {
        await saveActivityAttempt({
          activity_type: activityType,
          activity_key: activity,
          response_data: { completed_in_tutor: true },
          completed: true,
          reflection: activityType === "human_values" ? context : null,
        })
      } catch (requestError) {
        chat.error = requestError instanceof Error ? requestError.message : "Unable to save activity progress"
      }
    }
    return
  }

  if (chat.currentSession) return
  if (chat.sessions.length > 0) {
    await chat.loadMessages(chat.sessions[0].id)
  } else {
    await chat.createSession(course.id)
  }
})

function handleSendImage(payload: { file: File; message: string }) {
  chat.sendImage(payload.file, payload.message)
}
</script>

<template>
  <main class="min-h-screen bg-paper text-ink">
    <div class="mx-auto grid max-w-7xl gap-6 px-5 py-8 sm:px-8 lg:grid-cols-[minmax(0,250px)_minmax(0,1fr)_300px]">
      <Sidebar />

      <section class="flex flex-col h-[calc(100vh-9rem)] rounded-3xl bg-white p-5 shadow-card sm:p-8">
        <div class="mb-6 flex items-center justify-between">
          <div>
            <p class="text-sm font-medium text-moss uppercase tracking-wider">Your personal tutor</p>
            <h1 class="text-xl font-semibold tracking-tight">{{ selectedCourse?.title || "Select a course" }}</h1>
          </div>
        </div>

        <p v-if="chat.error" class="mb-3 rounded-xl bg-red-50 px-4 py-2 text-sm text-red-700" role="alert">
          {{ chat.error }}
        </p>

        <div class="flex-1 overflow-y-auto space-y-5 pb-4" aria-live="polite">
          <p v-if="chat.loading" class="text-center text-muted py-4" role="status">Tutor is thinking...</p>
          <div v-if="chat.messages.length === 0" class="text-center text-muted py-10">
            <p>Start a conversation with your tutor.</p>
          </div>
          <ChatMessage v-for="message in chat.messages" :key="message.id" :message="message" />
        </div>

        <ChatInput
          :disabled="!chat.currentSession"
          :uploading="chat.uploadingImage"
          :upload-progress="chat.uploadProgress"
          @send="chat.sendMessage"
          @send-image="handleSendImage"
        />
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
      </aside>
    </div>
  </main>
</template>
