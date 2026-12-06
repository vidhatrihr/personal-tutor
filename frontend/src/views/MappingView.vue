<script setup lang="ts">
import { computed, onMounted, ref } from "vue"
import InteractiveMap from "@/components/InteractiveMap.vue"
import {
  getMapActivities,
  getMapAttempts,
  getMapProgress,
  submitMapAttempt,
} from "@/lib/api"
import type {
  MapActivity,
  MapAttemptOut,
  MapCompetencyProgress,
} from "@/types"

const activities = ref<MapActivity[]>([])
const attribution = ref<Record<string, string>>({})
const progress = ref<MapCompetencyProgress | null>(null)
const attempts = ref<MapAttemptOut[]>([])
const geojsonCache = ref<Record<string, GeoJSON.FeatureCollection>>({})

const currentActivity = ref<MapActivity | null>(null)
const hintsShown = ref(0)
const selectedRegion = ref<string | null>(null)
const correctRegion = ref<string | null>(null)
const incorrectRegion = ref<string | null>(null)
const selectedCoordinate = ref<{ lat: number; lng: number } | null>(null)
const lastAttempt = ref<MapAttemptOut | null>(null)

const loading = ref(true)
const submitting = ref(false)
const error = ref("")

const currentGeojson = computed(() => {
  if (!currentActivity.value) return null
  return geojsonCache.value[currentActivity.value.map_asset] ?? null
})

const completedSet = computed(() => {
  return new Set(progress.value?.completed_activity_ids ?? [])
})

const currentIndex = computed(() => {
  if (!currentActivity.value) return -1
  return activities.value.findIndex((item) => item.id === currentActivity.value?.id)
})

const visibleHints = computed(() => {
  if (!currentActivity.value) return []
  return currentActivity.value.hints.slice(0, hintsShown.value)
})

const hasMoreHints = computed(() => {
  if (!currentActivity.value) return false
  return hintsShown.value < currentActivity.value.hints.length
})

const targetCoordinateForMap = computed(() => {
  if (
    !currentActivity.value ||
    currentActivity.value.activity_type !== "find_location" ||
    !lastAttempt.value?.is_correct
  ) {
    return null
  }
  const { lat, lng, name } = currentActivity.value.target_location
  if (typeof lat !== "number" || typeof lng !== "number") return null
  return { lat, lng, name }
})

async function loadMapAsset(assetPath: string) {
  if (geojsonCache.value[assetPath]) return
  const response = await fetch(assetPath)
  if (!response.ok) {
    throw new Error(`Unable to load map dataset (${assetPath})`)
  }
  const data = (await response.json()) as GeoJSON.FeatureCollection
  geojsonCache.value = {
    ...geojsonCache.value,
    [assetPath]: data,
  }
}

function resetInteractionState() {
  hintsShown.value = 0
  selectedRegion.value = null
  correctRegion.value = null
  incorrectRegion.value = null
  selectedCoordinate.value = null
  lastAttempt.value = null
  error.value = ""
}

async function selectActivity(activity: MapActivity) {
  currentActivity.value = activity
  resetInteractionState()
  try {
    await loadMapAsset(activity.map_asset)
  } catch (requestError) {
    error.value = requestError instanceof Error ? requestError.message : "Unable to load map"
  }
}

function showNextHint() {
  if (!hasMoreHints.value) return
  hintsShown.value += 1
}

async function refreshProgress() {
  const [progressData, attemptList] = await Promise.all([
    getMapProgress(),
    getMapAttempts(),
  ])
  progress.value = progressData
  attempts.value = attemptList
}

async function onSelectRegion(regionName: string) {
  if (!currentActivity.value || submitting.value) return
  selectedRegion.value = regionName
  correctRegion.value = null
  incorrectRegion.value = null
  submitting.value = true
  error.value = ""
  try {
    const attempt = await submitMapAttempt({
      activity_id: currentActivity.value.id,
      selected_region: regionName,
      hints_used: hintsShown.value,
    })
    lastAttempt.value = attempt
    if (attempt.is_correct) {
      correctRegion.value = regionName
    } else {
      incorrectRegion.value = regionName
    }
    await refreshProgress()
  } catch (requestError) {
    error.value = requestError instanceof Error ? requestError.message : "Unable to evaluate selection"
  } finally {
    submitting.value = false
  }
}

async function onSelectCoordinate(coord: { lat: number; lng: number }) {
  if (!currentActivity.value || submitting.value) return
  selectedCoordinate.value = coord
  submitting.value = true
  error.value = ""
  try {
    const attempt = await submitMapAttempt({
      activity_id: currentActivity.value.id,
      selected_coordinate: coord,
      hints_used: hintsShown.value,
    })
    lastAttempt.value = attempt
    await refreshProgress()
  } catch (requestError) {
    error.value = requestError instanceof Error ? requestError.message : "Unable to evaluate location"
  } finally {
    submitting.value = false
  }
}

async function goToNextActivity() {
  if (currentIndex.value < 0 || activities.value.length === 0) return
  const nextIdx = (currentIndex.value + 1) % activities.value.length
  await selectActivity(activities.value[nextIdx])
}

onMounted(async () => {
  try {
    const [activitiesRes, progressRes, attemptsRes] = await Promise.all([
      getMapActivities(),
      getMapProgress(),
      getMapAttempts(),
    ])
    activities.value = activitiesRes.activities
    attribution.value = activitiesRes.attribution
    progress.value = progressRes
    attempts.value = attemptsRes
    if (activities.value.length > 0) {
      await selectActivity(activities.value[0])
    }
  } catch (requestError) {
    error.value = requestError instanceof Error ? requestError.message : "Unable to load mapping activities"
  } finally {
    loading.value = false
  }
})
</script>

<template>
  <main class="mx-auto max-w-7xl px-5 py-8 sm:px-8">
    <div class="flex flex-wrap items-end justify-between gap-4">
      <div>
        <p class="text-sm font-semibold uppercase tracking-wider text-moss">Interactive Mapping</p>
        <h1 class="mt-2 text-3xl font-semibold tracking-tight sm:text-4xl">Explore maps and locations</h1>
        <p class="mt-2 max-w-2xl text-muted">
          Click geographical regions or place location markers to build map-reading confidence.
        </p>
      </div>
      <div
        v-if="progress"
        class="rounded-2xl border border-moss/15 bg-white px-5 py-3 shadow-card"
        aria-label="Mapping progress"
      >
        <p class="text-xs font-semibold uppercase tracking-wider text-moss">Progress</p>
        <p class="mt-1 text-lg font-semibold">
          {{ progress.completed_activities }} of {{ progress.total_activities }} completed
        </p>
        <p class="text-xs text-muted">
          {{ progress.correct_attempts }} correct out of {{ progress.total_attempts }} attempts
        </p>
      </div>
    </div>

    <p v-if="loading" class="mt-8 text-muted" role="status">Loading mapping activities...</p>

    <div v-else class="mt-8 grid gap-6 lg:grid-cols-[270px_minmax(0,1fr)]">
      <aside class="space-y-4">
        <section class="rounded-3xl border border-black/5 bg-white p-5 shadow-card">
          <p class="text-xs font-semibold uppercase tracking-wider text-muted">Activities</p>
          <div class="mt-3 space-y-2">
            <button
              v-for="activity in activities"
              :key="activity.id"
              type="button"
              class="w-full rounded-2xl border p-3 text-left transition"
              :class="
                currentActivity?.id === activity.id
                  ? 'border-moss bg-sage/40'
                  : 'border-black/5 bg-paper hover:bg-sage/20'
              "
              @click="selectActivity(activity)"
            >
              <div class="flex items-center justify-between gap-2">
                <span class="text-xs font-medium text-moss">{{ activity.competency }}</span>
                <span
                  v-if="completedSet.has(activity.id)"
                  class="rounded-full bg-moss px-2 py-0.5 text-[10px] font-semibold text-white"
                >
                  Done
                </span>
              </div>
              <span class="mt-1 block text-sm font-semibold">{{ activity.title }}</span>
              <span class="mt-0.5 block text-[11px] capitalize text-muted">
                {{ activity.activity_type === "find_region" ? "Region selection" : "Location marker" }} · {{ activity.difficulty }}
              </span>
            </button>
          </div>
        </section>

        <section v-if="progress" class="rounded-3xl border border-black/5 bg-white p-5 shadow-card">
          <p class="text-xs font-semibold uppercase tracking-wider text-muted">Competencies</p>
          <div class="mt-3 space-y-3">
            <div v-for="(counts, name) in progress.competencies" :key="name">
              <div class="flex justify-between text-xs font-medium">
                <span>{{ name }}</span>
                <span>{{ counts.completed }}/{{ counts.total }}</span>
              </div>
              <div class="mt-1 h-2 overflow-hidden rounded-full bg-sage/40">
                <div
                  class="h-full rounded-full bg-moss"
                  :style="{ width: `${counts.total ? Math.round((counts.completed / counts.total) * 100) : 0}%` }"
                />
              </div>
            </div>
          </div>
        </section>
      </aside>

      <section v-if="currentActivity" class="space-y-5 rounded-3xl border border-black/5 bg-white p-6 shadow-card sm:p-8">
        <div class="flex flex-wrap items-start justify-between gap-4">
          <div>
            <div class="flex flex-wrap items-center gap-2 text-xs font-semibold uppercase tracking-wider text-moss">
              <span>{{ currentActivity.competency }}</span>
              <span>·</span>
              <span>{{ currentActivity.grade_level }}</span>
              <span>·</span>
              <span class="capitalize">{{ currentActivity.difficulty }}</span>
            </div>
            <h2 class="mt-2 text-2xl font-semibold">{{ currentActivity.title }}</h2>
            <p class="mt-1 text-sm text-muted">{{ currentActivity.learning_objective }}</p>
          </div>
          <span
            v-if="completedSet.has(currentActivity.id)"
            class="rounded-full bg-sage/50 px-3 py-1 text-xs font-semibold text-moss"
          >
            Completed
          </span>
        </div>

        <div class="rounded-2xl bg-[#f1eee4] p-4">
          <p class="text-base font-medium text-ink">{{ currentActivity.instructions }}</p>
          <p
            v-if="currentActivity.activity_type === 'find_location' && currentActivity.target_location.source"
            class="mt-1 text-xs text-muted"
          >
            Reference source: {{ currentActivity.target_location.source }}
          </p>
        </div>

        <p v-if="error" class="rounded-2xl bg-red-50 p-3 text-sm text-red-700" role="alert">
          {{ error }}
        </p>

        <InteractiveMap
          :geojson="currentGeojson"
          :mode="currentActivity.activity_type"
          :selected-region="selectedRegion"
          :correct-region="correctRegion"
          :incorrect-region="incorrectRegion"
          :selected-coordinate="selectedCoordinate"
          :target-coordinate="targetCoordinateForMap"
          :feature-property="currentActivity.target_location.feature_property || 'shapeName'"
          @select-region="onSelectRegion"
          @select-coordinate="onSelectCoordinate"
        />

        <div class="flex flex-wrap items-center gap-3">
          <button
            type="button"
            class="rounded-xl border border-moss/25 px-4 py-2 text-sm font-semibold text-moss transition hover:bg-sage/30 disabled:opacity-50"
            :disabled="!hasMoreHints"
            @click="showNextHint"
          >
            {{ hasMoreHints ? `Show hint (${hintsShown}/${currentActivity.hints.length})` : "All hints shown" }}
          </button>
          <button
            v-if="lastAttempt?.is_correct && activities.length > 1"
            type="button"
            class="rounded-xl bg-moss px-4 py-2 text-sm font-semibold text-white transition hover:bg-moss/90"
            @click="goToNextActivity"
          >
            Next activity
          </button>
          <span v-if="submitting" class="text-xs text-muted" role="status">Checking selection...</span>
        </div>

        <div v-if="visibleHints.length" class="space-y-2 rounded-2xl border border-moss/15 bg-sage/20 p-4">
          <p class="text-xs font-semibold uppercase tracking-wider text-moss">Hints</p>
          <ul class="space-y-1 text-sm text-ink">
            <li v-for="(hint, index) in visibleHints" :key="index">
              <strong>Hint {{ index + 1 }}:</strong> {{ hint }}
            </li>
          </ul>
        </div>

        <div
          v-if="lastAttempt"
          class="rounded-2xl border p-4"
          :class="
            lastAttempt.is_correct
              ? 'border-moss/30 bg-sage/30 text-ink'
              : 'border-red-200 bg-red-50 text-red-900'
          "
          role="status"
        >
          <div class="flex flex-wrap items-center justify-between gap-2">
            <p class="font-semibold">
              {{ lastAttempt.is_correct ? "Correct!" : "Keep trying" }}
            </p>
            <span class="text-xs font-semibold">
              Score: {{ Math.round(lastAttempt.score * 100) }}% · Hints used: {{ lastAttempt.hints_used }}
            </span>
          </div>
          <p class="mt-1 text-sm">{{ lastAttempt.feedback }}</p>
          <p v-if="lastAttempt.distance_km !== null" class="mt-1 text-xs opacity-80">
            Distance from target: {{ lastAttempt.distance_km }} km
          </p>
        </div>

        <div v-if="attempts.length" class="border-t border-black/5 pt-4">
          <p class="text-xs font-semibold uppercase tracking-wider text-muted">Recent mapping attempts</p>
          <ul class="mt-2 divide-y divide-black/5 text-sm">
            <li
              v-for="item in attempts.slice(0, 5)"
              :key="item.id"
              class="flex flex-wrap items-center justify-between gap-2 py-2"
            >
              <span>
                {{ item.activity_key }}
                <span class="text-xs text-muted">
                  ({{ item.selected_region || (item.selected_coordinate ? `${item.selected_coordinate.lat}, ${item.selected_coordinate.lng}` : "selection") }})
                </span>
              </span>
              <span :class="item.is_correct ? 'font-semibold text-moss' : 'text-red-700'">
                {{ item.is_correct ? "Correct" : "Incorrect" }} · {{ Math.round(item.score * 100) }}%
              </span>
            </li>
          </ul>
        </div>

        <footer v-if="attribution.source" class="rounded-2xl bg-paper p-4 text-xs text-muted">
          <p>
            <strong>Map dataset:</strong> {{ attribution.source }} (Year: {{ attribution.release_year }}, Licence: {{ attribution.license }}).
          </p>
          <p v-if="attribution.teacher_verification_note" class="mt-1">
            {{ attribution.teacher_verification_note }}
          </p>
        </footer>
      </section>
    </div>
  </main>
</template>
