<script setup lang="ts">
import { computed, onMounted, ref } from "vue"
import {
  getActivityAttempts,
  getMastery,
  getMyAchievements,
  getRewardSummary,
} from "@/lib/api"
import type {
  ActivityAttempt,
  MasteryOut,
  MyAchievementsOut,
  RewardSummaryOut,
} from "@/types"

const activities = ref<ActivityAttempt[]>([])
const mastery = ref<MasteryOut[]>([])
const achievements = ref<MyAchievementsOut | null>(null)
const rewards = ref<RewardSummaryOut | null>(null)
const errors = ref<string[]>([])
const loading = ref(true)

const recentAchievement = computed(() =>
  [...(achievements.value?.earned ?? [])]
    .sort((left, right) => (right.earned_at ?? "").localeCompare(left.earned_at ?? ""))[0],
)

onMounted(async () => {
  const [activityResult, masteryResult, achievementResult, rewardResult] = await Promise.allSettled([
    getActivityAttempts(),
    getMastery(),
    getMyAchievements(),
    getRewardSummary(),
  ])
  if (activityResult.status === "fulfilled") activities.value = activityResult.value
  else errors.value.push("Activity history could not be loaded.")
  if (masteryResult.status === "fulfilled") mastery.value = masteryResult.value
  else errors.value.push("Learning progress could not be loaded.")
  if (achievementResult.status === "fulfilled") achievements.value = achievementResult.value
  else errors.value.push("Achievements could not be loaded.")
  if (rewardResult.status === "fulfilled") rewards.value = rewardResult.value
  else errors.value.push("Reward points could not be loaded.")
  loading.value = false
})
</script>

<template>
  <main class="mx-auto max-w-6xl px-5 py-8 sm:px-8">
    <p class="text-sm font-semibold uppercase tracking-wider text-moss">Your learning journey</p>
    <h1 class="mt-2 text-3xl font-semibold sm:text-4xl">Progress & achievements</h1>
    <p class="mt-3 max-w-2xl text-muted">Celebrate what you have learned and see what you can explore next.</p>

    <p v-if="loading" class="mt-8 text-muted" role="status">Loading your progress...</p>
    <template v-else>
      <div v-if="errors.length" class="mt-6 space-y-2 rounded-2xl bg-amber-50 p-4 text-sm text-amber-900" role="status">
        <p v-for="error in errors" :key="error">{{ error }}</p>
      </div>

      <section class="mt-6 grid gap-4 sm:grid-cols-3">
        <div class="rounded-3xl bg-moss p-6 text-white">
          <p class="text-sm text-white/75">Total points</p>
          <p class="mt-2 text-4xl font-semibold">{{ rewards?.total_points ?? "—" }}</p>
        </div>
        <div class="rounded-3xl border border-black/5 bg-white p-6">
          <p class="text-sm text-muted">Achievements earned</p>
          <p class="mt-2 text-4xl font-semibold">{{ achievements?.earned.length ?? "—" }}</p>
        </div>
        <div class="rounded-3xl border border-black/5 bg-white p-6">
          <p class="text-sm text-muted">Learning checks</p>
          <p class="mt-2 text-4xl font-semibold">{{ mastery?.reduce((total, item) => total + item.attempts, 0) ?? "—" }}</p>
        </div>
      </section>

      <section v-if="recentAchievement" class="mt-6 rounded-3xl border border-moss/15 bg-sage/30 p-6">
        <p class="text-xs font-semibold uppercase tracking-wider text-moss">Recently unlocked</p>
        <h2 class="mt-2 text-xl font-semibold">{{ recentAchievement.icon }} {{ recentAchievement.name }}</h2>
        <p class="mt-1 text-sm text-muted">{{ recentAchievement.description }}</p>
      </section>

      <section class="mt-6 rounded-3xl border border-black/5 bg-white p-6 sm:p-8">
        <h2 class="text-xl font-semibold">Achievements</h2>
        <p class="mt-1 text-sm text-muted">Earned by completing learning activities. Experiment achievements will unlock only after a real experiment activity is supported.</p>
        <div v-if="!achievements" class="mt-4 text-sm text-muted">Achievements are unavailable right now.</div>
        <div v-else class="mt-5 grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
          <article v-for="item in achievements.earned" :key="item.id" class="rounded-2xl bg-sage/30 p-4">
            <p class="font-semibold">{{ item.icon }} {{ item.name }}</p>
            <p class="mt-2 text-sm text-muted">{{ item.description }}</p>
          </article>
          <article v-for="item in achievements.locked" :key="item.id" class="rounded-2xl border border-dashed border-black/15 p-4">
            <p class="font-semibold">🔒 {{ item.name }}</p>
            <p class="mt-2 text-sm text-muted">{{ item.description }}</p>
          </article>
        </div>
      </section>

      <section class="mt-6 grid gap-6 lg:grid-cols-2">
        <div class="rounded-3xl border border-black/5 bg-white p-6">
          <h2 class="text-lg font-semibold">Activity history</h2>
          <p v-if="!activities.length" class="mt-3 text-sm text-muted">Your started and completed activities will appear here.</p>
          <ul v-else class="mt-4 divide-y divide-black/5">
            <li v-for="activity in activities" :key="activity.id" class="flex items-center justify-between gap-3 py-3 text-sm">
              <span>{{ activity.activity_key }}</span>
              <span :class="activity.completed ? 'text-moss' : 'text-muted'">{{ activity.completed ? "Completed" : "Started" }}</span>
            </li>
          </ul>
        </div>
        <div class="rounded-3xl border border-black/5 bg-white p-6">
          <h2 class="text-lg font-semibold">Points earned</h2>
          <p v-if="!rewards?.recent_events.length" class="mt-3 text-sm text-muted">Complete an activity to earn points.</p>
          <ul v-else class="mt-4 divide-y divide-black/5">
            <li v-for="event in rewards.recent_events" :key="event.id" class="flex items-center justify-between gap-3 py-3 text-sm">
              <span>{{ event.reason }}</span>
              <span class="font-semibold text-moss">+{{ event.points }}</span>
            </li>
          </ul>
        </div>
      </section>
    </template>
  </main>
</template>
