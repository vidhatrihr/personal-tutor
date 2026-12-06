// @vitest-environment jsdom
import { beforeEach, describe, expect, it, vi } from "vitest"
import { createPinia, setActivePinia } from "pinia"
import { useChatStore } from "./chat"

vi.mock("@/lib/api", () => ({
  listChatSessions: vi.fn(),
  createChatSession: vi.fn(),
  listChatMessages: vi.fn(),
  createChatMessage: vi.fn(),
  uploadChatImage: vi.fn(),
}))

import {
  createChatSession,
  createChatMessage,
  listChatMessages,
  listChatSessions,
  uploadChatImage,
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

  it("uploads an image and appends both user vision message and tutor response", async () => {
    vi.mocked(createChatSession).mockResolvedValue({
      id: 9,
      course_id: 1,
      title: null,
      created_at: "2026-12-04T10:00:00Z",
      updated_at: "2026-12-04T10:00:00Z",
    })
    vi.mocked(uploadChatImage).mockImplementation(async (_sessionId, _file, _msg, onProgress) => {
      onProgress?.(50)
      onProgress?.(100)
      return {
        user_message: {
          id: 21,
          role: "user",
          content: "[Uploaded image] Check my division",
          response_metadata: {
            has_image: true,
            vision_analysis: {
              image_description: "Handwritten division",
              visible_text: "84 / 4",
              detected_subject: "Mathematics",
              possible_topic: "Division",
              observations: ["Subtracted 20"],
              uncertainty: "",
            },
          },
          created_at: "2026-12-04T10:01:00Z",
        },
        assistant_message: {
          id: 22,
          role: "assistant",
          content: "I can see how you tried to divide the number. Why did you subtract 20?",
          response_metadata: {
            response_type: "question",
            teaching_approach: "socratic_questioning",
            hint_level: 0,
          },
          created_at: "2026-12-04T10:01:01Z",
        },
        vision_analysis: {
          image_description: "Handwritten division",
          visible_text: "84 / 4",
          detected_subject: "Mathematics",
          possible_topic: "Division",
          observations: ["Subtracted 20"],
          uncertainty: "",
        },
      }
    })

    const chat = useChatStore()
    await chat.createSession(1)
    const file = new File([new Uint8Array([1, 2, 3])], "math.png", { type: "image/png" })
    await chat.sendImage(file, "Check my division")

    expect(chat.error).toBe("")
    expect(chat.uploadingImage).toBe(false)
    expect(chat.messages).toHaveLength(2)
    expect(chat.messages[0].response_metadata?.has_image).toBe(true)
    expect(chat.messages[1].content).toContain("subtract 20")

    vi.mocked(uploadChatImage).mockRejectedValueOnce(new Error("Cloudflare Vision request timed out"))
    await chat.sendImage(file, "Retry")
    expect(chat.error).toBe("Cloudflare Vision request timed out")
    expect(chat.messages).toHaveLength(2)
  })
})
