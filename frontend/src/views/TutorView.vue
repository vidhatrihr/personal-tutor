<script setup lang="ts">
import { ref } from "vue"

type Message = {
  role: "tutor" | "learner"
  text: string
}

const draft = ref("")
const messages = ref<Message[]>([
  {
    role: "tutor",
    text: "Hi! What would you like to understand today? We can take it one step at a time.",
  },
])

function sendMessage() {
  const text = draft.value.trim()
  if (!text) return

  messages.value.push({ role: "learner", text })
  draft.value = ""
}
</script>

<template>
  <main class="min-h-screen bg-paper text-ink">
    <header class="border-b border-black/5 bg-white/80 backdrop-blur sticky top-0 z-10">
      <div class="mx-auto flex max-w-7xl items-center justify-between px-5 py-4 sm:px-8">
        <router-link class="flex items-center gap-3 font-semibold tracking-tight" to="/">
          <span class="grid h-9 w-9 place-items-center rounded-xl bg-moss text-white">✳</span>
          <span>kindred<span class="text-moss">learn</span></span>
        </router-link>
        <div class="flex items-center gap-3">
          <span class="hidden text-sm text-muted sm:inline">Tutor workspace</span>
          <div class="grid h-9 w-9 place-items-center rounded-full bg-sage text-sm font-semibold text-moss" aria-label="Profile">
            M
          </div>
        </div>
      </div>
    </header>

    <div class="mx-auto grid max-w-7xl gap-6 px-5 py-8 sm:px-8 lg:grid-cols-[minmax(0,1fr)_300px]">
      <section class="flex min-h-[calc(100vh-9rem)] flex-col rounded-3xl bg-white p-5 shadow-card sm:p-8">
        <div class="mb-8">
          <p class="text-sm font-medium text-moss">YOUR PERSONAL TUTOR</p>
          <h1 class="mt-2 text-2xl font-semibold tracking-tight sm:text-3xl">
            Let's learn something together.
          </h1>
          <p class="mt-2 text-sm text-muted">
            Ask a question, share what feels confusing, or try a practice problem.
          </p>
        </div>

        <div class="flex-1 space-y-5" aria-live="polite">
          <article
            v-for="(message, index) in messages"
            :key="index"
            class="flex"
            :class="message.role === 'learner' ? 'justify-end' : 'justify-start'"
          >
            <div
              class="max-w-[85%] rounded-2xl px-4 py-3 text-sm leading-6"
              :class="
                message.role === 'learner'
                  ? 'bg-moss text-white'
                  : 'bg-sage/70 text-ink'
              "
            >
              {{ message.text }}
            </div>
          </article>
        </div>

        <form class="mt-8 rounded-2xl border border-black/10 p-2 focus-within:border-moss/50" @submit.prevent="sendMessage">
          <label class="sr-only" for="message">Message your tutor</label>
          <textarea
            id="message"
            v-model="draft"
            class="min-h-12 w-full resize-none border-0 bg-transparent px-3 py-2 text-sm outline-none placeholder:text-muted focus:ring-0"
            placeholder="Tell me what you're working on..."
            rows="2"
            @keydown.enter.exact.prevent="sendMessage"
          />
          <div class="flex items-center justify-between px-2 pb-1">
            <span class="text-xs text-muted">Your tutor will adapt to your pace.</span>
            <button
              class="rounded-xl bg-moss px-4 py-2 text-sm font-medium text-white transition hover:bg-moss/90 disabled:cursor-not-allowed disabled:opacity-40"
              type="submit"
              :disabled="!draft.trim()"
            >
              Send
            </button>
          </div>
        </form>
        <p class="mt-3 text-center text-xs text-muted">
          Starter UI only — tutor responses are not connected yet.
        </p>
      </section>

      <aside class="space-y-5">
        <section class="rounded-3xl bg-white p-6 shadow-card">
          <p class="text-sm font-medium text-muted">CURRENT FOCUS</p>
          <h2 class="mt-3 text-xl font-semibold">Build understanding</h2>
          <p class="mt-2 text-sm leading-6 text-muted">
            Your tutor will keep track of concepts as you learn and revisit anything that needs more practice.
          </p>
          <div class="mt-5 h-2 overflow-hidden rounded-full bg-sage">
            <div class="h-full w-1/4 rounded-full bg-moss" />
          </div>
          <div class="mt-2 flex justify-between text-xs text-muted">
            <span>Getting started</span>
            <span>Mastery</span>
          </div>
        </section>

        <section class="rounded-3xl border border-dashed border-moss/30 bg-sage/40 p-6">
          <div class="grid h-10 w-10 place-items-center rounded-xl bg-white text-lg" aria-hidden="true">✦</div>
          <h2 class="mt-4 font-semibold">A little at a time</h2>
          <p class="mt-2 text-sm leading-6 text-muted">
            Learning is a conversation. Ask for another example, a simpler explanation, or a quick check-in.
          </p>
        </section>
      </aside>
    </div>
  </main>
</template>