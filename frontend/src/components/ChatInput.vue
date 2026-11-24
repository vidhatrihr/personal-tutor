<script setup lang="ts">
import { ref, defineEmits } from "vue"

const props = defineProps({
  disabled: {
    type: Boolean,
    default: false,
  },
})

const emit = defineEmits(["send"])

const draft = ref("")

function send() {
  const text = draft.value.trim()
  if (!text) return
  emit("send", text)
  draft.value = ""
}

function onKeydown(e: KeyboardEvent) {
  if (e.key === "Enter" && !e.shiftKey) {
    e.preventDefault()
    send()
  }
}
</script>

<template>
  <form
    class="mt-8 rounded-2xl border border-black/10 p-2 focus-within:border-moss/50"
    @submit.prevent="send"
  >
    <label class="sr-only" for="message">Message your tutor</label>
    <textarea
      id="message"
      v-model="draft"
      class="min-h-12 w-full resize-none border-0 bg-transparent px-3 py-2 text-sm outline-none placeholder:text-muted focus:ring-0"
      placeholder="Tell me what you're working on..."
      rows="2"
      :disabled="disabled"
      @keydown="onKeydown"
    />
    <div class="flex items-center justify-between px-2 pb-1">
      <span class="text-xs text-muted">Enter to send · Shift+Enter for newline</span>
      <button
        class="rounded-xl bg-moss px-4 py-2 text-sm font-medium text-white transition hover:bg-moss/90 disabled:cursor-not-allowed disabled:opacity-40"
        type="submit"
        :disabled="disabled || !draft.trim()"
      >
        Send
      </button>
    </div>
  </form>
</template>