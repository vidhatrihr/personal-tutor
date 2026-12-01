// @vitest-environment jsdom
import { beforeEach, describe, expect, it, vi } from "vitest"
import { createPinia, setActivePinia } from "pinia"
import { useChatStore } from "./chat"

vi.mock("@/lib/api", () => ({
  listChatSessions: vi.fn(),
  createChatSession: vi.fn(),
  listChatMessages: vi.fn(),
  createChatMessage: vi.fn(),
}))

import {
  createChatSession,
  createChatMessage,
  listChatMessages,
  listChatSessions,
} from "@/lib/api"

describe("chat store", () => {
  beforeEach(() => {
    setActivePinia(createPinia())
    vi.clearAllMocks()
  })

  it("loads previous chats and switches sessions", async () => {
    vi.mocked(listChatSessions).mockResolvedValue([
      { id: 7, course_id: 1, title: "Division practice", created_at: "2026-12-01T10:00:00Z", updated_at: "2026-12-01T10:00:00Z" },
    ])
    vi.mocked(listChatMessages).mockResolvedValue([
      { id: 11, role: "assistant", content: "Try equal groups.", created_at: "2026-12-01T10:01:00Z", response_metadata: { hint_level: 1 } },
    ])
    const chat = useChatStore()

    await chat.loadSessions()
    await chat.loadMessages(7)

    expect(chat.sessions).toHaveLength(1)
    expect(chat.currentSession?.id).toBe(7)
    expect(chat.messages[0].content).toBe("Try equal groups.")
  })

  it("creates a new chat and displays an assessment hint", async () => {
    vi.mocked(createChatSession).mockResolvedValue({
      id: 8,
      course_id: 1,
      title: null,
      created_at: "2026-12-01T10:00:00Z",
      updated_at: "2026-12-01T10:00:00Z",
    })
    vi.mocked(createChatMessage).mockResolvedValue({
      id: 12,
      role: "assistant",
      content: "A small clue: use groups.",
      created_at: "2026-12-01T10:01:00Z",
      response_metadata: {
        response_type: "hint",
        hint_level: 1,
        assessment_result: { score: 0.4, label: "developing" },
        feedback: "Keep trying.",
      },
    })
    const chat = useChatStore()

    await chat.createSession(1)
    await chat.sendMessage("I am stuck")

    expect(chat.messages).toHaveLength(2)
    expect(chat.messages[1].response_metadata?.hint_level).toBe(1)
    expect(chat.messages[1].response_metadata?.assessment_result?.score).toBe(0.4)
  })
})
