<script setup lang="ts">
import { onMounted, ref } from "vue"
import { getMastery } from "@/lib/api"
import type { MasteryOut } from "@/types"

const mastery = ref<MasteryOut[]>([])
const loading = ref(false)

onMounted(async () => {
  loading.value = true
  try {
    mastery.value = await getMastery()
  } finally {
    loading.value = false
  }
})
</script>

<template>
  <main class="min-h-screen bg-paper text-ink">
    <div class="mx-auto max-w-4xl px-5 py-12 sm:px-8">
      <h1 class="text-3xl font-semibold tracking-tight sm:text-4xl">Progress Dashboard</h1>
      <p class="mt-4 text-lg text-muted">
        Mastery per concept. Weak concepts are revisited through spaced repetition.
      </p>

      <div v-if="loading" class="mt-12 text-center text-muted">
        Loading mastery data...
      </div>

      <div v-else-if="mastery.length === 0" class="mt-12 rounded-3xl bg-sage/40 p-8 text-center">
        <p class="text-sm text-muted">No mastery data yet. Start chatting to build your learner model.</p>
      </div>

      <div v-else class="mt-12 space-y-4">
        <div
          v-for="m in mastery"
          :key="m.concept_id"
          class="p-4 rounded-xl border border-black/5 bg-white"
        >
          <div class="flex items-center justify-between mb-2">
            <span class="text-sm font-medium">{{ m.concept_name }}</span>
            <span class="text-xs font-mono">{{ (m.score * 100).toFixed(0) }}%</span>
          </div>
          <div class="w-full bg-sage/30 rounded-full h-2">
            <div
              class="h-2 rounded-full bg-moss"
              :style="{ width: Math.round(m.score * 100) + '%' }"
            />
          </div>
          <p class="text-[11px] text-muted mt-1">{{ m.classification }}</p>
        </div>
      </div>
    </div>
  </main>
</template>