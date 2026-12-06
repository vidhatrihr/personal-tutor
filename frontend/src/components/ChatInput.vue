<script setup lang="ts">
import { computed, onBeforeUnmount, ref } from "vue"

const MAX_FILE_BYTES = 5 * 1024 * 1024
const ACCEPTED_TYPES = ["image/jpeg", "image/png", "image/webp"]

const props = withDefaults(
  defineProps<{
    disabled?: boolean
    uploading?: boolean
    uploadProgress?: number
  }>(),
  {
    disabled: false,
    uploading: false,
    uploadProgress: 0,
  },
)

const emit = defineEmits<{
  send: [text: string]
  "send-image": [payload: { file: File; message: string }]
}>()

const draft = ref("")
const fileInput = ref<HTMLInputElement | null>(null)
const selectedFile = ref<File | null>(null)
const previewUrl = ref<string | null>(null)
const validationError = ref("")

const canSubmit = computed(() => {
  if (props.disabled || props.uploading) return false
  return Boolean(selectedFile.value || draft.value.trim())
})

function revokePreview() {
  if (previewUrl.value && previewUrl.value.startsWith("blob:") && typeof URL.revokeObjectURL === "function") {
    URL.revokeObjectURL(previewUrl.value)
  }
  previewUrl.value = null
}

function clearImage() {
  revokePreview()
  selectedFile.value = null
  validationError.value = ""
  if (fileInput.value) {
    fileInput.value.value = ""
  }
}

function openFilePicker() {
  validationError.value = ""
  fileInput.value?.click()
}

function onFileChange(event: Event) {
  const input = event.target as HTMLInputElement
  const file = input.files?.[0]
  if (!file) return

  validationError.value = ""
  if (file.type && !ACCEPTED_TYPES.includes(file.type.toLowerCase())) {
    validationError.value = "Please select a JPEG, PNG, or WebP image."
    input.value = ""
    return
  }
  if (file.size > MAX_FILE_BYTES) {
    validationError.value = "Image must be 5 MB or smaller."
    input.value = ""
    return
  }

  revokePreview()
  selectedFile.value = file
  if (typeof URL.createObjectURL === "function") {
    previewUrl.value = URL.createObjectURL(file)
  } else {
    previewUrl.value = `selected:${file.name}`
  }
}

function send() {
  if (!canSubmit.value) return
  const text = draft.value.trim()

  if (selectedFile.value) {
    emit("send-image", { file: selectedFile.value, message: text })
    draft.value = ""
    clearImage()
    return
  }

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

onBeforeUnmount(() => {
  revokePreview()
})
</script>

<template>
  <form
    class="mt-8 rounded-2xl border border-black/10 p-2 focus-within:border-moss/50"
    @submit.prevent="send"
  >
    <input
      ref="fileInput"
      type="file"
      accept="image/jpeg,image/png,image/webp"
      class="sr-only"
      aria-label="Upload an image"
      @change="onFileChange"
    />

    <div
      v-if="selectedFile"
      class="mx-2 mb-2 flex items-center justify-between gap-3 rounded-xl border border-moss/20 bg-sage/25 p-2"
    >
      <div class="flex items-center gap-3 min-w-0">
        <img
          v-if="previewUrl && !previewUrl.startsWith('selected:')"
          :src="previewUrl"
          alt="Selected image preview"
          class="h-14 w-14 rounded-lg object-cover border border-black/10"
        />
        <div v-else class="grid h-14 w-14 place-items-center rounded-lg bg-white text-xs text-moss border border-black/10">
          IMG
        </div>
        <div class="min-w-0">
          <p class="truncate text-xs font-semibold text-ink">{{ selectedFile.name }}</p>
          <p class="text-[11px] text-muted">{{ Math.max(1, Math.round(selectedFile.size / 1024)) }} KB · Ready to analyze</p>
        </div>
      </div>
      <button
        type="button"
        class="rounded-lg border border-black/10 bg-white px-2.5 py-1 text-xs font-medium text-ink hover:bg-red-50 hover:text-red-700"
        aria-label="Remove selected image"
        @click="clearImage"
      >
        Remove
      </button>
    </div>

    <div v-if="uploading" class="mx-2 mb-2 rounded-xl bg-sage/30 px-3 py-2" role="status">
      <div class="flex items-center justify-between text-xs font-medium text-moss">
        <span>Uploading and analyzing image...</span>
        <span>{{ uploadProgress }}%</span>
      </div>
      <div class="mt-1 h-1.5 overflow-hidden rounded-full bg-white">
        <div
          class="h-full rounded-full bg-moss transition-all"
          :style="{ width: `${uploadProgress}%` }"
        />
      </div>
    </div>

    <p v-if="validationError" class="mx-2 mb-2 rounded-xl bg-red-50 px-3 py-2 text-xs text-red-700" role="alert">
      {{ validationError }}
    </p>

    <label class="sr-only" for="message">Message your tutor</label>
    <textarea
      id="message"
      v-model="draft"
      class="min-h-12 w-full resize-none border-0 bg-transparent px-3 py-2 text-sm outline-none placeholder:text-muted focus:ring-0"
      :placeholder="selectedFile ? 'Add a question about your image (optional)...' : 'Tell me what you\'re working on...'"
      rows="2"
      :disabled="disabled || uploading"
      @keydown="onKeydown"
    />
    <div class="flex flex-wrap items-center justify-between gap-2 px-2 pb-1">
      <div class="flex items-center gap-3">
        <button
          type="button"
          class="rounded-xl border border-moss/25 px-3 py-1.5 text-xs font-medium text-moss transition hover:bg-sage/30 disabled:cursor-not-allowed disabled:opacity-40"
          :disabled="disabled || uploading"
          @click="openFilePicker"
        >
          Attach image
        </button>
        <span class="hidden text-xs text-muted sm:inline">JPEG, PNG or WebP (max 5 MB)</span>
      </div>
      <button
        class="rounded-xl bg-moss px-4 py-2 text-sm font-medium text-white transition hover:bg-moss/90 disabled:cursor-not-allowed disabled:opacity-40"
        type="submit"
        :disabled="!canSubmit"
      >
        {{ uploading ? "Sending..." : "Send" }}
      </button>
    </div>
  </form>
</template>
