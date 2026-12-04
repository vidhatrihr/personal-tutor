<script setup lang="ts">
import { ref } from "vue"

const activeModule = ref("Listening")
const textToRead = ref("Good listeners pause, notice details, and ask questions when a meaning is unclear.")
const speaking = typeof window !== "undefined" && "speechSynthesis" in window
const speakingMessage = ref("")

const modules = [
  { name: "Listening", icon: "♫", description: "Audio playback and listening to explanations" },
  { name: "Speaking", icon: "◉", description: "Speaking practice" },
  { name: "Reading", icon: "▤", description: "Reading passages and comprehension" },
  { name: "Writing", icon: "✎", description: "Writing practice and reflection" },
]

function stopSpeech() {
  if (!("speechSynthesis" in window)) return
  window.speechSynthesis.cancel()
  speakingMessage.value = ""
}

function readAloud() {
  if (!("speechSynthesis" in window)) {
    speakingMessage.value = "Read aloud is not supported by this browser."
    return
  }
  window.speechSynthesis.cancel()
  if (!textToRead.value.trim()) return
  const utterance = new SpeechSynthesisUtterance(textToRead.value)
  utterance.rate = 0.95
  window.speechSynthesis.speak(utterance)
  speakingMessage.value = "Reading aloud..."
}
</script>

<template>
  <main class="mx-auto max-w-6xl px-5 py-8 sm:px-8">
    <p class="text-sm font-semibold uppercase tracking-wider text-moss">Language Development</p>
    <h1 class="mt-2 text-3xl font-semibold sm:text-4xl">Practice communication</h1>

    <div class="mt-8 grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
      <button
        v-for="module in modules"
        :key="module.name"
        class="rounded-2xl border p-5 text-left"
        :class="activeModule === module.name ? 'border-moss bg-sage/30' : 'border-black/5 bg-white'"
        @click="activeModule = module.name"
      >
        <span class="text-xl">{{ module.icon }}</span>
        <span class="mt-2 block font-semibold">{{ module.name }}</span>
        <span class="mt-1 block text-xs text-muted">{{ module.description }}</span>
      </button>
    </div>

    <section v-if="activeModule === 'Listening'" class="mt-6 rounded-3xl border border-black/5 bg-white p-6 sm:p-8">
      <h2 class="text-xl font-semibold">Listening practice</h2>
      <label class="mt-5 block text-sm font-medium" for="read-text">Choose or edit the text</label>
      <textarea id="read-text" v-model="textToRead" class="mt-2 min-h-32 w-full rounded-2xl border border-black/10 p-4" />
      <div class="mt-4 flex flex-wrap gap-3">
        <button class="rounded-xl bg-moss px-5 py-3 text-sm font-semibold text-white" @click="readAloud">Read Aloud</button>
        <button class="rounded-xl border border-moss/20 px-5 py-3 text-sm font-semibold text-moss" @click="stopSpeech">Stop</button>
      </div>
      <p v-if="speakingMessage" class="mt-3 text-sm text-muted" role="status">{{ speakingMessage }}</p>
      <p v-if="!speaking" class="mt-3 text-sm text-red-700">Read aloud is not supported by this browser.</p>
    </section>

    <section v-for="module in ['Speaking', 'Reading', 'Writing']" v-show="activeModule === module" :key="module" class="mt-6 rounded-3xl border border-black/5 bg-white p-8">
      <h2 class="text-xl font-semibold">{{ module }}</h2>
      <p class="mt-3 text-muted">
        {{ module === "Speaking" ? "Microphone-based practice and speech recognition." : module === "Reading" ? "Reading passages and comprehension practice." : "Writing prompts and writing assessment." }}
      </p>
      <span class="mt-5 inline-block rounded-full bg-sage/40 px-4 py-2 text-sm font-semibold text-moss">Coming Soon</span>
    </section>
  </main>
</template>
