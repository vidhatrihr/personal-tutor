<script setup lang="ts">
import type { Message } from "@/types"
import MarkdownIt from "markdown-it"

const md = new MarkdownIt()
const canSpeak = typeof window !== "undefined" && "speechSynthesis" in window

const props = defineProps<{
  message: Message
}>()

function renderMarkdown(text: string) {
  return md.renderInline(text)
}

function readAloud() {
  if (!("speechSynthesis" in window)) return
  window.speechSynthesis.cancel()
  window.speechSynthesis.speak(new SpeechSynthesisUtterance(props.message.content))
}

function stopSpeech() {
  if ("speechSynthesis" in window) window.speechSynthesis.cancel()
}
</script>

<template>
  <div
    class="flex"
    :class="message.role === 'user' ? 'justify-end' : 'justify-start'"
  >
    <div
      class="max-w-[85%] rounded-2xl px-4 py-3 text-sm leading-6"
      :class="
        message.role === 'user'
          ? 'bg-moss text-white'
          : 'bg-sage/70 text-ink'
      "
    >
      <span v-if="message.role === 'assistant'" class="text-xs text-opacity-60 uppercase tracking-wider mb-1 block">tutor</span>
      <div
        v-if="message.role === 'user' && message.response_metadata?.has_image"
        class="mb-2 rounded-xl bg-white/15 px-2.5 py-1.5 text-xs"
      >
        <span class="font-semibold uppercase tracking-wider">Image uploaded</span>
        <span v-if="message.response_metadata.vision_analysis?.detected_subject" class="ml-2 opacity-85">
          · {{ message.response_metadata.vision_analysis.detected_subject }}
        </span>
        <p v-if="message.response_metadata.vision_analysis?.uncertainty" class="mt-1 text-[11px] opacity-90">
          Note: {{ message.response_metadata.vision_analysis.uncertainty }}
        </p>
      </div>
      <span v-if="message.role === 'assistant' && message.response_metadata?.feedback" class="mb-2 block rounded-lg bg-white/60 px-2 py-1 text-xs">
        {{ message.response_metadata.feedback }}
      </span>
      <span v-html="renderMarkdown(message.content)" />
      <div v-if="message.role === 'assistant' && canSpeak" class="mt-3 flex gap-2">
        <button type="button" class="text-[11px] font-semibold underline" @click="readAloud">Read aloud</button>
        <button type="button" class="text-[11px] font-semibold underline" @click="stopSpeech">Stop</button>
      </div>
      <div v-if="message.response_metadata?.hint_level !== undefined" class="mt-2 text-[10px] uppercase tracking-wider text-opacity-70">
        Hint level {{ message.response_metadata.hint_level }}
      </div>
      <div v-if="message.response_metadata?.assessment_result" class="mt-2 rounded-lg border border-moss/20 bg-white/50 px-2 py-1 text-xs">
        Assessment: {{ String(message.response_metadata.assessment_result.score ?? "") }}
      </div>
      <div
        v-if="message.citations && message.citations.length"
        class="mt-2 text-[10px] text-opacity-70 border-t border-black/20 pt-1"
      >
        Sources:{" "}
        <span
          v-for="(c, i) in message.citations"
          :key="i"
          class="underline underline-offset-2 hover:text-opacity-100"
        >{{ c }}</span>
      </div>
    </div>
  </div>
</template>