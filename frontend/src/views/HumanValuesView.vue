<script setup lang="ts">
import { onMounted, ref } from "vue"
import { useRouter } from "vue-router"
import { getHumanValuesScenarios, saveActivityAttempt } from "@/lib/api"
import type { HumanValuesScenario } from "@/types"

const router = useRouter()
const scenarios = ref<HumanValuesScenario[]>([])
const selected = ref<HumanValuesScenario | null>(null)
const response = ref("")
const loading = ref(true)
const sending = ref(false)
const error = ref("")

onMounted(async () => {
  try {
    scenarios.value = await getHumanValuesScenarios()
    selected.value = scenarios.value[0] ?? null
  } catch (requestError) {
    error.value = requestError instanceof Error ? requestError.message : "Unable to load scenarios"
  } finally {
    loading.value = false
  }
})

function chooseScenario(scenario: HumanValuesScenario) {
  selected.value = scenario
  response.value = ""
  error.value = ""
}

function chooseOption(option: string) {
  response.value = option
}

async function discussWithTutor() {
  if (!selected.value || !response.value.trim()) return
  sending.value = true
  error.value = ""
  try {
    const scenario = selected.value
    const studentResponse = response.value.trim()
    await saveActivityAttempt({
      activity_type: "human_values",
      activity_key: scenario.id,
      response_data: { scenario_id: scenario.id, started: true },
      completed: false,
      reflection: studentResponse,
    })
    const context = [
      "[Human Values reflection]",
      `Scenario: ${scenario.title}. ${scenario.situation}`,
      `My response: ${studentResponse}`,
    ].join("\n")
    await router.push({
      path: "/chat",
      query: { context, activity: scenario.id, activityType: "human_values" },
    })
  } catch (requestError) {
    error.value = requestError instanceof Error ? requestError.message : "Unable to continue reflection"
  } finally {
    sending.value = false
  }
}
</script>

<template>
  <main class="mx-auto max-w-6xl px-5 py-8 sm:px-8">
    <p class="text-sm font-semibold uppercase tracking-wider text-moss">Human Values</p>
    <h1 class="mt-2 text-3xl font-semibold sm:text-4xl">Choices, feelings and perspective</h1>
    <p class="mt-3 max-w-2xl text-muted">There may be more than one thoughtful response. Your goal is to explain your reasoning and consider other perspectives.</p>

    <p v-if="loading" class="mt-8 text-muted" role="status">Loading scenarios...</p>
    <p v-else-if="error" class="mt-8 rounded-2xl bg-red-50 p-4 text-red-700" role="alert">{{ error }}</p>

    <div v-else class="mt-8 grid gap-6 lg:grid-cols-[220px_minmax(0,1fr)]">
      <aside class="flex gap-2 overflow-x-auto lg:flex-col">
        <button
          v-for="scenario in scenarios"
          :key="scenario.id"
          class="min-w-44 rounded-2xl border p-4 text-left lg:w-full"
          :class="selected?.id === scenario.id ? 'border-moss bg-sage/30' : 'border-black/5 bg-white'"
          @click="chooseScenario(scenario)"
        >
          <span class="text-xs text-muted">{{ scenario.human_values.join(" · ") }}</span>
          <span class="mt-1 block text-sm font-semibold">{{ scenario.title }}</span>
        </button>
      </aside>

      <section v-if="selected" class="rounded-3xl border border-black/5 bg-white p-6 shadow-card sm:p-8">
        <span class="text-xs font-semibold uppercase tracking-wider text-moss">{{ selected.human_values.join(" · ") }}</span>
        <h2 class="mt-2 text-2xl font-semibold">{{ selected.title }}</h2>
        <p class="mt-4 rounded-2xl bg-[#f1eee4] p-5 text-lg leading-8">{{ selected.situation }}</p>
        <p class="mt-6 font-semibold">What would you do?</p>
        <div v-if="selected.possible_choices?.length" class="mt-3 grid gap-2 sm:grid-cols-2">
          <button
            v-for="option in selected.possible_choices"
            :key="option"
            class="rounded-xl border border-moss/15 p-3 text-left text-sm hover:bg-sage/30"
            @click="chooseOption(option)"
          >
            {{ option }}
          </button>
        </div>
        <textarea
          v-model="response"
          class="mt-4 min-h-28 w-full rounded-2xl border border-black/10 p-4"
          placeholder="Write your response, or explain a choice..."
        />
        <div class="mt-4 flex flex-wrap gap-3">
          <button class="rounded-xl bg-moss px-5 py-3 text-sm font-semibold text-white disabled:opacity-60" :disabled="sending || !response.trim()" @click="discussWithTutor">
            {{ sending ? "Opening tutor..." : "Discuss with tutor" }}
          </button>
        </div>
      </section>
    </div>
  </main>
</template>
