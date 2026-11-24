import { defineStore } from "pinia"
import { ref } from "vue"
import {
  createChatSession,
  createChatMessage,
  listChatMessages,
} from "@/lib/api"
import type { ChatSession, Message } from "@/types"

export const useChatStore = defineStore("chat", () => {
  const sessions = ref<ChatSession[]>([])
  const currentSession = ref<ChatSession | null>(null)
  const messages = ref<Message[]>([])
  const loading = ref(false)

  async function createSession(courseId: number) {
    loading.value = true
    try {
      const session: ChatSession = await createChatSession(courseId)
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
    } finally {
      loading.value = false
    }
  }

  function setCurrentSession(session: ChatSession | null) {
    currentSession.value = session
    messages.value = []
  }

  return { sessions, currentSession, messages, loading, createSession, loadMessages, sendMessage, setCurrentSession }
})