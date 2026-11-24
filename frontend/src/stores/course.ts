import { defineStore } from "pinia"
import { ref } from "vue"
import { listCourses, listConcepts } from "@/lib/api"
import type { Course, Concept } from "@/types"

export const useCourseStore = defineStore("course", () => {
  const courses = ref<Course[]>([])
  const concepts = ref<Concept[]>([])
  const loading = ref(false)

  async function loadCourses() {
    loading.value = true
    try {
      courses.value = await listCourses()
    } finally {
      loading.value = false
    }
  }

  async function loadConcepts(courseId: number) {
    loading.value = true
    try {
      concepts.value = await listConcepts(courseId)
    } finally {
      loading.value = false
    }
  }

  return { courses, concepts, loading, loadCourses, loadConcepts }
})