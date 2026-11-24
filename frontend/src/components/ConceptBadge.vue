<script setup lang="ts">
import { defineProps } from "vue"

const props = defineProps({
  difficulty: {
    type: Number,
    required: true,
  },
})

function difficultyColor(d: number) {
  switch (d) {
    case 1:
      return "bg-sage/30 text-moss"
    case 2:
      return "bg-sage/50 text-moss"
    case 3:
      return "bg-amber/100 text-amber-800"
    case 4:
      return "bg-orange/100 text-orange-800"
    case 5:
      return "bg-red/100 text-red-800"
    default:
      return "bg-sage/30 text-moss"
  }
}
</script>

<template>
  <span
    class="inline-flex items-center rounded-full px-2.5 py-0.5 text-xs font-semibold"
    :class="difficultyColor(difficulty)"
  >
    {{ difficulty }}
  </span>
</template>