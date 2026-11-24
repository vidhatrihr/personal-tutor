<script setup lang="ts">
import type { Message } from "@/types"
import MarkdownIt from "markdown-it"

const md = new MarkdownIt()

const props = defineProps<{
  message: Message
}>()

function renderMarkdown(text: string) {
  return md.renderInline(text)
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
      <span v-html="renderMarkdown(message.content)" />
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