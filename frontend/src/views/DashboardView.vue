<script setup lang="ts">
import { onMounted, ref } from "vue"
import { useRouter } from "vue-router"
import { useAuthStore } from "@/stores/auth"
import { getActivityAttempts, getCuriosityCards, getProfile, saveActivityAttempt } from "@/lib/api"
import type { ActivityAttempt, CuriosityCard, StudentProfile } from "@/types"

const router = useRouter()
const auth = useAuthStore()
const card = ref<CuriosityCard | null>(null)
const profile = ref<StudentProfile | null>(null)
const activities = ref<ActivityAttempt[]>([])
const loading = ref(true)
const error = ref("")
const profileError = ref("")
const activityError = ref("")
const exploring = ref(false)

onMounted(async () => {
  const [cardsResult, profileResult, activitiesResult] = await Promise.allSettled([
    getCuriosityCards(),
    getProfile(),
    getActivityAttempts(),
  ])
  if (cardsResult.status === "fulfilled") {
    card.value = cardsResult.value[0] ?? null
  } else {
    error.value = cardsResult.reason instanceof Error ? cardsResult.reason.message : "Unable to load curiosity cards"
  }
  if (profileResult.status === "fulfilled") {
    profile.value = profileResult.value
  } else {
    profileError.value = profileResult.reason instanceof Error ? profileResult.reason.message : "Unable to load your profile"
  }
  if (activitiesResult.status === "fulfilled") {
    activities.value = activitiesResult.value
  } else {
    activityError.value = activitiesResult.reason instanceof Error ? activitiesResult.reason.message : "Unable to load recent activity"
  }
  loading.value = false
})

function cardIllustration(value: CuriosityCard) {
  if (value.image_url) return value.image_url
  if (value.id.includes("flower")) return "🌼"
  if (value.id.includes("shadow")) return "☀️"
  if (value.id.includes("airplane")) return "✈️"
  if (value.id.includes("thunder")) return "⛈️"
  return "🍎"
}

async function exploreCard() {
  if (!card.value || exploring.value) return
  exploring.value = true
  error.value = ""
  try {
    await saveActivityAttempt({
      activity_type: "curiosity",
      activity_key: card.value.id,
      response_data: { started: true, subject: card.value.subject },
      completed: false,
    })
    await router.push({ path: "/chat", query: { context: card.value.curiosity_question, activity: card.value.id } })
  } catch (requestError) {
    error.value = requestError instanceof Error ? requestError.message : "Unable to start this activity"
  } finally {
    exploring.value = false
  }
}
</script>

<template>
  <main class="mx-auto max-w-7xl px-5 py-8 sm:px-8">
    <p v-if="loading" class="text-muted" role="status">Preparing your dashboard...</p>

    <template v-else>
      <p v-if="error" class="mb-5 rounded-2xl bg-red-50 p-4 text-red-700" role="alert">{{ error }}</p>
      <section class="rounded-3xl bg-moss p-7 text-white sm:p-9">
        <p class="text-sm font-medium text-white/70">Welcome back</p>
        <h1 class="mt-1 text-3xl font-semibold tracking-tight sm:text-4xl">{{ auth.user?.username || "Learner" }}, what will you explore today?</h1>
        <p class="mt-3 text-white/80">
          {{ profile?.grade_level || "Grade 5" }} · {{ profile?.interests?.join(", ") || "Curious learner" }}
        </p>
        <router-link to="/chat" class="mt-6 inline-block rounded-xl bg-white px-5 py-3 text-sm font-semibold text-moss">
          Open My Tutor
        </router-link>
      </section>

      <div v-if="profileError" class="mt-4 rounded-xl bg-amber-50 p-3 text-sm text-amber-800" role="status">
        {{ profileError }}
      </div>

      <div class="mt-6 grid gap-6 lg:grid-cols-[minmax(0,1.5fr)_minmax(280px,0.75fr)]">
        <section class="overflow-hidden rounded-3xl border border-black/5 bg-white shadow-card">
          <div class="grid min-h-56 sm:grid-cols-[0.8fr_1.2fr]">
            <div class="grid min-h-48 place-items-center bg-sage/30 text-8xl" aria-hidden="true">
              <img v-if="card?.image_url" :src="card.image_url" :alt="card.title" class="h-full w-full object-cover" />
              <span v-else>{{ card ? cardIllustration(card) : "✨" }}</span>
            </div>
            <div class="p-6 sm:p-8">
              <p class="text-xs font-semibold uppercase tracking-wider text-moss">Featured curiosity · {{ card?.subject }}</p>
              <template v-if="card">
                <h2 class="mt-3 text-2xl font-semibold">{{ card.curiosity_question }}</h2>
                <p class="mt-3 text-muted">{{ card.description }}</p>
                <div class="mt-5 flex flex-wrap items-center gap-3">
                  <button class="rounded-xl bg-moss px-5 py-3 text-sm font-semibold text-white disabled:opacity-60" :disabled="exploring" @click="exploreCard">
                    {{ exploring ? "Starting..." : "Explore" }}
                  </button>
                  <span class="rounded-full bg-sage/40 px-3 py-1 text-xs text-muted">{{ card.estimated_minutes }} minutes</span>
                  <span class="rounded-full bg-sage/40 px-3 py-1 text-xs text-muted">{{ card.topic }}</span>
                </div>
              </template>
              <p v-else class="mt-4 text-muted">No curiosity cards are available right now.</p>
            </div>
          </div>
        </section>

        <section class="flex flex-col justify-between rounded-3xl border border-black/5 bg-white p-6 shadow-card">
          <div>
            <p class="text-xs font-semibold uppercase tracking-wider text-moss">Your learning journey</p>
            <h2 class="mt-3 text-xl font-semibold">Every question is a step forward.</h2>
            <p class="mt-2 text-sm text-muted">See your learning progress, points and achievements in one place.</p>
          </div>
          <router-link to="/progress" class="mt-5 inline-flex w-fit rounded-xl bg-moss px-4 py-3 text-sm font-semibold text-white">
            View progress
          </router-link>
        </section>
      </div>

      <div class="mt-6 grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
        <router-link to="/human-values" class="rounded-3xl bg-[#f1eee4] p-6 transition hover:-translate-y-0.5">
          <p class="text-xs font-semibold uppercase tracking-wider text-moss">Reflect</p>
          <h2 class="mt-2 text-xl font-semibold">Human Values</h2>
          <p class="mt-2 text-sm text-muted">Explore fair, kind and responsible choices.</p>
        </router-link>
        <router-link to="/language-development" class="rounded-3xl bg-[#edf2e9] p-6 transition hover:-translate-y-0.5">
          <p class="text-xs font-semibold uppercase tracking-wider text-moss">Communicate</p>
          <h2 class="mt-2 text-xl font-semibold">Language Development</h2>
          <p class="mt-2 text-sm text-muted">Listen, speak, read and write.</p>
        </router-link>
        <router-link to="/mapping" class="rounded-3xl bg-[#eaf0ee] p-6 transition hover:-translate-y-0.5">
          <p class="text-xs font-semibold uppercase tracking-wider text-moss">Explore</p>
          <h2 class="mt-2 text-xl font-semibold">Interactive Mapping</h2>
          <p class="mt-2 text-sm text-muted">Locate Indian states and historical places on the map.</p>
        </router-link>
        <section class="rounded-3xl border border-black/5 bg-white p-6">
          <p class="text-xs font-semibold uppercase tracking-wider text-moss">Recent activity</p>
          <p v-if="activityError" class="mt-3 text-sm text-red-700" role="alert">{{ activityError }}</p>
          <p v-else-if="activities.length === 0" class="mt-3 text-sm text-muted">No activities completed yet.</p>
          <ul v-else class="mt-3 space-y-2">
            <li v-for="activity in activities.slice(0, 3)" :key="activity.id" class="flex justify-between gap-2 text-sm">
              <span class="truncate">{{ activity.activity_key }}</span>
              <span class="shrink-0" :class="activity.completed ? 'text-moss' : 'text-muted'">{{ activity.completed ? "Completed" : "Started" }}</span>
            </li>
          </ul>
        </section>
      </div>
    </template>
  </main>
</template>
