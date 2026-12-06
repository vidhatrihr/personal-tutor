import { defineStore } from "pinia"
import { ref } from "vue"
import {
  createChatSession,
  createChatMessage,
  listChatMessages,
  listChatSessions,
  renameChatSession,
  deleteChatSession,
  uploadChatImage,
} from "@/lib/api"
import type { ChatSession, Message } from "@/types"

export const useChatStore = defineStore("chat", () => {
  const sessions = ref<ChatSession[]>([])
  const currentSession = ref<ChatSession | null>(null)
  const messages = ref<Message[]>([])
  const loading = ref(false)
  const uploadingImage = ref(false)
  const uploadProgress = ref(0)
  const error = ref("")

  async function loadSessions() {
    loading.value = true
    error.value = ""
    try {
      sessions.value = await listChatSessions()
      return sessions.value
    } catch (requestError) {
      error.value = requestError instanceof Error ? requestError.message : "Unable to load chats"
      return []
    } finally {
      loading.value = false
    }
  }

  async function createSession(courseId: number, title?: string) {
    loading.value = true
    try {
      const session: ChatSession = await createChatSession(courseId, title)
      sessions.value.push(session)
      currentSession.value = session
      messages.value = []
      return session
    } finally {
      loading.value = false
    }
  }

  async function loadMessages(sessionId: number) {
    loading.value = true
    try {
      messages.value = await listChatMessages(sessionId)
      currentSession.value = sessions.value.find((session) => session.id === sessionId) ?? null
      error.value = ""
    } catch (requestError) {
      error.value = requestError instanceof Error ? requestError.message : "Unable to load messages"
    } finally {
      loading.value = false
    }
  }

  async function sendMessage(content: string) {
    if (!currentSession.value) return
    loading.value = true
    try {
      // Optimistic user message
      const userMsg: Message = {
        id: -1,
        role: "user",
        content,
        created_at: new Date().toISOString(),
      }
      messages.value.push(userMsg)

      const reply: Message = await createChatMessage(currentSession.value.id, {
        role: "user",
        content,
      })
      messages.value.push(reply)
      if (!currentSession.value.title) {
        const words = content.trim().split(/\s+/).slice(0, 8).join(" ")
        currentSession.value.title = words.length > 120 ? `${words.slice(0, 117)}...` : words
      }
      currentSession.value.last_message_at = reply.created_at
      currentSession.value.updated_at = reply.created_at
      if (!sessions.value.some((session) => session.id === currentSession.value?.id)) {
        sessions.value.unshift(currentSession.value)
      }
      error.value = ""
    } catch (requestError) {
      messages.value = messages.value.filter((message) => message.id !== -1)
      error.value = requestError instanceof Error ? requestError.message : "Unable to send message"
    } finally {
      loading.value = false
    }
  }

  async function sendImage(file: File, message = "") {
    if (!currentSession.value) return
    loading.value = true
    uploadingImage.value = true
    uploadProgress.value = 10
    error.value = ""

    const note = message.trim()
    const optimisticUserMsg: Message = {
      id: -2,
      role: "user",
      content: note ? `[Uploaded image] ${note}` : "[Uploaded image] Analyzing your image...",
      response_metadata: { has_image: true },
      created_at: new Date().toISOString(),
    }
    messages.value.push(optimisticUserMsg)

    try {
      const response = await uploadChatImage(
        currentSession.value.id,
        file,
        note,
        (percent) => {
          uploadProgress.value = percent
        },
      )
      messages.value = messages.value.filter((item) => item.id !== -2)
      messages.value.push(response.user_message, response.assistant_message)

      if (!currentSession.value.title) {
        const titleSource = note || response.vision_analysis.possible_topic || "Image discussion"
        const words = titleSource.trim().split(/\s+/).slice(0, 8).join(" ")
        currentSession.value.title = words.length > 120 ? `${words.slice(0, 117)}...` : words
      }
      currentSession.value.last_message_at = response.assistant_message.created_at
      currentSession.value.updated_at = response.assistant_message.created_at
      if (!sessions.value.some((session) => session.id === currentSession.value?.id)) {
        sessions.value.unshift(currentSession.value)
      }
    } catch (requestError) {
      messages.value = messages.value.filter((item) => item.id !== -2)
      error.value = requestError instanceof Error ? requestError.message : "Unable to upload image"
    } finally {
      loading.value = false
      uploadingImage.value = false
      uploadProgress.value = 0
    }
  }

  function setCurrentSession(session: ChatSession | null) {
    currentSession.value = session
    messages.value = []
  }

  async function renameSession(sessionId: number, title: string) {
    const updated = await renameChatSession(sessionId, title)
    const existing = sessions.value.find((session) => session.id === sessionId)
    if (existing) existing.title = updated.title
    if (currentSession.value?.id === sessionId) currentSession.value.title = updated.title
  }

  async function deleteSession(sessionId: number) {
    await deleteChatSession(sessionId)
    sessions.value = sessions.value.filter((session) => session.id !== sessionId)
    if (currentSession.value?.id === sessionId) {
      currentSession.value = null
      messages.value = []
    }
  }

  return {
    sessions,
    currentSession,
    messages,
    loading,
    uploadingImage,
    uploadProgress,
    error,
    loadSessions,
    createSession,
    loadMessages,
    sendMessage,
    sendImage,
    setCurrentSession,
    renameSession,
    deleteSession,
  }
})