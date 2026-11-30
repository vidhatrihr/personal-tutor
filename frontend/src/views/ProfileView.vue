<script setup lang="ts">
import { computed, onMounted, reactive, ref } from "vue"
import { getMastery, getProfile, updateProfile } from "@/lib/api"
import type {
  MasteryOut,
  StudentProfile,
  StudentProfileUpdate,
} from "@/types"

const profile = ref<StudentProfile | null>(null)
const mastery = ref<MasteryOut[]>([])
const loading = ref(true)
const saving = ref(false)
const error = ref("")
const saved = ref(false)

const form = reactive({
  grade_level: "",
  age_band: "",
  preferred_language: "",
  curriculum_board: "",
  interests: "",
  learning_goals: "",
})

const practicedConcepts = computed(() =>
  mastery.value.filter((concept) => concept.attempts > 0),
)
const improvementAreas = computed(() =>
  practicedConcepts.value
    .filter(
      (concept) =>
        concept.classification === "weak" ||
        concept.classification === "developing",
    )
    .sort((left, right) => left.score - right.score),
)
const strongConcepts = computed(() =>
  practicedConcepts.value.filter(
    (concept) => concept.classification === "strong",
  ),
)

function listToText(values: string[]) {
  return values.join(", ")
}

function textToList(value: string) {
  return value
    .split(/[\n,]/)
    .map((item) => item.trim())
    .filter(Boolean)
}

function setFormValues(value: StudentProfile) {
  form.grade_level = value.grade_level ?? ""
  form.age_band = value.age_band ?? ""
  form.preferred_language = value.preferred_language
  form.curriculum_board = value.curriculum_board ?? ""
  form.interests = listToText(value.interests)
  form.learning_goals = listToText(value.learning_goals)
}

onMounted(async () => {
  try {
    const [profileResult, masteryResult] = await Promise.all([
      getProfile(),
      getMastery(),
    ])
    profile.value = profileResult
    mastery.value = masteryResult
    setFormValues(profileResult)
  } catch (requestError) {
    error.value =
      requestError instanceof Error ? requestError.message : "Unable to load profile"
  } finally {
    loading.value = false
  }
})

async function saveProfile() {
  error.value = ""
  saved.value = false
  const updates: StudentProfileUpdate = {
    grade_level: form.grade_level.trim() || null,
    age_band: form.age_band.trim() || null,
    preferred_language: form.preferred_language.trim(),
    curriculum_board: form.curriculum_board.trim() || null,
    interests: textToList(form.interests),
    learning_goals: textToList(form.learning_goals),
  }
  saving.value = true
  try {
    const updated = await updateProfile(updates)
    profile.value = updated
    setFormValues(updated)
    saved.value = true
  } catch (requestError) {
    error.value =
      requestError instanceof Error ? requestError.message : "Unable to save profile"
  } finally {
    saving.value = false
  }
}
</script>

<template>
  <div class="mx-auto max-w-5xl px-5 py-10 sm:px-8">
    <div>
      <p class="text-sm font-medium uppercase tracking-wide text-moss">Your learner profile</p>
      <h1 class="mt-2 text-3xl font-semibold tracking-tight sm:text-4xl">My Profile</h1>
      <p class="mt-3 text-muted">
        Keep your learning details and preferences up to date.
      </p>
    </div>

    <p v-if="loading" class="mt-10 text-muted" role="status">Loading your profile...</p>
    <div v-else-if="error && !profile" class="mt-8 rounded-2xl bg-white p-6 text-red-700" role="alert">
      {{ error }}
    </div>

    <template v-else-if="profile">
      <form class="mt-8 space-y-8" @submit.prevent="saveProfile">
        <section class="rounded-3xl border border-black/5 bg-white p-6 sm:p-8">
          <h2 class="text-xl font-semibold">Student information</h2>
          <div class="mt-6 grid gap-5 sm:grid-cols-2">
            <div>
              <label class="mb-2 block text-sm font-medium" for="username">Username</label>
              <input id="username" :value="profile.username" disabled class="profile-input bg-sage/20" />
            </div>
            <div>
              <label class="mb-2 block text-sm font-medium" for="grade-level">Grade</label>
              <input id="grade-level" v-model="form.grade_level" class="profile-input" placeholder="e.g. Grade 5 or UKG" />
            </div>
            <div>
              <label class="mb-2 block text-sm font-medium" for="age-band">Age band</label>
              <input id="age-band" v-model="form.age_band" class="profile-input" placeholder="e.g. 10-11" />
            </div>
            <div>
              <label class="mb-2 block text-sm font-medium" for="preferred-language">Preferred language</label>
              <input id="preferred-language" v-model="form.preferred_language" required class="profile-input" />
            </div>
            <div>
              <label class="mb-2 block text-sm font-medium" for="curriculum-board">Curriculum board</label>
              <input id="curriculum-board" v-model="form.curriculum_board" class="profile-input" placeholder="Optional" />
            </div>
          </div>
        </section>

        <section class="rounded-3xl border border-black/5 bg-white p-6 sm:p-8">
          <h2 class="text-xl font-semibold">Learning interests and goals</h2>
          <div class="mt-6 grid gap-5 sm:grid-cols-2">
            <div>
              <label class="mb-2 block text-sm font-medium" for="interests">Interests</label>
              <textarea id="interests" v-model="form.interests" class="profile-input min-h-28" placeholder="Separate interests with commas or new lines" />
            </div>
            <div>
              <label class="mb-2 block text-sm font-medium" for="learning-goals">Learning goals</label>
              <textarea id="learning-goals" v-model="form.learning_goals" class="profile-input min-h-28" placeholder="Separate goals with commas or new lines" />
            </div>
          </div>
        </section>

        <section class="rounded-3xl border border-black/5 bg-white p-6 sm:p-8">
          <h2 class="text-xl font-semibold">Learning progress</h2>
          <div class="mt-6 grid gap-4 sm:grid-cols-3">
            <div class="rounded-2xl bg-sage/30 p-4">
              <p class="text-sm text-muted">Concepts practiced</p>
              <p class="mt-1 text-2xl font-semibold">{{ practicedConcepts.length }}</p>
              <p class="mt-1 text-xs text-muted">Concepts with at least one learning check.</p>
            </div>
            <div class="rounded-2xl bg-sage/30 p-4">
              <p class="text-sm text-muted">Areas to practice</p>
              <p class="mt-1 text-2xl font-semibold">{{ improvementAreas.length }}</p>
              <p class="mt-1 text-xs text-muted">Concepts that need more practice.</p>
            </div>
            <div class="rounded-2xl bg-sage/30 p-4">
              <p class="text-sm text-muted">Strong concepts</p>
              <p class="mt-1 text-2xl font-semibold">{{ strongConcepts.length }}</p>
              <p class="mt-1 text-xs text-muted">Concepts showing strong understanding.</p>
            </div>
          </div>
          <div v-if="practicedConcepts.length === 0" class="mt-6 rounded-2xl bg-sage/30 p-5">
            <p class="font-medium">Your learning progress will appear here.</p>
            <p class="mt-1 text-sm text-muted">Complete a lesson or learning check to see concepts you can practice next.</p>
            <router-link class="mt-3 inline-block text-sm font-medium text-moss hover:underline" to="/">Start learning</router-link>
          </div>

          <template v-else>
            <div class="mt-6">
              <h3 class="text-sm font-semibold">Areas to improve</h3>
              <p class="mt-1 text-sm text-muted">These concepts may benefit from a little more practice.</p>
              <ul v-if="improvementAreas.length" class="mt-4 space-y-3">
                <li
                  v-for="concept in improvementAreas"
                  :key="concept.concept_id"
                  class="rounded-2xl border border-black/5 p-4"
                >
                  <div class="flex items-center justify-between gap-4">
                    <span class="font-medium">{{ concept.concept_name || `Concept ${concept.concept_id}` }}</span>
                    <span class="rounded-full bg-sage/40 px-3 py-1 text-xs capitalize text-ink">
                      {{ concept.classification === "weak" ? "Needs practice" : "Developing" }}
                    </span>
                  </div>
                  <div
                    class="mt-3 h-2 overflow-hidden rounded-full bg-sage/30"
                    role="progressbar"
                    :aria-label="`${concept.concept_name || 'Concept'} mastery`"
                    aria-valuemin="0"
                    aria-valuemax="100"
                    :aria-valuenow="Math.round(concept.score * 100)"
                  >
                    <div class="h-full rounded-full bg-moss" :style="{ width: `${Math.round(concept.score * 100)}%` }" />
                  </div>
                  <p class="mt-2 text-xs text-muted">
                    {{ Math.round(concept.score * 100) }}% mastery · {{ concept.attempts }} learning checks
                  </p>
                </li>
              </ul>
              <p v-else class="mt-3 rounded-2xl bg-sage/30 p-4 text-sm text-muted">
                No concepts need extra practice right now. Keep up the good work!
              </p>
            </div>

            <div v-if="strongConcepts.length" class="mt-6">
              <h3 class="text-sm font-semibold">Doing well</h3>
              <ul class="mt-3 flex flex-wrap gap-2">
                <li
                  v-for="concept in strongConcepts"
                  :key="concept.concept_id"
                  class="rounded-full bg-sage/40 px-3 py-1 text-sm text-ink"
                >
                  {{ concept.concept_name || `Concept ${concept.concept_id}` }}
                </li>
              </ul>
            </div>
          </template>
        </section>

        <div class="flex flex-wrap items-center gap-4">
          <button
            type="submit"
            :disabled="saving"
            class="rounded-xl bg-moss px-5 py-3 text-sm font-medium text-white transition hover:bg-moss/90 disabled:opacity-60"
          >
            {{ saving ? "Saving..." : "Save profile" }}
          </button>
          <p v-if="saved" class="text-sm text-moss" role="status">Profile saved.</p>
          <p v-if="error" class="text-sm text-red-700" role="alert">{{ error }}</p>
        </div>
      </form>
    </template>
  </div>
</template>

<style scoped>
.profile-input {
  width: 100%;
  border: 1px solid rgb(0 0 0 / 10%);
  border-radius: 0.75rem;
  background-color: white;
  padding: 0.75rem 1rem;
  color: #20231f;
}

.profile-input:focus {
  outline: 2px solid #536c50;
  outline-offset: 1px;
}
</style>
