<script setup lang="ts">
import { useCourseStore } from "@/stores/course"
import { useChatStore } from "@/stores/chat"
import { useRouter } from "vue-router"
import type { Course } from "@/types"

const courseStore = useCourseStore()
const chatStore = useChatStore()
const router = useRouter()

const courses = courseStore.courses
const loading = courseStore.loading

function selectCourse(course: Course) {
  courseStore.loadConcepts(course.id)
  router.push("/")
}
</script>

<template>
  <aside class="hidden w-72 flex-col space-y-5 lg:block">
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
        <button class="w-full flex items-center gap-3 px-3 py-2 rounded-xl text-left border border-dashed border-moss text-moss text-sm hover:bg-sage/50">
          <span>+ New course</span>
        </button>
      </div>
    </section>

    <section class="space-y-3">
      <p class="text-xs font-medium text-muted uppercase tracking-wider">Sessions</p>
      <div v-if="chatStore.sessions.length === 0" class="text-xs text-muted text-center py-4">
        No sessions yet. Start a conversation.
      </div>
      <div v-else>
        <button
          v-for="session in chatStore.sessions"
          :key="session.id"
          class="w-full flex items-center justify-between px-3 py-2 rounded-xl text-left transition hover:bg-sage/50"
          @click="router.push('/')"
        >
          <span class="text-sm truncate">Session {{ session.id }}</span>
          <span class="text-[10px] text-muted">{{ session.created_at.slice(5, 10) }}</span>
        </button>
      </div>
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